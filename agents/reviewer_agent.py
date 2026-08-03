"""
Reviewer Agent.

Responsibility (per spec): validate budget constraints, user preferences,
number of travel days, weather suitability, scheduling conflicts, activity
overload, overall quality. Return structured feedback if problems exist.

Design pattern (same as the Budget Agent): split checks into two kinds.
- HARD checks: objective facts Python can verify exactly (day count,
  whether cost exceeds budget). Never delegate these to LLM judgment.
- SOFT checks: genuine judgment calls (does this itinerary feel
  well-paced? does day 3's plan actually suit drizzly weather?). These
  need real reasoning, so the LLM handles them.
"""

from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import settings
from models.review import ReviewerAgentInput, ReviewResult, ReviewIssue
from utils.logger import logger

SYSTEM_PROMPT = """You are a meticulous travel itinerary reviewer. You will
be given a proposed day-by-day itinerary, along with the original
attraction rankings, weather forecast, and budget breakdown it was built
from.

Check for:
1. User preference match - does the itinerary reflect the attraction
   categories that were ranked highly?
2. Weather suitability - do outdoor activities land on good-weather days,
   and indoor activities on bad-weather days?
3. Activity overload - is any day overpacked (more than ~4 activities) or
   suspiciously empty?
4. Overall quality and coherence

Set approved=true only if the itinerary is genuinely good. If you find
real issues, set approved=false, list them in `issues`, and write specific,
actionable `feedback_for_revision` the itinerary planner can act on
directly (e.g. "Move the museum visit from Day 1 to Day 3, since Day 3 has
rain and Day 1 is clear")."""


def _run_hard_checks(input_data: ReviewerAgentInput) -> list[ReviewIssue]:
    """Deterministic, objective checks - never delegate these to the LLM."""
    issues = []

    actual_days = len(input_data.itinerary_output.days)
    if actual_days != input_data.trip_duration_days:
        issues.append(ReviewIssue(
            category="scheduling",
            description=f"Itinerary has {actual_days} days but the trip is "
                        f"{input_data.trip_duration_days} days long.",
        ))

    if input_data.budget_output.remaining_budget_inr < 0:
        issues.append(ReviewIssue(
            category="budget",
            description=f"Estimated cost exceeds budget by "
                        f"₹{-input_data.budget_output.remaining_budget_inr:,.2f}.",
        ))

    all_activities = [
        activity for day in input_data.itinerary_output.days for activity in day.activities
    ]
    duplicates = {name for name in all_activities if all_activities.count(name) > 1}
    if duplicates:
        issues.append(ReviewIssue(
            category="scheduling",
            description=f"These attractions are scheduled on more than one day: "
                        f"{', '.join(sorted(duplicates))}.",
        ))

    if issues:
        logger.warning(f"Reviewer Agent: {len(issues)} hard check(s) failed: "
                       f"{[i.description for i in issues]}")

    return issues


def run_reviewer_agent(input_data: ReviewerAgentInput) -> ReviewResult:
    settings.validate()
    logger.info("Reviewer Agent: reviewing proposed itinerary")

    hard_issues = _run_hard_checks(input_data)

    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
    )
    structured_llm = llm.with_structured_output(ReviewResult)

    days_text = "\n".join(
        f"Day {d.day_number} ({d.date}) - {d.weather_note}\n"
        f"  Activities: {', '.join(d.activities)}\n"
        f"  Notes: {d.notes}"
        for d in input_data.itinerary_output.days
    )

    prompt = f"""{SYSTEM_PROMPT}

Itinerary:
{days_text}

Itinerary summary: {input_data.itinerary_output.summary}
"""

    llm_result = structured_llm.invoke(prompt)

    # Merge deterministic hard issues with the LLM's qualitative findings.
    # Hard issues always force approved=false, regardless of what the LLM decided.
    all_issues = hard_issues + llm_result.issues
    approved = llm_result.approved and not hard_issues

    feedback = llm_result.feedback_for_revision
    if hard_issues:
        hard_feedback = " ".join(issue.description for issue in hard_issues)
        feedback = f"{hard_feedback} {feedback}".strip()

    if approved:
        logger.success("Reviewer Agent: itinerary APPROVED")
    else:
        logger.warning(f"Reviewer Agent: itinerary NOT approved - {len(all_issues)} issue(s). "
                       f"Feedback for revision: {feedback}")

    return ReviewResult(approved=approved, issues=all_issues, feedback_for_revision=feedback)
