"""
Tests for the Reviewer Agent's deterministic hard checks (_run_hard_checks).

Again, zero mocking - these are objective, rule-based checks on plain
Pydantic data, exactly the kind of logic that should never depend on an
LLM call to verify.
"""

from agents.reviewer_agent import _run_hard_checks
from models.review import ReviewerAgentInput
from models.itinerary import ItineraryAgentOutput, DayPlan
from models.destination import DestinationAgentOutput, Attraction, InterestCategory
from models.weather import WeatherAgentOutput, DailyWeather
from models.budget import BudgetAgentOutput, CostBreakdownItem, BudgetCategory


def _make_input(days: list[DayPlan], remaining_budget_inr: float, trip_duration_days: int):
    """Builds a minimal-but-valid ReviewerAgentInput for testing."""
    destination_output = DestinationAgentOutput(
        destination="Testville",
        attractions=[
            Attraction(name="Museum A", category=InterestCategory.MUSEUM, reason="x", rank=1)
        ],
        recommended_visit_order=["Museum A"],
    )
    weather_output = WeatherAgentOutput(
        destination="Testville",
        weather_summary="Sunny",
        daily_recommendations=[
            DailyWeather(date="2026-01-01", condition="Clear", temp_high_c=25,
                         temp_low_c=15, precipitation_mm=0, recommendation="Go outside")
        ],
    )
    budget_output = BudgetAgentOutput(
        destination="Testville",
        total_budget_inr=40_000,
        cost_breakdown=[
            CostBreakdownItem(category=BudgetCategory.FOOD, estimated_cost_inr=5_000, notes="x")
        ],
        total_estimated_cost_inr=40_000 - remaining_budget_inr,
        remaining_budget_inr=remaining_budget_inr,
        warnings=[],
    )
    itinerary_output = ItineraryAgentOutput(
        destination="Testville", days=days, summary="Test itinerary"
    )
    return ReviewerAgentInput(
        itinerary_output=itinerary_output,
        destination_output=destination_output,
        weather_output=weather_output,
        budget_output=budget_output,
        trip_duration_days=trip_duration_days,
    )


def test_correct_day_count_passes():
    days = [DayPlan(day_number=1, date="2026-01-01", weather_note="x", activities=["Museum A"])]
    input_data = _make_input(days, remaining_budget_inr=5_000, trip_duration_days=1)

    assert _run_hard_checks(input_data) == []


def test_wrong_day_count_flagged():
    days = [DayPlan(day_number=1, date="2026-01-01", weather_note="x", activities=["Museum A"])]
    input_data = _make_input(days, remaining_budget_inr=5_000, trip_duration_days=3)

    issues = _run_hard_checks(input_data)
    assert len(issues) == 1
    assert issues[0].category == "scheduling"


def test_over_budget_flagged():
    days = [DayPlan(day_number=1, date="2026-01-01", weather_note="x", activities=["Museum A"])]
    input_data = _make_input(days, remaining_budget_inr=-1_000, trip_duration_days=1)

    issues = _run_hard_checks(input_data)
    assert any(i.category == "budget" for i in issues)


def test_duplicate_attraction_across_days_flagged():
    days = [
        DayPlan(day_number=1, date="2026-01-01", weather_note="x", activities=["Museum A"]),
        DayPlan(day_number=2, date="2026-01-02", weather_note="x", activities=["Museum A"]),
    ]
    input_data = _make_input(days, remaining_budget_inr=5_000, trip_duration_days=2)

    issues = _run_hard_checks(input_data)
    assert any("Museum A" in i.description for i in issues)


def test_multiple_issues_all_reported():
    # Wrong day count AND over budget AND duplicate - all three should show up
    days = [
        DayPlan(day_number=1, date="2026-01-01", weather_note="x", activities=["Museum A"]),
        DayPlan(day_number=2, date="2026-01-02", weather_note="x", activities=["Museum A"]),
    ]
    input_data = _make_input(days, remaining_budget_inr=-500, trip_duration_days=5)

    issues = _run_hard_checks(input_data)
    categories = {i.category for i in issues}
    assert "scheduling" in categories
    assert "budget" in categories
    assert len(issues) == 3
