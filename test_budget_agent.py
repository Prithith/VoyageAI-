"""
Standalone test for the Budget Agent.

Run with: python test_budget_agent.py
"""

from agents.budget_agent import run_budget_agent
from models.budget import BudgetAgentInput

if __name__ == "__main__":
    test_input = BudgetAgentInput(
        destination="Paris",
        departure_city="Delhi",
        budget_inr=150_000,
        trip_duration_days=3,
    )

    result = run_budget_agent(test_input)

    print("\n📍 Destination:", result.destination)
    print(f"💰 Total Budget: ₹{result.total_budget_inr:,.2f}")

    print("\n📊 Cost Breakdown:")
    for item in result.cost_breakdown:
        print(f"  {item.category.value.replace('_', ' ').capitalize()}: "
              f"₹{item.estimated_cost_inr:,.2f} — {item.notes}")

    print(f"\n🧮 Total Estimated Cost: ₹{result.total_estimated_cost_inr:,.2f}")
    print(f"💵 Remaining Budget: ₹{result.remaining_budget_inr:,.2f}")

    if result.warnings:
        print("\n⚠️  Warnings:")
        for w in result.warnings:
            print(f"  - {w}")
    else:
        print("\n✅ No budget warnings")
