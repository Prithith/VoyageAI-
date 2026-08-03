"""
Orchestrator Agent.

Responsibility (per spec): understand user requests, coordinate workflow,
delegate tasks, manage execution order.

Per the spec's own instructions: "The Orchestrator should never perform
domain-specific work." Here that means it does exactly ONE thing -
translate a free-text request into the structured fields every other
agent needs. The actual "coordinate workflow / delegate / manage execution
order" responsibilities are handled by the LangGraph graph itself
(see workflows/graph.py) - the graph structure IS the orchestration logic,
this function just produces the graph's starting data.
"""

from datetime import date

from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import settings
from models.trip import ParsedTripRequest
from utils.logger import logger

SYSTEM_PROMPT = f"""You are a travel planning assistant for Indian
travelers. Extract structured trip details from the user's request below.

Today's date is {date.today().isoformat()}. If the user doesn't give exact
dates but mentions a duration or vague timing (e.g. "next month", "a 3-day
trip"), infer reasonable specific ISO dates in the near future (within the
next 30 days) so the rest of the system has concrete dates to work with.

Assume any budget figure given is in Indian Rupees (INR) unless the user
explicitly names a different currency. If the user doesn't state a budget,
make a reasonable mid-range estimate in INR based on the destination and
duration.

If the user doesn't mention a departure city, default to 'Delhi' - but
always populate departure_city with your best assumption so downstream
flight-cost estimation has a concrete city to work from."""


def run_orchestrator(raw_request: str) -> ParsedTripRequest:
    logger.info(f"Orchestrator: parsing request: \"{raw_request}\"")

    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
    )
    structured_llm = llm.with_structured_output(ParsedTripRequest)

    prompt = f"{SYSTEM_PROMPT}\n\nUser request: {raw_request}"
    result = structured_llm.invoke(prompt)

    logger.success(f"Orchestrator: parsed -> destination={result.destination}, "
                   f"duration={result.trip_duration_days}d, budget=₹{result.budget_inr:,.0f}, "
                   f"from={result.departure_city}")
    return result
