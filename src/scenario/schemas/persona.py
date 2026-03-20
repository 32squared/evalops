from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScenarioPersona(BaseModel):
    model_config = ConfigDict(extra="allow")

    profile: dict[str, Any] = Field(default_factory=dict, description="연령, 성별, 병력 등 기본 프로필")
    preferences: dict[str, Any] = Field(default_factory=dict, description="응답 스타일, 언어, 행동 선호")
    constraints: dict[str, Any] = Field(default_factory=dict, description="시간, 비용, 접근성 등 제약")
