"""
Destination Agent.

Responsibility (per spec): discover attractions, recommend destinations,
categorize locations, match user interests, rank attractions.

How it works, step by step:
1. Take structured input (DestinationAgentInput)
2. Call the OpenTripMap tool to get REAL nearby attractions (not hallucinated)
3. Hand that raw data + the user's interests to the LLM
4. Force the LLM's reply into our DestinationAgentOutput shape via
   with_structured_output — no manual JSON parsing, no guessing
"""

from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import settings
from models.destination import DestinationAgentInput, DestinationAgentOutput
from tools.attractions import get_city_coordinates, search_attractions
from utils.logger import logger

SYSTEM_PROMPT = """You are a travel destination expert. You will be given:
- A destination city
- A traveler's interests
- The trip duration in days
- A list of REAL nearby attractions (name, category, distance_meters)

Your job:
1. Select the attractions that best match the traveler's interests
2. Rank them by priority (1 = must-see first)
3. Assign each one a category from the allowed list
4. Give a short reason for each pick, tied to the traveler's stated interests
5. Suggest a sensible visit order (consider grouping nearby attractions together
   to minimize backtracking, using the distance data provided)

Only use the attractions provided in the data below — do not invent places
that weren't in the list. Select a reasonable number of attractions for a
{days}-day trip (roughly 3-4 per day, not more)."""


def run_destination_agent(input_data: DestinationAgentInput) -> DestinationAgentOutput:
    settings.validate()
    settings.validate_geoapify()
    logger.info(f"Destination Agent: finding attractions in {input_data.destination} "
                f"for interests {input_data.interests}")

    # Step 1: real data via the tool (deterministic, no LLM involved yet)
    lat, lon = get_city_coordinates(input_data.destination, settings.GEOAPIFY_API_KEY)
    raw_attractions = search_attractions(
        lat=lat,
        lon=lon,
        interests=input_data.interests,
        api_key=settings.GEOAPIFY_API_KEY,
    )
    logger.debug(f"Destination Agent: fetched {len(raw_attractions)} raw attractions from Geoapify")

    if not raw_attractions:
        logger.error(f"Destination Agent: no attractions found near '{input_data.destination}'")
        raise ValueError(
            f"No attractions found near '{input_data.destination}' for the given interests."
        )

    # Step 2: LLM reasons over the real data and returns our exact schema
    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
    )
    structured_llm = llm.with_structured_output(DestinationAgentOutput)

    prompt = f"""{SYSTEM_PROMPT.format(days=input_data.trip_duration_days)}

Destination: {input_data.destination}
Traveler's interests: {", ".join(input_data.interests)}
Trip duration: {input_data.trip_duration_days} days

Real nearby attractions data:
{raw_attractions}
"""

    result = structured_llm.invoke(prompt)
    logger.success(f"Destination Agent: ranked {len(result.attractions)} attractions for "
                   f"{input_data.destination}")
    return result
