"""
Structured data contracts for the Reviewer Agent.
"""

from pydantic import BaseModel, Field

from models.itinerary import ItineraryAgentOutput
from models.destination import DestinationAgentOutput
from models.weather import WeatherAgentOutput
from models.budget import BudgetAgentOutput


class ReviewerAgentInput(BaseModel):
    itinerary_output: ItineraryAgentOutput
    destination_output: DestinationAgentOutput
    weather_output: WeatherAgentOutput
    budget_output: BudgetAgentOutput
    trip_duration_days: int


class ReviewIssue(BaseModel):
    category: str = Field(..., description="e.g. 'weather', 'preferences', 'pacing'")
    description: str


class ReviewResult(BaseModel):
    """
    What the LLM produces. Note: does NOT include hard structural checks
    like day-count mismatch - those are deterministic Python facts, added
    separately in the agent (see agents/reviewer_agent.py), same pattern
    as the Budget Agent never trusting the LLM with arithmetic.
    """
    approved: bool
    issues: list[ReviewIssue] = Field(default_factory=list)
    feedback_for_revision: str = Field(
        default="", description="Specific, actionable instructions for the Itinerary Agent to fix, if not approved"
    )
