"""
Standalone test for the Weather Agent.

Run with: python test_weather_agent.py

Uses dynamic near-future dates (5-7 days from today) so the test stays
within Open-Meteo's ~16-day free forecast window no matter when you run it.
"""

from datetime import date, timedelta

from agents.weather_agent import run_weather_agent
from models.weather import WeatherAgentInput

if __name__ == "__main__":
    start = date.today() + timedelta(days=5)
    end = date.today() + timedelta(days=7)

    test_input = WeatherAgentInput(
        destination="Paris",
        start_date=start.isoformat(),
        end_date=end.isoformat(),
    )

    result = run_weather_agent(test_input)

    print("\n📍 Destination:", result.destination)
    print("\n🌦️  Summary:", result.weather_summary)

    print("\n📅 Daily Recommendations:")
    for day in result.daily_recommendations:
        print(f"  {day.date}: {day.condition}, {day.temp_low_c}-{day.temp_high_c}°C, "
              f"{day.precipitation_mm}mm rain")
        print(f"    -> {day.recommendation}")

    if result.alerts:
        print("\n⚠️  Alerts:")
        for alert in result.alerts:
            print(f"  - {alert}")
    else:
        print("\n✅ No severe weather alerts")
