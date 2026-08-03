"""
Structured data contracts for the Destination Agent.

Why this file exists:
Per the project spec, agents communicate via structured JSON rather than
free text. Defining that structure explicitly (instead of trusting the LLM
to format a JSON string correctly every time) means:
  - We get automatic validation (bad/missing data raises a clear error here,
    not three agents downstream as a mystery bug)
  - Every other agent that consumes Destination Agent output knows exactly
    what fields to expect, without reading its implementation
  - We can unit test this agent's output shape without running an LLM at all
"""

from enum import Enum
from pydantic import BaseModel, Field


class InterestCategory(str, Enum):
    """
    Controlled vocabulary for attraction categories.

    Why an Enum instead of a free-text string: it stops the LLM from
    inventing inconsistent category names across runs (e.g. "Museum" vs
    "museums" vs "Historical/Museum"), which would break any future code
    that groups or filters attractions by category.
    """
    HISTORICAL = "historical"
    NATURE = "nature"
    MUSEUM = "museum"
    FOOD = "food"
    ADVENTURE = "adventure"
    RELIGIOUS = "religious"
    ENTERTAINMENT = "entertainment"
    SHOPPING = "shopping"
    BEACH = "beach"
    NIGHTLIFE = "nightlife"
    WELLNESS = "wellness"
    FAMILY = "family"


class DestinationAgentInput(BaseModel):
    """What the Orchestrator must provide to run this agent."""
    destination: str = Field(..., description="City or place name, e.g. 'Paris'")
    interests: list[str] = Field(
        ..., description="User's stated interests, e.g. ['history', 'food']"
    )
    trip_duration_days: int = Field(..., gt=0, description="Number of days for the trip")


class Attraction(BaseModel):
    """A single recommended attraction."""
    name: str
    category: InterestCategory
    reason: str = Field(..., description="Why this matches the user's interests")
    rank: int = Field(..., ge=1, description="1 = highest priority to visit")


class DestinationAgentOutput(BaseModel):
    """What this agent hands off to the Itinerary Agent."""
    destination: str
    attractions: list[Attraction]
    recommended_visit_order: list[str] = Field(
        ..., description="Attraction names in suggested visiting order"
    )
