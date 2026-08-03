"""
Weather Agent.

Responsibility (per spec): retrieve weather forecast, detect severe
weather, suggest indoor/outdoor alternatives, recommend suitable travel days.

Same three-step pattern as the Destination Agent:
1. Structured input in
2. Real tool data (no LLM involved)
3. LLM reasons over real data -> structured output out
"""

from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import settings
from models.weather import WeatherAgentInput, WeatherAgentOutput
from tools.weather import get_city_coordinates, get_weather_forecast
from utils.logger import logger

SYSTEM_PROMPT = """You are a travel weather advisor. You will be given a
destination, a date range, and REAL daily forecast data (condition,
high/low temps in Celsius, precipitation in mm) for each day of the trip.

Your job:
1. Write a 1-2 sentence overall weather summary for the trip
2. For EACH day, give a specific indoor/outdoor recommendation. If it's
   rainy or extreme temperature, suggest indoor alternatives (museums,
   galleries, covered markets). If conditions are good, encourage outdoor
   activities (parks, walking tours, outdoor sights).
3. Flag any severe weather as an alert (heavy rain 65+, thunderstorms,
   extreme heat above 35C, extreme cold below 0C). If nothing severe,
   return an empty alerts list - do not invent alerts that aren't
   supported by the data.

Only use the forecast data provided - do not invent weather that wasn't
in the data."""


def run_weather_agent(input_data: WeatherAgentInput) -> WeatherAgentOutput:
    settings.validate()
    logger.info(f"Weather Agent: fetching forecast for {input_data.destination} "
                f"({input_data.start_date} to {input_data.end_date})")

    # Step 1: real data via the tool (deterministic, no LLM involved yet)
    lat, lon = get_city_coordinates(input_data.destination)
    forecast = get_weather_forecast(
        lat=lat, lon=lon,
        start_date=input_data.start_date,
        end_date=input_data.end_date,
    )
    logger.debug(f"Weather Agent: fetched {len(forecast)} days of forecast data")

    if not forecast:
        logger.error(f"Weather Agent: no forecast data for {input_data.destination} in range")
        raise ValueError(
            f"No forecast data available for {input_data.destination} between "
            f"{input_data.start_date} and {input_data.end_date}. Note: Open-Meteo's "
            f"free forecast only covers roughly the next 16 days from today."
        )

    # Step 2: LLM reasons over the real data and returns our exact schema
    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
    )
    structured_llm = llm.with_structured_output(WeatherAgentOutput)

    prompt = f"""{SYSTEM_PROMPT}

Destination: {input_data.destination}
Date range: {input_data.start_date} to {input_data.end_date}

Real daily forecast data:
{forecast}
"""

    result = structured_llm.invoke(prompt)
    if result.alerts:
        logger.warning(f"Weather Agent: {len(result.alerts)} severe weather alert(s) for "
                       f"{input_data.destination}: {result.alerts}")
    else:
        logger.success(f"Weather Agent: forecast complete for {input_data.destination}, no alerts")
    return result
