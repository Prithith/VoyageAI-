"""
Structured data contracts for the Budget Agent.
"""

from enum import Enum
from pydantic import BaseModel, Field


class BudgetCategory(str, Enum):
    ACCOMMODATION = "accommodation"
    TRANSPORTATION = "transportation"
    FOOD = "food"
    ACTIVITIES = "activities"
    TRAVEL_TO_DESTINATION = "travel_to_destination"


class BudgetAgentInput(BaseModel):
    """What the Orchestrator must provide to run this agent."""
    destination: str
    departure_city: str = Field(..., description="Major Indian city the traveler departs from, e.g. 'Delhi'")
    budget_inr: float = Field(..., gt=0, description="Total trip budget in Indian Rupees (INR)")
    trip_duration_days: int = Field(..., gt=0)


class CostBreakdownItem(BaseModel):
    """Estimated cost for one spending category."""
    category: BudgetCategory
    estimated_cost_inr: float = Field(..., ge=0)
    notes: str = Field(..., description="Assumptions behind this estimate, e.g. 'mid-range hotel'")


class CostEstimate(BaseModel):
    """
    What we actually ask the LLM to produce. Deliberately does NOT include
    total/remaining/warnings - those are computed in Python (see agent),
    never trusted to LLM arithmetic.
    """
    cost_breakdown: list[CostBreakdownItem]


class BudgetAgentOutput(BaseModel):
    """What this agent hands off to the Itinerary Agent."""
    destination: str
    total_budget_inr: float
    cost_breakdown: list[CostBreakdownItem]
    total_estimated_cost_inr: float
    remaining_budget_inr: float
    warnings: list[str] = Field(default_factory=list)
