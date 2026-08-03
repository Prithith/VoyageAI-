"""
The structured request that the Orchestrator extracts from a user's plain-
English trip request. Every other agent's specific Input model (see
models/destination.py, models/weather.py, models/budget.py) is built FROM
this shared shape - this is the "hub" data structure the Orchestrator
produces and everything downstream consumes.
"""

from pydantic import BaseModel, Field


class ParsedTripRequest(BaseModel):
    destination: str
    departure_city: str = Field(..., description="Major Indian city the traveler departs from, e.g. 'Delhi'")
    interests: list[str] = Field(..., description="e.g. ['history', 'food', 'museums']")
    trip_duration_days: int = Field(..., gt=0)
    start_date: str = Field(..., description="ISO date, e.g. '2026-08-10'")
    end_date: str = Field(..., description="ISO date, e.g. '2026-08-12'")
    budget_inr: float = Field(..., gt=0, description="Total trip budget in Indian Rupees (INR)")
