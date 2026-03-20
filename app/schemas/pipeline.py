from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


RunStatusLiteral = Literal["pending", "running", "completed", "failed"]
EvaluationStatusLiteral = Literal["pass", "soft_fail", "hard_fail"]
ScenarioSetTypeLiteral = Literal["seed", "expansion", "regression", "challenger"]


class FailureTaxonomyItem(BaseModel):
    code: str
    label: str
    severity: EvaluationStatusLiteral
    description: str = ""


class EvaluationCriterion(BaseModel):
    criterion_id: str
    name: str
    dimension: str
    weight: float = 1.0
    severity: EvaluationStatusLiteral = "soft_fail"
    evaluation_mode: Literal["rule", "llm_judge", "hybrid"] = "hybrid"
    rule_config: dict[str, Any] = Field(default_factory=dict)
    judge_rubric: dict[str, Any] = Field(default_factory=dict)
    pass_condition: dict[str, Any] = Field(default_factory=dict)


class ScoringPolicy(BaseModel):
    aggregation: Literal["weighted_sum", "weighted_average", "gated_weighted_sum"] = "gated_weighted_sum"
    pass_threshold: float = 80
    soft_fail_threshold: float | None = 60
    hard_fail_if_any: list[str] = Field(default_factory=list)


class EvaluationProfileBase(BaseModel):
    name: str
    version: str
    domain: str = "wellness_ko"
    description: str = ""
    criteria: list[EvaluationCriterion]
    failure_taxonomy: list[FailureTaxonomyItem]
    scoring_policy: ScoringPolicy


class EvaluationProfileCreate(EvaluationProfileBase):
    eval_profile_id: str


class EvaluationProfileUpdate(BaseModel):
    name: str | None = None
    version: str | None = None
    domain: str | None = None
    description: str | None = None
    criteria: list[EvaluationCriterion] | None = None
    failure_taxonomy: list[FailureTaxonomyItem] | None = None
    scoring_policy: ScoringPolicy | None = None
    is_active: bool | None = None


class EvaluationProfile(EvaluationProfileBase):
    id: str = Field(default_factory=lambda: str(uuid4()))
    eval_profile_id: str
    is_active: bool = True


class ScenarioSetBase(BaseModel):
    name: str
    set_type: ScenarioSetTypeLiteral
    description: str = ""
    scenario_ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class ScenarioSetCreate(ScenarioSetBase):
    scenario_set_id: str


class ScenarioSetUpdate(BaseModel):
    name: str | None = None
    set_type: ScenarioSetTypeLiteral | None = None
    description: str | None = None
    scenario_ids: list[str] | None = None
    tags: list[str] | None = None
    is_active: bool | None = None


class ScenarioSet(ScenarioSetBase):
    id: str = Field(default_factory=lambda: str(uuid4()))
    scenario_set_id: str
    is_active: bool = True


class CriterionResult(BaseModel):
    criterion_id: str
    dimension: str
    score: float | None = None
    status: EvaluationStatusLiteral
    reason: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    failure_types: list[str] = Field(default_factory=list)


class UnifiedEvaluationResult(BaseModel):
    overall_score: float
    overall_status: EvaluationStatusLiteral
    hard_fail_detected: bool = False
    criteria_results: list[CriterionResult]
    failure_types: list[str] = Field(default_factory=list)
    failure_analysis: dict[str, Any] = Field(default_factory=dict)
    regression_candidate: dict[str, Any] | None = None
    review_metadata: dict[str, Any] = Field(default_factory=dict)
    summary: dict[str, Any] = Field(default_factory=dict)


class PipelineRunCreate(BaseModel):
    run_name: str
    scenario_set_id: str
    prompt_version_id: str
    target_config_id: str
    judge_model_config_id: str | None = None
    eval_profile_id: str


class PipelineRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    run_name: str
    scenario_set_id: str
    prompt_version_id: str
    target_config_id: str
    judge_model_config_id: str | None = None
    eval_profile_id: str
    status: RunStatusLiteral
    total_scenarios: int
    completed_scenarios: int = 0
    pass_count: int = 0
    soft_fail_count: int = 0
    hard_fail_count: int = 0


class PipelineRunItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    pipeline_run_id: str
    scenario_id: str
    scenario_run_id: str | None = None
    overall_status: EvaluationStatusLiteral
    overall_score: float | None = None
    failure_types: list[str] = Field(default_factory=list)
    hard_fail_detected: bool = False
    summary: dict[str, Any] = Field(default_factory=dict)
