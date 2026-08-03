"""
Geoapify-based attraction lookup (Geocoding API + Places API).

Why this lives in tools/ separately from agents/: an "agent" is the
reasoning layer (LLM decisions). A "tool" is a plain, boring, deterministic
function that does one real-world action - here, HTTP calls to Geoapify's
dedicated (not shared-community) infrastructure. Keeping them separate means:
  - We can unit test this file with zero LLM calls (mock the HTTP response)
  - If we ever swap data sources again, only this file changes
  - The agent's prompt logic doesn't get tangled up with HTTP/JSON parsing

Requires a free Geoapify API key (https://myprojects.geoapify.com/),
3000 requests/day free, no credit card needed.
"""

import httpx

from utils.logger import logger

GEOCODE_URL = "https://api.geoapify.com/v1/geocode/search"
PLACES_URL = "https://api.geoapify.com/v2/places"

# Maps our internal interest categories to Geoapify's category taxonomy
# (confirmed against https://apidocs.geoapify.com/docs/places/#categories).
# Each interest can map to MULTIPLE categories (e.g. "nightlife" needs both
# bars and nightclubs) - each category is queried and radius-expanded
# INDEPENDENTLY (see search_attractions), so a dense category (bars) can't
# mask a sparse one (beaches) succeeding only at a larger radius.
INTEREST_TO_CATEGORIES = {
    "history": ["tourism.sights", "heritage"],
    "historical": ["tourism.sights", "heritage"],
    "heritage": ["heritage", "tourism.sights"],
    "culture": ["entertainment.culture", "tourism.sights"],
    "art": ["entertainment.culture.gallery", "entertainment.culture.arts_centre"],
    "nature": ["natural", "national_park"],
    "wildlife": ["entertainment.zoo", "natural.protected_area"],
    "museum": ["entertainment.museum"],
    "museums": ["entertainment.museum"],
    "food": ["catering.restaurant"],
    "foodie": ["catering.restaurant", "catering.cafe"],
    "adventure": ["sport", "entertainment.activity_park"],
    "religious": ["religion.place_of_worship"],
    "religion": ["religion.place_of_worship"],
    "entertainment": ["entertainment"],
    "shopping": ["commercial.shopping_mall", "commercial.marketplace"],
    "beach": ["beach", "natural.coastal"],
    "beaches": ["beach", "natural.coastal"],
    "nightlife": ["catering.bar", "catering.pub", "adult.nightclub"],
    "relaxation": ["leisure.spa", "leisure.park", "beach"],
    "relax": ["leisure.spa", "leisure.park"],
    "wellness": ["leisure.spa"],
    "spa": ["leisure.spa"],
    "family": ["entertainment.theme_park", "entertainment.zoo", "entertainment.water_park"],
    "sports": ["sport"],
    "water sports": ["sport", "rental.boat"],
}
DEFAULT_CATEGORIES = ["tourism.attraction", "tourism.sights"]


def get_city_coordinates(city: str, api_key: str) -> tuple[float, float]:
    """
    Look up a place's lat/lon via Geoapify Geocoding. Raises ValueError if
    not found.

    Deliberately does NOT restrict type="city" - destinations like "Goa"
    are a state/region, not a city, and a strict city-type filter can
    silently fail to resolve them well. Letting Geoapify pick its best
    general match is more robust across city/region/country-sized queries.
    """
    response = httpx.get(
        GEOCODE_URL,
        params={"text": city, "format": "json", "limit": 1, "apiKey": api_key},
        timeout=10.0,
    )
    response.raise_for_status()
    results = response.json().get("results", [])

    if not results:
        raise ValueError(f"Could not find coordinates for '{city}'")

    return results[0]["lat"], results[0]["lon"]


def _fetch_category_raw(
    lat: float, lon: float, category: str, api_key: str, radius_meters: int, limit: int
) -> list[dict]:
    """One HTTP call for one category at one radius. Returns raw GeoJSON features."""
    response = httpx.get(
        PLACES_URL,
        params={
            "categories": category,
            "filter": f"circle:{lon},{lat},{radius_meters}",
            "bias": f"proximity:{lon},{lat}",
            "limit": limit,
            "apiKey": api_key,
        },
        timeout=15.0,
    )
    response.raise_for_status()
    return response.json().get("features", [])


def _fetch_category_with_expansion(
    lat: float, lon: float, category: str, api_key: str, base_radius: int, limit: int
) -> list[dict]:
    """
    Try one category at increasing radii until it returns results or we
    give up. This is done PER CATEGORY (not for the whole search) - a
    region-sized destination (e.g. "Goa") might need a much bigger radius
    for a sparse category like `beach` even though a dense category like
    `catering.bar` already succeeds at the base radius. Expanding only the
    whole search when the COMBINED result is empty would let bars mask a
    beach category that genuinely needed more room to find anything.
    """
    radii_to_try = [base_radius, base_radius * 3, base_radius * 8]

    for i, radius in enumerate(radii_to_try):
        features = _fetch_category_raw(lat, lon, category, api_key, radius, limit)
        if features:
            if i > 0:
                logger.info(f"Attractions tool: '{category}' found {len(features)} results "
                           f"after expanding radius to {radius/1000:.0f}km")
            return features
        logger.debug(f"Attractions tool: '{category}' got 0 results at {radius/1000:.0f}km"
                    f"{' - expanding' if i < len(radii_to_try) - 1 else ' - giving up'}")

    return []


def search_attractions(
    lat: float,
    lon: float,
    interests: list[str],
    api_key: str,
    radius_meters: int = 10_000,
    limit_per_category: int = 12,
) -> list[dict]:
    """
    Fetch nearby points of interest via Geoapify Places API.

    Two resilience/quality mechanisms combined here:
    1. Each interest category is queried (and radius-expanded) INDEPENDENTLY
       - see _fetch_category_with_expansion - so a dense category (bars)
       succeeding early can't prevent a sparse one (beaches) from getting
       its own chance at a larger radius.
    2. Named POIs (bars, restaurants) almost always have a `name` tag in
       OSM. Natural features like beaches often don't - they're just a
       shape on the map. We fall back to `address_line1` (a locality name)
       rather than silently dropping every unnamed beach.

    Returns a cleaned, deduplicated list of dicts: name, category, distance_meters.
    """
    categories: set[str] = set()
    for interest in interests:
        mapped = INTEREST_TO_CATEGORIES.get(interest.lower())
        if mapped:
            categories.update(mapped)
    if not categories:
        categories.update(DEFAULT_CATEGORIES)

    seen_names = set()
    cleaned = []

    for category in categories:
        features = _fetch_category_with_expansion(
            lat, lon, category, api_key, base_radius=radius_meters, limit=limit_per_category
        )

        for feature in features:
            props = feature.get("properties", {})
            name = props.get("name") or props.get("address_line1")
            if not name or name in seen_names:
                continue  # skip genuinely unidentifiable/duplicate places
            seen_names.add(name)

            categories_list = props.get("categories", [])
            place_category = categories_list[-1] if categories_list else category

            cleaned.append({
                "name": name,
                "category": place_category,
                "distance_meters": round(props.get("distance", 0)),
            })

    return cleaned
