"""
Standalone test for the full orchestrated graph - the first time all 4
agents run together as one system instead of being called individually.

Run with: python test_graph.py
"""

from datetime import date, timedelta

from workflows.graph import build_graph

if __name__ == "__main__":
    start = date.today() + timedelta(days=5)
    end = date.today() + timedelta(days=7)

    raw_request = (
        f"Plan a 3-day trip to Jaipur from {start.isoformat()} to {end.isoformat()}, "
        f"departing from Delhi. I love history, food, and museums. My budget is ₹40,000."
    )

    app = build_graph()
    final_state = app.invoke({"raw_request": raw_request})

    parsed = final_state["parsed"]
    print("\n🎯 Orchestrator parsed request:")
    print(f"  {parsed}")

    dest = final_state["destination_output"]
    print(f"\n🏛️  Destination Agent: {len(dest.attractions)} attractions found")
    for a in sorted(dest.attractions, key=lambda x: x.rank)[:3]:
        print(f"    {a.rank}. {a.name} [{a.category.value}]")

    weather = final_state["weather_output"]
    print(f"\n🌦️  Weather Agent: {weather.weather_summary}")

    budget = final_state["budget_output"]
    print(f"\n💰 Budget Agent: ₹{budget.total_estimated_cost_inr:,.2f} estimated "
          f"of ₹{budget.total_budget_inr:,.2f} budget")

    itinerary = final_state["itinerary_output"]
    print(f"\n📅 Itinerary: {itinerary.summary}")
    for day in itinerary.days:
        print(f"\n  Day {day.day_number} ({day.date}) — {day.weather_note}")
        for activity in day.activities:
            print(f"    - {activity}")
        if day.notes:
            print(f"    note: {day.notes}")

    review = final_state["review_output"]
    revision_count = final_state.get("revision_count", 0)
    print(f"\n✅ Reviewer verdict: {'APPROVED' if review.approved else 'NOT approved (max revisions reached)'}"
          f" after {revision_count} revision(s)")
    if review.issues:
        print("  Issues noted:")
        for issue in review.issues:
            print(f"    [{issue.category}] {issue.description}")

    print("\n✅ Full pipeline complete: Orchestrator -> 3 parallel agents -> Itinerary -> Reviewer!")
