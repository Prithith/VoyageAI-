"""
The LangGraph workflow definition.

This is the piece that turns separate agent scripts into an actual
multi-agent SYSTEM. Concepts introduced here:

1. Shared State: a single dict-like object (TripPlanState) that flows
   through the graph. Each node reads what it needs from it and returns
   a partial update - LangGraph merges that update into the overall state.

2. Nodes: plain Python functions. Each one wraps one agent, translating
   the shared graph state into that agent's specific Pydantic Input model
   (keeping agents decoupled from graph mechanics - an agent function
   never needs to know it's being run inside a graph).

3. Parallel fan-out: destination_agent, weather_agent, and budget_agent
   all depend only on the orchestrator node finishing - they don't depend
   on EACH OTHER. LangGraph detects this and runs all three concurrently,
   which is exactly what the architecture diagram calls for.
"""

from typing import TypedDict, Optional

from langgraph.graph import StateGraph, START, END

from agents.orchestrator import run_orchestrator
from agents.destination_agent import run_destination_agent
from agents.weather_agent import run_weather_agent
from agents.budget_agent import run_budget_agent
from agents.itinerary_agent import run_itinerary_agent
from agents.reviewer_agent import run_reviewer_agent

from models.trip import ParsedTripRequest
from models.destination import DestinationAgentInput, DestinationAgentOutput
from models.weather import WeatherAgentInput, WeatherAgentOutput
from models.budget import BudgetAgentInput, BudgetAgentOutput
from models.itinerary import ItineraryAgentInput, ItineraryAgentOutput
from models.review import ReviewerAgentInput, ReviewResult

MAX_REVISIONS = 2


class TripPlanState(TypedDict):
    """
    The shared state object that flows through the graph.

    Note this is a TypedDict, not one of our Pydantic models - LangGraph
    state schemas are conventionally TypedDicts because the graph merges
    partial updates from multiple nodes into one dict. Each node still
    uses OUR Pydantic models internally for validation; this TypedDict is
    just the "envelope" that carries them between nodes.
    """
    raw_request: str
    parsed: Optional[ParsedTripRequest]
    destination_output: Optional[DestinationAgentOutput]
    weather_output: Optional[WeatherAgentOutput]
    budget_output: Optional[BudgetAgentOutput]
    itinerary_output: Optional[ItineraryAgentOutput]
    review_output: Optional[ReviewResult]
    revision_count: int


def orchestrator_node(state: TripPlanState) -> dict:
    parsed = run_orchestrator(state["raw_request"])
    return {"parsed": parsed}


def destination_node(state: TripPlanState) -> dict:
    parsed = state["parsed"]
    input_data = DestinationAgentInput(
        destination=parsed.destination,
        interests=parsed.interests,
        trip_duration_days=parsed.trip_duration_days,
    )
    return {"destination_output": run_destination_agent(input_data)}


def weather_node(state: TripPlanState) -> dict:
    parsed = state["parsed"]
    input_data = WeatherAgentInput(
        destination=parsed.destination,
        start_date=parsed.start_date,
        end_date=parsed.end_date,
    )
    return {"weather_output": run_weather_agent(input_data)}


def budget_node(state: TripPlanState) -> dict:
    parsed = state["parsed"]
    input_data = BudgetAgentInput(
        destination=parsed.destination,
        departure_city=parsed.departure_city,
        budget_inr=parsed.budget_inr,
        trip_duration_days=parsed.trip_duration_days,
    )
    return {"budget_output": run_budget_agent(input_data)}


def itinerary_node(state: TripPlanState) -> dict:
    """
    The fan-in join point: this node has THREE incoming edges (from
    destination_agent, weather_agent, budget_agent), so LangGraph
    automatically waits until all three have finished before running it.

    It's also the target of a LOOP-BACK edge from reviewer_agent - when
    re-entered that way, state["review_output"] will hold the previous
    review, and we pass its feedback in as revision instructions.
    """
    review = state.get("review_output")
    feedback = ""
    if review is not None and not review.approved:
        feedback = review.feedback_for_revision

    input_data = ItineraryAgentInput(
        destination_output=state["destination_output"],
        weather_output=state["weather_output"],
        budget_output=state["budget_output"],
        trip_duration_days=state["parsed"].trip_duration_days,
        revision_feedback=feedback,
    )
    return {"itinerary_output": run_itinerary_agent(input_data)}


def reviewer_node(state: TripPlanState) -> dict:
    input_data = ReviewerAgentInput(
        itinerary_output=state["itinerary_output"],
        destination_output=state["destination_output"],
        weather_output=state["weather_output"],
        budget_output=state["budget_output"],
        trip_duration_days=state["parsed"].trip_duration_days,
    )
    result = run_reviewer_agent(input_data)
    prior_count = state.get("revision_count", 0)
    return {
        "review_output": result,
        "revision_count": prior_count + (0 if result.approved else 1),
    }


def route_after_review(state: TripPlanState) -> str:
    """
    This function is what makes the edge "conditional" - LangGraph calls
    it after reviewer_agent runs, and whatever string it returns picks
    which node runs next (see the path_map in add_conditional_edges below).

    We cap retries at MAX_REVISIONS so a stubborn reviewer can't create an
    infinite loop - a real production safeguard, not just a nicety.
    """
    review = state["review_output"]
    if review.approved:
        return "approved"
    if state.get("revision_count", 0) >= MAX_REVISIONS:
        return "max_revisions_reached"
    return "needs_revision"


def build_graph():
    graph = StateGraph(TripPlanState)

    graph.add_node("orchestrator", orchestrator_node)
    graph.add_node("destination_agent", destination_node)
    graph.add_node("weather_agent", weather_node)
    graph.add_node("budget_agent", budget_node)
    graph.add_node("itinerary_agent", itinerary_node)
    graph.add_node("reviewer_agent", reviewer_node)

    graph.add_edge(START, "orchestrator")

    # Fan-out: all three depend only on the orchestrator, so LangGraph
    # runs them concurrently rather than one after another.
    graph.add_edge("orchestrator", "destination_agent")
    graph.add_edge("orchestrator", "weather_agent")
    graph.add_edge("orchestrator", "budget_agent")

    # Fan-in: itinerary_agent has 3 incoming edges, so LangGraph waits
    # for ALL THREE to complete before running it.
    graph.add_edge("destination_agent", "itinerary_agent")
    graph.add_edge("weather_agent", "itinerary_agent")
    graph.add_edge("budget_agent", "itinerary_agent")

    graph.add_edge("itinerary_agent", "reviewer_agent")

    # Conditional edge: the ACTUAL agentic loop. route_after_review decides
    # at runtime whether we're done, need another pass, or have to give up.
    graph.add_conditional_edges(
        "reviewer_agent",
        route_after_review,
        {
            "approved": END,
            "needs_revision": "itinerary_agent",  # loop back!
            "max_revisions_reached": END,
        },
    )

    return graph.compile()
