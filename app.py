"""
VoyageAI - main entry point.

Takes a plain-English trip request, runs it through the full multi-agent
graph (Orchestrator -> Destination/Weather/Budget in parallel -> Itinerary
-> Reviewer, with automatic revision looping), and prints the final result.

Run with: python app.py
"""

from config.settings import settings
from workflows.graph import build_graph
from utils.logger import logger


def print_itinerary(final_state: dict) -> None:
    """Pretty-print the final graph state as a readable trip plan."""
    parsed = final_state["parsed"]
    destination_output = final_state["destination_output"]
    weather_output = final_state["weather_output"]
    budget_output = final_state["budget_output"]
    itinerary_output = final_state["itinerary_output"]
    review_output = final_state["review_output"]
    revision_count = final_state.get("revision_count", 0)

    print("\n" + "=" * 60)
    print(f"  TRIP PLAN: {parsed.destination.upper()}")
    print("=" * 60)

    print(f"\nFrom {parsed.departure_city} | {parsed.trip_duration_days} days "
          f"({parsed.start_date} to {parsed.end_date}) | Budget: ₹{parsed.budget_inr:,.0f}")

    print(f"\n🌦️  {weather_output.weather_summary}")
    if weather_output.alerts:
        for alert in weather_output.alerts:
            print(f"   ⚠️  {alert}")

    print(f"\n💰 Budget: ₹{budget_output.total_estimated_cost_inr:,.2f} estimated "
          f"of ₹{budget_output.total_budget_inr:,.2f}")
    for item in budget_output.cost_breakdown:
        print(f"   - {item.category.value.replace('_', ' ').capitalize()}: "
              f"₹{item.estimated_cost_inr:,.2f}")
    for warning in budget_output.warnings:
        print(f"   ⚠️  {warning}")

    print(f"\n📅 {itinerary_output.summary}")
    for day in itinerary_output.days:
        print(f"\n  Day {day.day_number} ({day.date}) — {day.weather_note}")
        for activity in day.activities:
            print(f"    • {activity}")
        if day.notes:
            print(f"    note: {day.notes}")

    print(f"\n{'✅ Reviewer approved' if review_output.approved else '⚠️  Reviewer flagged remaining issues'} "
          f"(after {revision_count} revision{'s' if revision_count != 1 else ''})")
    print("\n" + "=" * 60)


def main() -> None:
    settings.validate()
    settings.validate_geoapify()

    print("🌍 VoyageAI - Agentic Trip Planner")
    print("Describe your trip: destination, interests, budget (INR), dates, departure city.")
    print("Example: \"Plan a 3-day trip to Jaipur from 2026-08-10 to 2026-08-12, "
          "departing from Delhi. I love history, food, and museums. My budget is ₹40,000.\"\n")

    raw_request = input("Your trip request: ").strip()
    if not raw_request:
        print("No request entered - exiting.")
        return

    logger.info("Starting VoyageAI pipeline")
    app_graph = build_graph()

    try:
        final_state = app_graph.invoke({"raw_request": raw_request})
    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        print(f"\n❌ Something went wrong: {e}")
        return

    print_itinerary(final_state)


if __name__ == "__main__":
    main()
