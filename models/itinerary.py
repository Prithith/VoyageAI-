"""
Structured data contracts for the Itinerary Agent.

Notice this agent's input is different in kind from the others: instead of
raw user-provided fields, its input IS the structured output of three
other agents. This is the payoff of building everything with explicit
Pydantic contracts from the start - this agent can consume
DestinationAgentOutput, WeatherAgentOutput, and BudgetAgentOutput directly,
with full validation, instead of re-parsing loose text.
"""

from pydantic import BaseModel

from models.destination import DestinationAgentOutput
from models.weather import WeatherAgentOutput
from models.budget import BudgetAgentOutput


class ItineraryAgentInput(BaseModel):
    destination_output: DestinationAgentOutput
    weather_output: WeatherAgentOutput
    budget_output: BudgetAgentOutput
    trip_duration_days: int
    revision_feedback: str = ""


class DayPlan(BaseModel):
    day_number: int
    date: str
    weather_note: str
    activities: list[str]
    notes: str = ""


class ItineraryAgentOutput(BaseModel):
    destination: str
    days: list[DayPlan]
    summary: str
