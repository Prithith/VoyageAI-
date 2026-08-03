"""
Tests for tools/attractions.py, mocking httpx so these run instantly with
no network calls, no API key, and no dependency on Geoapify being up.

This is the payoff of keeping tools/ free of LLM code: we can fully test
the HTTP + data-cleanup logic in isolation.
"""

from unittest.mock import patch, MagicMock

from tools.attractions import get_city_coordinates, search_attractions


def _mock_response(json_data: dict) -> MagicMock:
    mock_resp = MagicMock()
    mock_resp.json.return_value = json_data
    mock_resp.raise_for_status.return_value = None
    return mock_resp


@patch("tools.attractions.httpx.get")
def test_get_city_coordinates_parses_result(mock_get):
    mock_get.return_value = _mock_response({"results": [{"lat": 26.9124, "lon": 75.7873}]})

    lat, lon = get_city_coordinates("Jaipur", api_key="fake-key")

    assert lat == 26.9124
    assert lon == 75.7873


@patch("tools.attractions.httpx.get")
def test_get_city_coordinates_raises_when_not_found(mock_get):
    mock_get.return_value = _mock_response({"results": []})

    try:
        get_city_coordinates("Nowhereville", api_key="fake-key")
        assert False, "should have raised ValueError"
    except ValueError:
        pass


@patch("tools.attractions.httpx.get")
def test_search_attractions_skips_unnamed_places(mock_get):
    # One named place, one unnamed - the unnamed one should be dropped
    mock_get.return_value = _mock_response({
        "features": [
            {"properties": {"name": "Amer Fort", "categories": ["tourism.sights"], "distance": 500}},
            {"properties": {"categories": ["tourism.sights"], "distance": 600}},  # no name
        ]
    })

    results = search_attractions(26.9, 75.8, interests=["history"], api_key="fake-key")

    assert len(results) == 1
    assert results[0]["name"] == "Amer Fort"


@patch("tools.attractions.httpx.get")
def test_search_attractions_deduplicates_across_categories(mock_get):
    # Same place could show up under two different category queries
    mock_get.return_value = _mock_response({
        "features": [
            {"properties": {"name": "City Palace", "categories": ["tourism.sights"], "distance": 300}},
        ]
    })

    # interests map to 2 different Geoapify categories -> 2 calls, same mocked result each time
    results = search_attractions(26.9, 75.8, interests=["history", "museums"], api_key="fake-key")

    names = [r["name"] for r in results]
    assert names.count("City Palace") == 1
