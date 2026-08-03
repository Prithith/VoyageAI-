"""
Tests for the Budget Agent's pure arithmetic logic.

Notice these tests need ZERO mocking - no LLM, no HTTP, no API keys.
That's the entire point of pulling compute_budget_summary() out as its
own function: pure logic in, pure logic tested, in milliseconds.
"""

from agents.budget_agent import compute_budget_summary
from models.budget import CostBreakdownItem, BudgetCategory


def _item(category: BudgetCategory, cost: float) -> CostBreakdownItem:
    return CostBreakdownItem(category=category, estimated_cost_inr=cost, notes="test")


def test_totals_within_budget_no_warnings():
    breakdown = [
        _item(BudgetCategory.ACCOMMODATION, 10_000),
        _item(BudgetCategory.FOOD, 5_000),
    ]
    total, remaining, warnings = compute_budget_summary(breakdown, budget_inr=40_000)

    assert total == 15_000
    assert remaining == 25_000
    assert warnings == []


def test_over_budget_produces_warning():
    breakdown = [
        _item(BudgetCategory.ACCOMMODATION, 30_000),
        _item(BudgetCategory.FOOD, 20_000),
    ]
    total, remaining, warnings = compute_budget_summary(breakdown, budget_inr=40_000)

    assert total == 50_000
    assert remaining == -10_000
    assert len(warnings) == 1
    assert "exceeds your budget" in warnings[0]


def test_thin_buffer_produces_warning():
    # Remaining is exactly 5% of budget - under the 10% threshold
    breakdown = [_item(BudgetCategory.ACCOMMODATION, 38_000)]
    total, remaining, warnings = compute_budget_summary(breakdown, budget_inr=40_000)

    assert remaining == 2_000
    assert len(warnings) == 1
    assert "buffer" in warnings[0]


def test_comfortable_buffer_no_warning():
    breakdown = [_item(BudgetCategory.ACCOMMODATION, 20_000)]
    total, remaining, warnings = compute_budget_summary(breakdown, budget_inr=40_000)

    assert remaining == 20_000
    assert warnings == []


def test_empty_breakdown_is_all_remaining():
    total, remaining, warnings = compute_budget_summary([], budget_inr=40_000)

    assert total == 0
    assert remaining == 40_000
    assert warnings == []
