"""
Standalone test for the Destination Agent — run this directly to see
real output before we wire anything into a bigger graph.

Run with: python test_destination_agent.py
"""

from agents.destination_agent import run_destination_agent
from models.destination import DestinationAgentInput

if __name__ == "__main__":
    test_input = DestinationAgentInput(
        destination="Paris",
        interests=["history", "food", "museums"],
        trip_duration_days=3,
    )

    result = run_destination_agent(test_input)

    print("\n📍 Destination:", result.destination)
    print("\n🏛️  Ranked Attractions:")
    for a in sorted(result.attractions, key=lambda x: x.rank):
        print(f"  {a.rank}. {a.name} [{a.category.value}] — {a.reason}")

    print("\n🗺️  Recommended Visit Order:")
    for i, name in enumerate(result.recommended_visit_order, 1):
        print(f"  {i}. {name}")
