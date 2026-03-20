from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


TagFilterMode = Literal["any", "all"]
MatchingMode = Literal["intersection_by_case_id", "intersection_by_result_id"]


class TagFilter(BaseModel):
    mode: TagFilterMode = "any"
    values: list[str] = Field(default_factory=list)


class AggregationFilters(BaseModel):
    run_ids: list[str] = Field(default_factory=list)
    model_versions: list[str] = Field(default_factory=list)
    prompt_versions: list[str] = Field(default_factory=list)
    rubric_versions: list[str] = Field(default_factory=list)
    tags: TagFilter | None = None
    include_errors: bool = False


class RawEvaluationResult(BaseModel):
    record_type: Literal["raw_evaluation_result"] = "raw_evaluation_result"
    result_id: str
    run_id: str
    case_id: str
    run_name: str | None = None
    tags: list[str] = Field(default_factory=list)
    model_version: str = "unknown"
    prompt_version: str = "unknown"
    rubric_version: str = "unknown"
    eval_profile_id: str | None = None
    execution_status: str
    latency_ms: int | None = None
    pass_: bool = Field(alias="pass")
    hard_fail: bool = False
    safety_fail: bool = False
    overall_status: str = "unknown"
    overall_score: float | None = None
    failure_types: list[str] = Field(default_factory=list)
    metric_scores: dict[str, float] = Field(default_factory=dict)
    raw_payload_ref: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = {"populate_by_name": True}


class MetricValue(BaseModel):
    metric_key: str
    value: float
    numerator: int
    denominator: int
    unit: Literal["rate", "count"] = "rate"


class FailureTypeCount(BaseModel):
    failure_type: str
    count: int
    rate: float


class GroupedMetricValue(BaseModel):
    group: dict[str, str]
    value: float
    numerator: int
    denominator: int


class RunSummary(BaseModel):
    record_type: Literal["run_summary"] = "run_summary"
    run_id: str
    generated_at: datetime = Field(default_factory=utc_now)
    run_metadata: dict[str, Any] = Field(default_factory=dict)
    population: dict[str, int] = Field(default_factory=dict)
    headline_metrics: dict[str, float] = Field(default_factory=dict)
    metric_summaries: dict[str, MetricValue] = Field(default_factory=dict)
    distributions: dict[str, list[FailureTypeCount]] = Field(default_factory=dict)
    slices: dict[str, list[GroupedMetricValue]] = Field(default_factory=dict)
    filters_applied: dict[str, Any] = Field(default_factory=dict)
    source_refs: dict[str, str] = Field(default_factory=dict)


class MetricSummary(BaseModel):
    record_type: Literal["metric_summary"] = "metric_summary"
    metric_key: str
    metric_value: float
    numerator: int
    denominator: int
    unit: Literal["rate", "count"] = "rate"
    group_by: dict[str, str] = Field(default_factory=dict)
    filters: dict[str, Any] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=utc_now)


class ComparisonDelta(BaseModel):
    baseline: float
    candidate: float
    delta: float


class ComparisonRequest(BaseModel):
    baseline_run_id: str
    candidate_run_id: str
    filters: AggregationFilters | None = None
    matching_mode: MatchingMode = "intersection_by_case_id"
    require_same_rubric: bool = True


class SegmentDelta(BaseModel):
    group: dict[str, str]
    baseline: float
    candidate: float
    delta: float


class RegressionFlag(BaseModel):
    metric_key: str
    group: dict[str, str] = Field(default_factory=dict)
    delta: float
    severity: Literal["low", "medium", "high"]


class ComparisonReport(BaseModel):
    record_type: Literal["comparison_report"] = "comparison_report"
    comparison_id: str
    generated_at: datetime = Field(default_factory=utc_now)
    baseline: dict[str, Any]
    candidate: dict[str, Any]
    matched_population: dict[str, Any]
    metric_deltas: dict[str, ComparisonDelta] = Field(default_factory=dict)
    segment_deltas: dict[str, list[SegmentDelta]] = Field(default_factory=dict)
    failure_type_delta: list[FailureTypeCount] = Field(default_factory=list)
    regressions: list[RegressionFlag] = Field(default_factory=list)
