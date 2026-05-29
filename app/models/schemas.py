from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field


class AdvisorRequest(BaseModel):
    pillar: str
    user_id: str = Field(..., description="UUID of the requesting user")


class AnswerSection(BaseModel):
    heading: str
    bullets: list[str]


class AnswerBlock(BaseModel):
    title: str
    summary: str
    sections: list[AnswerSection]


class RedemptionOption(BaseModel):
    id: str
    label: str
    type: str
    points_required: int
    cash_value: int
    availability: str
    value_per_point: float


class EvidenceBlock(BaseModel):
    points_balance: int
    currency: str
    redemption_options: list[RedemptionOption]


class AnalysisBlock(BaseModel):
    best_option_id: str
    best_option_label: str
    value_per_point: float
    remaining_points: int


class ToolPolicy(BaseModel):
    allowed_tools: list[str]


class AdvisorResponse(BaseModel):
    pillar: str
    mode: str
    tool_policy: ToolPolicy
    answer: AnswerBlock
    evidence: EvidenceBlock
    analysis: AnalysisBlock
