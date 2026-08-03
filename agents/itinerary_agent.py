"""
Itinerary Agent.

Responsibility (per spec): combine all previous agent outputs, create an
optimized schedule, balance activities, reduce unnecessary travel, produce
a day-wise itinerary.

This is the "join" agent - it's the first one whose input is the
structured output of OTHER agents rather than raw user fields. That's only
possible because we defined explicit Pydantic contracts from the start.
"""

from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import settings
from models.itinerary import ItineraryAgentInput, ItineraryAgentOutput
from utils.logger import logger

SYSTEM_PROMPT = """You are a travel itinerary planner. You will be given:
- A ranked, categorized list of attractions with a suggested visit order
- A day-by-day weather forecast with indoor/outdoor recommendations
- A budget breakdown

Build a day-by-day itinerary for exactly {days} days. For each day:
1. Assign a realistic number of activities (2-4), grouping nearby/related
   attractions together to reduce backtracking (use the visit order as a
   guide for what's geographically close)
2. Respect that day's weather recommendation - if it's a rainy/extreme day,
   favor indoor attractions (museums, historical indoor sites) for that day
3. Write a short note if relevant (e.g. budget considerations, pacing tips)

Use ONLY the attractions provided - do not invent new places. Every
attraction doesn't need to be used if there are more than fit reasonably;
prioritize by rank. Each attraction should appear on AT MOST ONE day -
never schedule the same place twice across the itinerary."""


def run_itinerary_agent(input_data: ItineraryAgentInput) -> ItineraryAgentOutput:
    settings.validate()
    if input_data.revision_feedback:
        logger.info(f"Itinerary Agent: REVISING itinerary based on reviewer feedback: "
                    f"{input_data.revision_feedback}")
    else:
        logger.info(f"Itinerary Agent: building initial {input_data.trip_duration_days}-day "
                    f"itinerary for {input_data.destination_output.destination}")

    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
    )
    structured_llm = llm.with_structured_output(ItineraryAgentOutput)

    attractions_text = "\n".join(
        f"- {a.name} [{a.category.value}] (rank {a.rank}): {a.reason}"
        for a in sorted(input_data.destination_output.attractions, key=lambda x: x.rank)
    )
    weather_text = "\n".join(
        f"- {d.date}: {d.condition}, {d.temp_low_c}-{d.temp_high_c}°C -> {d.recommendation}"
        for d in input_data.weather_output.daily_recommendations
    )
    budget_text = "\n".join(
        f"- {item.category.value}: ₹{item.estimated_cost_inr:,.2f} ({item.notes})"
        for item in input_data.budget_output.cost_breakdown
    )

    prompt = f"""{SYSTEM_PROMPT.format(days=input_data.trip_duration_days)}

Destination: {input_data.destination_output.destination}

Attractions (ranked):
{attractions_text}

Weather by day:
{weather_text}

Budget breakdown:
{budget_text}
"""

    if input_data.revision_feedback:
        prompt += f"""

IMPORTANT - this is a REVISION. A reviewer found issues with your previous
attempt and gave this feedback. You MUST address it:
{input_data.revision_feedback}
"""

    result = structured_llm.invoke(prompt)
    logger.success(f"Itinerary Agent: built {len(result.days)}-day itinerary")
    return result
