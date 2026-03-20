from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


VariationTypeLiteral = Literal[
    "rewrite",
    "persona",
    "context",
    "difficulty",
    "locale",
    "policy",
    "other",
]


class ScenarioTag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(..., description="태그 key")
    value: str = Field(..., description="태그 value")
    score: float | None = Field(default=None, ge=0.0, le=1.0, description="자동 태깅 신뢰도")
    source: str | None = Field(default=None, description="manual, rule, model, pipeline 등")


class ScenarioVariation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    variation_id: str = Field(default_factory=lambda: f"VAR-{uuid4().hex[:8].upper()}")
    variation_type: VariationTypeLiteral = Field(default="other")
    parent_id: str | None = Field(default=None, description="부모 시나리오의 scenario_id")
    rule_id: str | None = Field(default=None, description="적용된 variation rule 식별자")
    strategy: str | None = Field(default=None, description="변형 전략 설명")
    parameters: dict[str, Any] = Field(default_factory=dict, description="변형 파라미터")
    generated_by: str | None = Field(default=None, description="human, llm, pipeline 등")
    notes: str | None = Field(default=None)
