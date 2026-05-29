"""
pytest tests for redemption domain logic.
No Supabase or Gemini is called — all data is injected directly.
"""
import pytest

from app.models.schemas import EvidenceBlock, RedemptionOption
from app.services.redemption_service import compute_analysis, build_fallback_answer


# ── Fixtures ──────────────────────────────────────────────────────────────────

def _make_option(
    id: str,
    label: str,
    type: str,
    points_required: int,
    cash_value: int,
    availability: str = "available",
) -> RedemptionOption:
    return RedemptionOption(
        id=id,
        label=label,
        type=type,
        points_required=points_required,
        cash_value=cash_value,
        availability=availability,
        value_per_point=round(cash_value / points_required, 4),
    )


FLIGHT = _make_option("aaa", "Bengaluru → Dubai flight", "flight", 35000, 28000)
HOTEL  = _make_option("bbb", "Dubai hotel stay",         "hotel",  40000, 18000, "limited")
LOUNGE = _make_option("ccc", "Airport lounge voucher",   "voucher",  8000,  2000)

FULL_EVIDENCE = EvidenceBlock(
    points_balance=42000,
    currency="INR",
    redemption_options=[FLIGHT, HOTEL, LOUNGE],
)


# ── Test 1: picks highest value affordable option ─────────────────────────────

def test_picks_highest_value_affordable_option():
    analysis = compute_analysis(FULL_EVIDENCE)
    assert analysis is not None
    # flight: 28000/35000 = 0.80  — lounge: 2000/8000 = 0.25
    assert analysis.best_option_id == "aaa"
    assert analysis.best_option_label == "Bengaluru → Dubai flight"


# ── Test 2: calculates remaining points correctly ─────────────────────────────

def test_calculates_remaining_points():
    analysis = compute_analysis(FULL_EVIDENCE)
    assert analysis is not None
    # 42000 - 35000 = 7000
    assert analysis.remaining_points == 7000


# ── Test 3: does not select an unaffordable option ───────────────────────────

def test_does_not_select_unaffordable_option():
    # User has only 30000 points — hotel (40000) and flight (35000) are too expensive
    evidence = EvidenceBlock(
        points_balance=30000,
        currency="INR",
        redemption_options=[FLIGHT, HOTEL, LOUNGE],
    )
    analysis = compute_analysis(evidence)
    assert analysis is not None
    # Only lounge (8000 pts) is affordable
    assert analysis.best_option_id == "ccc"
    assert analysis.best_option_label == "Airport lounge voucher"


# ── Test 4: handles no affordable option ─────────────────────────────────────

def test_handles_no_affordable_option():
    evidence = EvidenceBlock(
        points_balance=100,
        currency="INR",
        redemption_options=[FLIGHT, HOTEL, LOUNGE],
    )
    analysis = compute_analysis(evidence)
    assert analysis is None


# ── Test 5: fallback answer includes caveats / limitations ───────────────────

def test_fallback_answer_includes_caveats():
    analysis = compute_analysis(FULL_EVIDENCE)
    answer = build_fallback_answer(FULL_EVIDENCE, analysis)

    # Find the caveats section
    caveat_section = next(
        (s for s in answer.sections if "Caveat" in s.heading or "Limitation" in s.heading),
        None,
    )
    assert caveat_section is not None, "Expected a Caveats & Limitations section"
    assert len(caveat_section.bullets) >= 2


def test_fallback_answer_no_affordable_option_includes_caveats():
    evidence = EvidenceBlock(
        points_balance=100,
        currency="INR",
        redemption_options=[FLIGHT, HOTEL, LOUNGE],
    )
    answer = build_fallback_answer(evidence, None)

    caveat_section = next(
        (s for s in answer.sections if "Caveat" in s.heading or "Limitation" in s.heading),
        None,
    )
    assert caveat_section is not None


# ── Test 6: value_per_point calculation ──────────────────────────────────────

def test_value_per_point_is_correct():
    analysis = compute_analysis(FULL_EVIDENCE)
    assert analysis is not None
    # 28000 / 35000 = 0.8
    assert abs(analysis.value_per_point - 0.8) < 1e-4
