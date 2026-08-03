"""
Structured data contracts for the Weather Agent.

Same reasoning as models/destination.py: explicit Input/Output shapes mean
the Itinerary Agent (built later) can consume this agent's output without
knowing anything about how it was produced.
"""

from pydantic import BaseModel, Field


class WeatherAgentInput(BaseModel):
    """What the Orchestrator must provide to run this agent."""
    destination: str = Field(..., description="City or place name, e.g. 'Paris'")
    start_date: str = Field(..., description="ISO date, e.g. '2026-08-10'")
    end_date: str = Field(..., description="ISO date, e.g. '2026-08-12'")


class DailyWeather(BaseModel):
    """Forecast and guidance for a single day of the trip."""
    date: str
    condition: str = Field(..., description="Human-readable condition, e.g. 'Light rain'")
    temp_high_c: float
    temp_low_c: float
    precipitation_mm: float
    recommendation: str = Field(
        ..., description="Indoor/outdoor guidance for this specific day"
    )


class WeatherAgentOutput(BaseModel):
    """What this agent hands off to the Itinerary Agent."""
    destination: str
    weather_summary: str = Field(..., description="1-2 sentence overview of the trip's weather")
    daily_recommendations: list[DailyWeather]
    alerts: list[str] = Field(
        default_factory=list,
        description="Severe weather warnings, e.g. heavy rain, extreme heat",
    )
