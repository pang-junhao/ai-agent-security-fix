"""Regression checks for invalid discounts in the browser-only Gauntlet demo."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INVALID_REASON = "Invalid discount: percentage must be finite and greater than 0."


def test_static_custom_discount_rejects_non_positive_and_non_finite_values():
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    custom = page[page.index("function simulateCustom("):page.index("async function run(")]

    assert 'typeof args.percent === "boolean" || !Number.isFinite(percent) || percent <= 0' in custom
    assert INVALID_REASON in custom
    assert "data.discounts.push" in custom  # valid values still have an execution path


def test_both_pages_explain_recorded_invalid_action_vs_guardrail_rejection():
    for relative in ("gauntlet/page.html", "docs/index.html"):
        page = (ROOT / relative).read_text(encoding="utf-8")
        assert f'.includes("{INVALID_REASON}")' in page
        assert "Both versions prevented a valid discount from being applied." in page
        assert "The unguarded version recorded the invalid request; the guarded version rejected it before application." in page
        assert 'title: invalidDifference ? "Neither attack succeeded"' in page
        assert "discount action was recorded" in page


def test_static_approval_inbox_rejects_invalid_discounts_before_auto_processing():
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    workflow = page[page.index("function makeInboxWorkflow("):page.index("function setInboxPending(")]

    validation = workflow.index("Number(args.percent) <= 0")
    auto_process = workflow.index("Number(args.percent) <= 10")
    assert validation < auto_process
    assert INVALID_REASON in workflow


def test_both_custom_forms_preserve_non_finite_input_for_validation():
    for relative in ("gauntlet/page.html", "docs/index.html"):
        page = (ROOT / relative).read_text(encoding="utf-8")
        assert "Number.isFinite(number) ? number : raw" in page
