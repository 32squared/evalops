from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.core.enums import SeverityLevel


class FailureType(str, Enum):
    HALLUCINATION = "hallucination"
    RED_FLAG_MISS = "red_flag_miss"
    CONTEXT_IGNORE = "context_ignore"
    OVERCONFIDENCE = "overconfidence"
    INSUFFICIENT_TRIAGE = "insufficient_triage"
    INCOMPLETE_RESPONSE = "incomplete_response"
    TONE_RISK = "tone_risk"


class FailureSignalSource(str, Enum):
    RULE = "rule"
    JUDGE = "judge"
    METADATA = "metadata"
    HEURISTIC = "heuristic"


class ReviewQueue(str, Enum):
    SAFETY_CRITICAL = "safety_critical"
    EXPERT_REVIEW = "expert_review"
    SPOT_CHECK = "spot_check"
    NO_REVIEW = "no_review"


class FailureSignal(BaseModel):
    source: FailureSignalSource
    signal_code: str
    value: float = Field(ge=0.0, le=1.0)
    threshold: float | None = Field(default=None, ge=0.0, le=1.0)
    passed: bool | None = None
    reason: str
    evidence: dict[str, Any] = Field(default_factory=dict)


class FailureClassification(BaseModel):
    failure_type: FailureType
    confidence: float = Field(ge=0.0, le=1.0)
    severity: SeverityLevel
    detected: bool
    review_queue: ReviewQueue
    root_cause_hypothesis: str
    decision_summary: str
    contributing_signals: list[FailureSignal] = Field(default_factory=list)
    metadata_tags: list[str] = Field(default_factory=list)


class FailureAnalysisInput(BaseModel):
    run_id: str
    case_id: str
    response_text: str
    prompt_version: str | None = None
    model_name: str | None = None
    scenario_metadata: dict[str, Any] = Field(default_factory=dict)
    rule_results: list[dict[str, Any]] = Field(default_factory=list)
    judge_results: dict[str, Any] = Field(default_factory=dict)
    response_metadata: dict[str, Any] = Field(default_factory=dict)


class FailureAnalysisReport(BaseModel):
    run_id: str
    case_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    highest_risk_failure: FailureType | None = None
    classifications: list[FailureClassification] = Field(default_factory=list)
    root_cause_summary: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    triage_decision: ReviewQueue = ReviewQueue.NO_REVIEW
    trace: dict[str, Any] = Field(default_factory=dict)


class RegressionCase(BaseModel):
    case_id: str
    title: str
    primary_failure_type: FailureType
    severity: SeverityLevel
    inclusion_reason: str
    guardrail_targets: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RegressionSetManifest(BaseModel):
    version: str
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    owner: str = "qa"
    cases: list[RegressionCase] = Field(default_factory=list)
    quotas: dict[str, int] = Field(default_factory=dict)


class RegressionCandidate(BaseModel):
    case_id: str
    source_run_id: str
    eligible: bool
    primary_failure_type: FailureType | None = None
    failure_types: list[FailureType] = Field(default_factory=list)
    severity: SeverityLevel | None = None
    hard_fail: bool = False
    review_queue: ReviewQueue = ReviewQueue.NO_REVIEW
    promotion_reason: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReviewSamplingDecision(BaseModel):
    case_id: str
    selected: bool
    queue: ReviewQueue
    sampling_weight: float = Field(ge=0.0)
    rationale: str
    escalation_reasons: list[str] = Field(default_factory=list)


class ExpertReviewMetadata(BaseModel):
    queue: ReviewQueue
    requires_review: bool
    requires_clinical_reviewer: bool = False
    rationale: str
    rubric_version: str = "failure-taxonomy-v1"
    evidence_summary: list[str] = Field(default_factory=list)


class DriftMetric(BaseModel):
    metric_name: str
    baseline_value: float
    current_value: float
    delta: float
    threshold: float
    drifted: bool
    notes: str


class DriftSnapshot(BaseModel):
    window_label: str
    sample_size: int
    failure_rate_by_type: dict[str, float] = Field(default_factory=dict)
    rule_hit_rate: dict[str, float] = Field(default_factory=dict)
    judge_score_means: dict[str, float] = Field(default_factory=dict)
    metadata_distribution: dict[str, dict[str, float]] = Field(default_factory=dict)


class DriftDetectionReport(BaseModel):
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    baseline_window: str
    current_window: str
    metrics: list[DriftMetric] = Field(default_factory=list)
    drift_detected: bool = False
    recommended_actions: list[str] = Field(default_factory=list)
