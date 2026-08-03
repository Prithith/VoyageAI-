"""
Open-Meteo tool wrapper (geocoding + forecast).

Deliberate design choice: this uses Open-Meteo's OWN free geocoding API
rather than reusing tools/attractions.py's Geoapify geocoding. Even though
both do "city name -> lat/lon", keeping them separate means the Weather
Agent has zero dependency on another agent's API key - each agent's tools
are fully self-contained. That's better modularity than sharing a
geocoding function would be, at the small cost of a duplicated concept.

No API key required for either endpoint (non-commercial free tier,
10,000 requests/day).
"""

import httpx

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# WMO weather interpretation codes -> human-readable text. We translate
# these here, in the tool layer, so the LLM never has to know what a
# "code 61" means - same "clean data in, clean data out" pattern used in
# tools/attractions.py.
WMO_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    56: "Light freezing drizzle", 57: "Dense freezing drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    66: "Light freezing rain", 67: "Heavy freezing rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
}


def get_city_coordinates(city: str) -> tuple[float, float]:
    """Look up a city's lat/lon via Open-Meteo Geocoding. Raises ValueError if not found."""
    response = httpx.get(
        GEOCODE_URL,
        params={"name": city, "count": 1, "language": "en", "format": "json"},
        timeout=10.0,
    )
    response.raise_for_status()
    results = response.json().get("results", [])

    if not results:
        raise ValueError(f"Could not find coordinates for '{city}'")

    return results[0]["latitude"], results[0]["longitude"]


def get_weather_forecast(
    lat: float, lon: float, start_date: str, end_date: str
) -> list[dict]:
    """
    Fetch daily forecast data for the given date range.

    NOTE (a real, worth-knowing limitation): Open-Meteo's free forecast API
    only covers roughly the next 16 days. Trips further out than that will
    get an empty or partial response - the agent should surface that
    clearly rather than let the LLM silently hallucinate a forecast.

    Returns a cleaned list of dicts: date, condition, temp_high_c,
    temp_low_c, precipitation_mm.
    """
    response = httpx.get(
        FORECAST_URL,
        params={
            "latitude": lat,
            "longitude": lon,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "auto",
            "start_date": start_date,
            "end_date": end_date,
        },
        timeout=10.0,
    )
    response.raise_for_status()
    daily = response.json().get("daily", {})

    dates = daily.get("time", [])
    codes = daily.get("weathercode", [])
    highs = daily.get("temperature_2m_max", [])
    lows = daily.get("temperature_2m_min", [])
    precip = daily.get("precipitation_sum", [])

    return [
        {
            "date": dates[i],
            "condition": WMO_CODES.get(codes[i], "Unknown"),
            "temp_high_c": highs[i],
            "temp_low_c": lows[i],
            "precipitation_mm": precip[i],
        }
        for i in range(len(dates))
    ]
