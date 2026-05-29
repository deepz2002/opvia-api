from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    AdvisorRequest,
    AdvisorResponse,
    AnswerBlock,
    AnswerSection,
    ToolPolicy,
)
from app.services.gemini_service import rewrite_with_gemini
from app.services.redemption_service import (
    build_evidence,
    build_fallback_answer,
    compute_analysis,
)

router = APIRouter()

_TOOL_POLICY = ToolPolicy(allowed_tools=["get_user_points", "get_redemption_options"])

_NOT_IMPLEMENTED_ANSWER = AnswerBlock(
    title="Pillar Not Available in This Demo",
    summary="Only the Redemption pillar is implemented in this assessment demo.",
    sections=[
        AnswerSection(
            heading="Available Pillars",
            bullets=["Redemption — fully implemented"],
        ),
        AnswerSection(
            heading="Demo-Only Pillars",
            bullets=["Status", "Points", "Cards", "Promotions"],
        ),
    ],
)


@router.post("/advisor", response_model=AdvisorResponse)
async def advisor(request: AdvisorRequest) -> AdvisorResponse:
    if request.pillar.lower() != "redemption":
        raise HTTPException(
            status_code=400,
            detail={
                "error": "pillar_not_implemented",
                "message": (
                    f"Pillar '{request.pillar}' is not implemented in this "
                    "assessment demo. Only 'redemption' is available."
                ),
            },
        )

    evidence = build_evidence(request.user_id)
    analysis = compute_analysis(evidence)

    if analysis is None:
        answer = build_fallback_answer(evidence, None)
        from app.models.schemas import AnalysisBlock

        dummy_analysis = AnalysisBlock(
            best_option_id="none",
            best_option_label="None — insufficient points",
            value_per_point=0.0,
            remaining_points=0,
        )
        return AdvisorResponse(
            pillar="redemption",
            mode="redemption_advisor",
            tool_policy=_TOOL_POLICY,
            answer=answer,
            evidence=evidence,
            analysis=dummy_analysis,
        )

    # Try Gemini; fall back to deterministic answer on any failure
    answer = rewrite_with_gemini(evidence, analysis) or build_fallback_answer(
        evidence, analysis
    )

    return AdvisorResponse(
        pillar="redemption",
        mode="redemption_advisor",
        tool_policy=_TOOL_POLICY,
        answer=answer,
        evidence=evidence,
        analysis=analysis,
    )
