"""
Redemption domain service.

All recommendation logic is deterministic — Gemini is only used to
rewrite the final answer in traveller-friendly language.
"""
from __future__ import annotations

from app.models.schemas import (
    AnalysisBlock,
    AnswerBlock,
    AnswerSection,
    EvidenceBlock,
    RedemptionOption,
)
from app.tools.supabase_tools import get_redemption_options, get_user_points


def _to_redemption_option(row: dict) -> RedemptionOption:
    vpp = round(row["cash_value"] / row["points_required"], 4)
    return RedemptionOption(
        id=row["id"],
        label=row["label"],
        type=row["type"],
        points_required=row["points_required"],
        cash_value=row["cash_value"],
        availability=row["availability"],
        value_per_point=vpp,
    )


def build_evidence(user_id: str) -> EvidenceBlock:
    """Fetch raw data from Supabase tools and assemble the evidence block."""
    points_data = get_user_points(user_id)
    options_data = get_redemption_options()

    options = [_to_redemption_option(row) for row in options_data]
    return EvidenceBlock(
        points_balance=points_data["points_balance"],
        currency=points_data["currency"],
        redemption_options=options,
    )


def compute_analysis(evidence: EvidenceBlock) -> AnalysisBlock | None:
    """
    Deterministic ranking logic:
    1. Filter options the user can afford.
    2. Rank by value_per_point descending.
    3. Return the best option or None if none are affordable.
    """
    balance = evidence.points_balance
    affordable = [o for o in evidence.redemption_options if o.points_required <= balance]

    if not affordable:
        return None

    best = max(affordable, key=lambda o: o.value_per_point)
    return AnalysisBlock(
        best_option_id=best.id,
        best_option_label=best.label,
        value_per_point=best.value_per_point,
        remaining_points=balance - best.points_required,
    )


def build_fallback_answer(
    evidence: EvidenceBlock,
    analysis: AnalysisBlock | None,
) -> AnswerBlock:
    """Deterministic fallback — returned when Gemini is unavailable."""
    if analysis is None:
        return AnswerBlock(
            title="No Affordable Redemption Options",
            summary=(
                f"Your current balance of {evidence.points_balance:,} "
                f"{evidence.currency} points is below the minimum required "
                "for any available redemption option."
            ),
            sections=[
                AnswerSection(
                    heading="Available Options",
                    bullets=[
                        f"{o.label} — requires {o.points_required:,} points "
                        f"(you need {o.points_required - evidence.points_balance:,} more)"
                        for o in evidence.redemption_options
                    ],
                ),
                AnswerSection(
                    heading="Caveats & Limitations",
                    bullets=[
                        "Availability is real-time and may change.",
                        "Cash values shown are estimates; actual savings may differ.",
                        "This analysis does not account for taxes or booking fees.",
                    ],
                ),
            ],
        )

    opt = next(
        o for o in evidence.redemption_options if o.id == analysis.best_option_id
    )
    affordable_others = [
        o for o in evidence.redemption_options
        if o.id != analysis.best_option_id and o.points_required <= evidence.points_balance
    ]

    return AnswerBlock(
        title=f"Best Redemption: {analysis.best_option_label}",
        summary=(
            f"Redeem {opt.points_required:,} points for the {opt.label}, "
            f"worth ₹{opt.cash_value:,} — that's ₹{analysis.value_per_point:.2f} "
            f"per point. You will have {analysis.remaining_points:,} points left."
        ),
        sections=[
            AnswerSection(
                heading="Why This Is the Best Option",
                bullets=[
                    f"Highest value per point among affordable options: ₹{analysis.value_per_point:.2f}/pt",
                    f"Cash equivalent: ₹{opt.cash_value:,}",
                    f"Availability: {opt.availability.capitalize()}",
                    f"Points remaining after redemption: {analysis.remaining_points:,}",
                ],
            ),
            AnswerSection(
                heading="Other Affordable Options",
                bullets=(
                    [
                        f"{o.label} — {o.points_required:,} pts → ₹{o.cash_value:,} "
                        f"(₹{o.value_per_point:.2f}/pt, {o.availability})"
                        for o in affordable_others
                    ]
                    or ["No other affordable options at your current balance."]
                ),
            ),
            AnswerSection(
                heading="Caveats & Limitations",
                bullets=[
                    "Availability is real-time and may change without notice.",
                    "Cash values are estimates; actual savings may vary.",
                    "Taxes, booking fees, and surcharges are not included.",
                    "Travel dates and seat availability have not been checked.",
                ],
            ),
        ],
    )
