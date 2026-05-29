"""
Gemini formatting layer.

Gemini's only role is to rewrite the deterministic fallback answer in
traveller-friendly language. It must not make new recommendations.
"""
from __future__ import annotations
import json
import logging
import os

import google.generativeai as genai

from app.models.schemas import AnalysisBlock, AnswerBlock, AnswerSection, EvidenceBlock

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are TravelSmarter's Redemption Advisor.

Use only the provided evidence and computed analysis.
Do not invent prices, points, availability, taxes, fees, rules, or travel dates.
If something is missing, say it cannot be confirmed.

Write a traveller-friendly answer.

Required structure — respond with valid JSON only, no markdown fences:
{
  "title": "...",
  "summary": "...",
  "sections": [
    {"heading": "Best Redemption Option", "bullets": ["..."]},
    {"heading": "Why This Is Useful", "bullets": ["..."]},
    {"heading": "Evidence Used", "bullets": ["..."]},
    {"heading": "What I Cannot Confirm", "bullets": ["..."]}
  ]
}

Keep it concise, clear, and useful for a traveller.
Avoid developer-style language.
"""


def _build_user_message(evidence: EvidenceBlock, analysis: AnalysisBlock) -> str:
    evidence_dict = {
        "points_balance": evidence.points_balance,
        "currency": evidence.currency,
        "redemption_options": [
            {
                "id": o.id,
                "label": o.label,
                "type": o.type,
                "points_required": o.points_required,
                "cash_value": o.cash_value,
                "availability": o.availability,
                "value_per_point": o.value_per_point,
            }
            for o in evidence.redemption_options
        ],
    }
    analysis_dict = {
        "best_option_id": analysis.best_option_id,
        "best_option_label": analysis.best_option_label,
        "value_per_point": analysis.value_per_point,
        "remaining_points": analysis.remaining_points,
    }
    return (
        f"Evidence:\n{json.dumps(evidence_dict, indent=2)}\n\n"
        f"Computed analysis:\n{json.dumps(analysis_dict, indent=2)}"
    )


def rewrite_with_gemini(
    evidence: EvidenceBlock,
    analysis: AnalysisBlock,
) -> AnswerBlock | None:
    """
    Ask Gemini to produce a traveller-friendly AnswerBlock.
    Returns None if the API key is missing, the call fails, or the response
    cannot be parsed — the caller must use the deterministic fallback.
    """
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        logger.warning("GEMINI_API_KEY not set — using deterministic fallback")
        return None

    try:
        logger.info("Calling Gemini (gemini-2.0-flash)…")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=_SYSTEM_PROMPT,
        )
        response = model.generate_content(_build_user_message(evidence, analysis))
        raw = response.text.strip()

        # Strip accidental markdown fences
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        data = json.loads(raw)
        sections = [
            AnswerSection(heading=s["heading"], bullets=s["bullets"])
            for s in data["sections"]
        ]
        logger.info("Gemini response parsed successfully")
        return AnswerBlock(
            title=data["title"],
            summary=data["summary"],
            sections=sections,
        )
    except Exception as e:
        logger.error("Gemini call failed: %s — using deterministic fallback", e)
        return None
