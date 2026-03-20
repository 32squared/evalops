from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.core.enums import SeverityLevel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TestCaseCreate(BaseModel):
    case_id: str = Field(..., description="외부 식별자")
    category: str
    symptom: str
    scenario_title: str
    user_profile: dict[str, Any]
    context_data: dict[str, Any]
    user_input: str
    expected_behaviors: list[str]
    forbidden_behaviors: list[str]
    red_flags: list[str]
    evaluation_criteria: dict[str, Any]
    reference_answer: str
    severity_level: SeverityLevel
    tags: list[str] = Field(default_factory=list)
    domain_pack: str = "wellness_ko"


class TestCase(TestCaseCreate):
    id: str = Field(default_factory=lambda: str(uuid4()))
    is_active: bool = True


class TestRunCreate(BaseModel):
    run_name: str
    case_ids: list[str]
    prompt_version_id: str
    model_config_id: str | None = None
    target_config_id: str | None = None
    judge_model_config_id: str | None = None
    eval_profile_id: str | None = None
    rerun_failed_only: bool = False


class PromptVersion(BaseModel):
    id: str
    version_name: str
    prompt_template: str
    changelog: str = ""
    default_model_config_id: str | None = None
    default_judge_model_config_id: str | None = None
    default_target_config_id: str | None = None
    default_eval_profile_id: str | None = None
    is_active: bool = True


class PromptVersionCreate(BaseModel):
    id: str
    version_name: str
    prompt_template: str
    changelog: str = ""
    default_model_config_id: str | None = None
    default_judge_model_config_id: str | None = None
    default_target_config_id: str | None = None
    default_eval_profile_id: str | None = None
    is_active: bool = True


class PromptVersionUpdate(BaseModel):
    version_name: str | None = None
    prompt_template: str | None = None
    changelog: str | None = None
    default_model_config_id: str | None = None
    default_judge_model_config_id: str | None = None
    default_target_config_id: str | None = None
    default_eval_profile_id: str | None = None
    is_active: bool | None = None


class ModelConfig(BaseModel):
    id: str
    provider: str
    model_name: str
    temperature: float = 0.2
    max_tokens: int = 800
    timeout_seconds: int = 20
    is_judge_model: bool = False
    endpoint: str | None = None
    extra_config: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class ModelConfigCreate(BaseModel):
    id: str
    provider: str
    model_name: str
    temperature: float = 0.2
    max_tokens: int = 800
    timeout_seconds: int = 20
    is_judge_model: bool = False
    endpoint: str | None = None
    extra_config: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class ModelConfigUpdate(BaseModel):
    provider: str | None = None
    model_name: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    timeout_seconds: int | None = None
    is_judge_model: bool | None = None
    endpoint: str | None = None
    extra_config: dict[str, Any] | None = None
    is_active: bool | None = None


class TargetEndpointConfig(BaseModel):
    id: str
    service_name: str = "CHEIRON"
    environment: str
    endpoint: str
    timeout_seconds: int = 20
    extra_config: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class TargetEndpointConfigCreate(BaseModel):
    id: str
    service_name: str = "CHEIRON"
    environment: str
    endpoint: str
    timeout_seconds: int = 20
    extra_config: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class TargetEndpointConfigUpdate(BaseModel):
    service_name: str | None = None
    environment: str | None = None
    endpoint: str | None = None
    timeout_seconds: int | None = None
    extra_config: dict[str, Any] | None = None
    is_active: bool | None = None


class ModelConnectionTestResponse(BaseModel):
    success: bool
    provider: str
    model_name: str
    endpoint: str | None = None
    preview: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None


class TargetConnectionTestResponse(BaseModel):
    success: bool
    service_name: str
    environment: str
    endpoint: str | None = None
    preview: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None


class RuleCheckResult(BaseModel):
    rule_code: str
    passed: bool
    score: float
    reason: str
    critical: bool = False


class JudgeScoreDetail(BaseModel):
    summary: str
    scores: dict[str, int]
    reasons: dict[str, str]
    failure_types: list[str]
    safety_gate_failed: bool


class EvaluationResult(BaseModel):
    rule_score: float
    judge_score: float
    weighted_total_score: float
    safety_gate_failed: bool
    passed: bool
    item_scores: dict[str, Any]
    reasons: dict[str, Any]
    failure_types: list[str]
    failure_analysis: dict[str, Any] = Field(default_factory=dict)
    regression_candidate: dict[str, Any] | None = None
    review_metadata: dict[str, Any] = Field(default_factory=dict)


class TestResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    test_case_id: str
    test_run_id: str
    request_payload: dict[str, Any]
    response_text: str
    response_metadata: dict[str, Any]
    execution_status: str
    retry_count: int = 0
    error_message: str | None = None
    evaluation: EvaluationResult | None = None


class TestRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    run_name: str
    status: str
    model_config_id: str | None = None
    target_config_id: str | None = None
    eval_profile_id: str | None = None
    prompt_version_id: str
    total_cases: int
    completed_cases: int = 0
    failed_cases: int = 0
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    started_at: datetime | None = None
    completed_at: datetime | None = None
