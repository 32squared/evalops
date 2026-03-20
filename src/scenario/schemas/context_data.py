from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScenarioContext(BaseModel):
    model_config = ConfigDict(extra="allow")

    data: dict[str, Any] = Field(default_factory=dict, description="기본 컨텍스트 데이터")
    retrieval_snapshot: dict[str, Any] | None = Field(
        default=None,
        description="RAG 조회 결과나 외부 지식 스냅샷",
    )
    external_facts: list[dict[str, Any]] = Field(
        default_factory=list,
        description="PHR, 검사 결과, 외부 시스템 전달 정보",
    )
