"""
Budget Agent.

Responsibility (per spec, extended for an Indian traveler): estimate
accommodation/transportation/food/activity costs PLUS international
round-trip flight cost from the traveler's Indian departure city, all in
INR, and ensure budget compliance.

Design note (deviation from a literal reading of the spec, flagged as
discussed): there's no good free/public "cost of living" or "flight price"
API, so the LLM estimates costs from its own general knowledge. HOWEVER -
the LLM only ever proposes per-category numbers. All arithmetic (summing,
remaining budget, whether to warn) happens in plain Python below. LLMs are
unreliable at arithmetic - never let the model be the calculator.
"""

from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import settings
from models.budget import BudgetAgentInput, BudgetAgentOutput, CostEstimate
from utils.logger import logger

SYSTEM_PROMPT = """You are a travel budget expert advising an Indian
traveler. You will be given a destination, departure city (in India),
total trip budget (in Indian Rupees / INR), and trip duration in days.

Estimate a realistic cost breakdown across exactly these 5 categories:
accommodation, transportation, food, activities, travel_to_destination.

- travel_to_destination: estimate a realistic ROUND-TRIP cost from the
  departure city to the destination. FIRST determine whether this is a
  DOMESTIC trip (destination is also within India) or an INTERNATIONAL
  trip (destination is outside India), and estimate accordingly:
    - Domestic: typical round-trip flight or train fare between the two
      Indian cities (whichever is more realistic for that route/distance).
    - International: round-trip economy class international airfare for
      that specific route.
  State clearly in the notes whether you treated this as domestic or
  international and why.
- All other categories: local costs during the trip itself.

All figures must be in Indian Rupees (INR) - do not use USD or any other
currency. Base your estimates on realistic, typical costs (consider real
cost of living and typical fares for this specific route). Scale local
costs to roughly match the traveler's stated budget after accounting for
travel_to_destination - if the remaining budget is tight, assume
budget-tier local choices (hostels, public transport, street food) and say
so in the notes; if generous, assume mid-range or upscale choices. Always
explain your assumption for each category in `notes`.

Do NOT calculate totals or remaining budget yourself - only provide the
per-category breakdown."""


def compute_budget_summary(
    cost_breakdown: list, budget_inr: float
) -> tuple[float, float, list[str]]:
    """
    Pure arithmetic, deliberately separated from run_budget_agent so it can
    be unit tested with zero mocking - no LLM call, no HTTP, just numbers
    in, numbers out. See tests/test_budget_math.py.

    Returns (total_estimated, remaining, warnings).
    """
    total_estimated = round(sum(item.estimated_cost_inr for item in cost_breakdown), 2)
    remaining = round(budget_inr - total_estimated, 2)

    warnings: list[str] = []
    if remaining < 0:
        warnings.append(
            f"Estimated cost (₹{total_estimated:,.2f}) exceeds your budget "
            f"(₹{budget_inr:,.2f}) by ₹{-remaining:,.2f}."
        )
    elif remaining < budget_inr * 0.1:
        warnings.append(
            f"Estimated cost leaves only ₹{remaining:,.2f} of buffer "
            f"(less than 10% of your budget) - consider a small contingency fund."
        )

    return total_estimated, remaining, warnings


def run_budget_agent(input_data: BudgetAgentInput) -> BudgetAgentOutput:
    settings.validate()
    logger.info(f"Budget Agent: estimating costs for {input_data.destination} "
                f"(₹{input_data.budget_inr:,.0f} budget, from {input_data.departure_city})")

    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
    )
    structured_llm = llm.with_structured_output(CostEstimate)

    prompt = f"""{SYSTEM_PROMPT}

Destination: {input_data.destination}
Departure city: {input_data.departure_city}
Total budget: ₹{input_data.budget_inr:,.2f} INR
Trip duration: {input_data.trip_duration_days} days
"""

    estimate = structured_llm.invoke(prompt)

    # --- Deterministic arithmetic - never trust the LLM with this ---
    total_estimated, remaining, warnings = compute_budget_summary(
        estimate.cost_breakdown, input_data.budget_inr
    )

    if warnings:
        logger.warning(f"Budget Agent: {warnings[0]}")
    else:
        logger.success(f"Budget Agent: estimate ₹{total_estimated:,.2f} comfortably "
                       f"within ₹{input_data.budget_inr:,.2f} budget")

    return BudgetAgentOutput(
        destination=input_data.destination,
        total_budget_inr=input_data.budget_inr,
        cost_breakdown=estimate.cost_breakdown,
        total_estimated_cost_inr=total_estimated,
        remaining_budget_inr=remaining,
        warnings=warnings,
    )
