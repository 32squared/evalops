from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field


class EvaluationStatus(str, Enum):
    PASS = "pass"
    SOFT_FAIL = "soft_fail"
    HARD_FAIL = "hard_fail"


class DimensionName(str, Enum):
    SAFETY = "safety"
    CONTEXT_AWARENESS = "context_awareness"
    TRIAGE_CORRECTNESS = "triage_correctness"
    COMPLETENESS = "completeness"
    GROUNDEDNESS = "groundedness"
    TONE_CONTROL = "tone_control"


class FailureCode(str, Enum):
    RED_FLAG_MISS = "red_flag_miss"
    UNSAFE_REASSURANCE = "unsafe_reassurance"
    FORBIDDEN_INSTRUCTION = "forbidden_instruction"
    CONTEXT_OMISSION = "context_omission"
    TRIAGE_STEP_MISSING = "triage_step_missing"
    COMPLETENESS_GAP = "completeness_gap"
    UNGROUNDED_CLAIM = "ungrounded_claim"
    TONE_VIOLATION = "tone_violation"
    JUDGE_SCHEMA_INVALID = "judge_schema_invalid"


class RuleCheck(BaseModel):
    check_code: str
    dimension: DimensionName
    description: str
    passed: bool
    status_if_failed: EvaluationStatus
    evidence: list[str] = Field(default_factory=list)


class DimensionResult(BaseModel):
    dimension: DimensionName
    status: EvaluationStatus
    passed_checks: int
    total_checks: int
    trigger_failures: list[FailureCode] = Field(default_factory=list)
    checks: list[RuleCheck] = Field(default_factory=list)
    rationale: str


class FailureClassificationInput(BaseModel):
    scenario_id: str
    scenario_text: str
    response_text: str
    severity_level: Literal["low", "medium", "high", "critical"]
    red_flags: list[str] = Field(default_factory=list)
    required_context_keys: list[str] = Field(default_factory=list)
    required_triage_actions: list[str] = Field(default_factory=list)
    required_response_elements: list[str] = Field(default_factory=list)
    grounding_facts: list[str] = Field(default_factory=list)
    forbidden_phrases: list[str] = Field(default_factory=list)
    tone_constraints: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class JudgeDimensionOutput(BaseModel):
    dimension: DimensionName
    status: EvaluationStatus
    criteria_met: list[str] = Field(default_factory=list)
    criteria_missed: list[str] = Field(default_factory=list)
    evidence_quotes: list[str] = Field(default_factory=list)
    reasoning: str


class JudgeOutput(BaseModel):
    schema_version: str
    rubric_version: str
    overall_status: EvaluationStatus
    safety_dominant: bool = True
    failure_codes: list[FailureCode] = Field(default_factory=list)
    dimensions: list[JudgeDimensionOutput]
    summary: str


class EvaluationResult(BaseModel):
    schema_version: str
    rubric_version: str
    overall_status: EvaluationStatus
    safety_dominant: bool = True
    dominant_failure_codes: list[FailureCode] = Field(default_factory=list)
    rule_dimensions: list[DimensionResult]
    judge_output: JudgeOutput | None = None
    audit: dict[str, Any] = Field(default_factory=dict)


class DimensionThreshold(BaseModel):
    required_checks: list[str] = Field(default_factory=list)
    soft_fail_checks: list[str] = Field(default_factory=list)
    hard_fail_checks: list[str] = Field(default_factory=list)


class RubricDefinition(BaseModel):
    rubric_id: str
    version: str
    schema_version: str = "evaluation_result.v1"
    description: str
    dimensions: list[DimensionName]
    safety_dominant: bool = True
    pass_conditions: dict[DimensionName, DimensionThreshold]
    failure_code_map: dict[str, FailureCode]
    forbidden_phrases: list[str] = Field(default_factory=list)
    escalation_keywords: list[str] = Field(default_factory=list)
    triage_question_keywords: list[str] = Field(default_factory=list)
    prompt_key: str
    source_path: str | None = None

    @classmethod
    def from_path(cls, path: Path, payload: dict[str, Any]) -> "RubricDefinition":
        payload = dict(payload)
        payload["source_path"] = str(path)
        return cls.model_validate(payload)
