from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


DataStatus = Literal["ready", "partial", "blocked"]
BadgeTone = Literal["neutral", "info", "success", "warning", "danger"]
ScreenName = Literal["home", "scenario_catalog", "scenario_detail", "run_detail"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UIViewMeta(BaseModel):
    generated_at: datetime = Field(default_factory=utc_now)
    screen: ScreenName
    readiness: DataStatus = "ready"
    notes: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


class UiLink(BaseModel):
    label: str
    href: str


class UiBadge(BaseModel):
    label: str
    tone: BadgeTone = "neutral"


class UiEntityRef(BaseModel):
    kind: str
    id: str | None = None
    label: str


class UiMetricCard(BaseModel):
    key: str
    label: str
    value: int | float | str | None = None
    unit: str | None = None
    status: DataStatus = "ready"
    note: str | None = None
    delta: float | None = None
    direction: Literal["up", "down", "flat"] | None = None


class UiBreakdownItem(BaseModel):
    key: str
    label: str
    count: int
    ratio: float | None = None


class HomeAttentionItem(BaseModel):
    id: str
    severity: Literal["info", "warning", "critical"]
    category: str
    title: str
    summary: str
    target: UiLink | None = None
    badges: list[UiBadge] = Field(default_factory=list)


class HomeRecommendedAction(BaseModel):
    id: str
    title: str
    summary: str
    priority: int = 3
    target: UiLink | None = None
    blocking_reason: str | None = None


class HomeActivityItem(BaseModel):
    id: str
    title: str
    summary: str
    occurred_at: datetime | None = None
    entity: UiEntityRef | None = None
    target: UiLink | None = None
    data_status: DataStatus = "ready"


class HomeHighRiskRunRow(BaseModel):
    run_id: str
    run_name: str
    run_type: Literal["scenario"] = "scenario"
    status: str
    project: UiEntityRef | None = None
    scenario: UiEntityRef | None = None
    prompt: UiEntityRef | None = None
    model: UiEntityRef | None = None
    target: UiEntityRef | None = None
    final_score: float | None = None
    fail_count: int = 0
    critical_count: int = 0
    risk_score: float = 0.0
    score_delta: float | None = None
    failure_delta: int | None = None
    critical_delta: int | None = None
    badges: list[UiBadge] = Field(default_factory=list)


class HomeCoverageSnapshot(BaseModel):
    by_source_type: list[UiBreakdownItem] = Field(default_factory=list)
    by_severity: list[UiBreakdownItem] = Field(default_factory=list)


class HomeFreshnessSnapshot(BaseModel):
    stale_scenarios: int = 0
    generated_draft_scenarios: int = 0
    archived_scenarios: int = 0
    stale_threshold_days: int = 7


class HomeOverviewResponse(BaseModel):
    meta: UIViewMeta
    kpis: list[UiMetricCard] = Field(default_factory=list)
    attention_board: list[HomeAttentionItem] = Field(default_factory=list)
    recommended_actions: list[HomeRecommendedAction] = Field(default_factory=list)
    recent_activity: list[HomeActivityItem] = Field(default_factory=list)
    high_risk_runs: list[HomeHighRiskRunRow] = Field(default_factory=list)
    coverage_snapshot: HomeCoverageSnapshot = Field(default_factory=HomeCoverageSnapshot)
    freshness_snapshot: HomeFreshnessSnapshot = Field(default_factory=HomeFreshnessSnapshot)


class ScenarioLatestRunSummary(BaseModel):
    run_id: str
    run_name: str
    status: str
    final_score: float | None = None
    fail_count: int = 0
    critical_count: int = 0
    baseline_run_id: str | None = None
    executed_at: datetime | None = None
    data_status: DataStatus = "ready"
    note: str | None = None


class ScenarioHealthSummary(BaseModel):
    status: Literal["healthy", "warning", "critical", "unknown"] = "unknown"
    latest_score: float | None = None
    latest_fail_count: int = 0
    latest_critical_count: int = 0
    run_count: int = 0
    note: str | None = None


class ScenarioCatalogItem(BaseModel):
    scenario_id: str
    title: str
    project: UiEntityRef | None = None
    source_type: str
    lifecycle_status: str
    severity_level: str
    domain_pack: str
    tags: list[str] = Field(default_factory=list)
    turn_count: int = 0
    updated_at: datetime | None = None
    parent_id: str | None = None
    child_count: int = 0
    latest_run: ScenarioLatestRunSummary | None = None
    health: ScenarioHealthSummary = Field(default_factory=ScenarioHealthSummary)
    badges: list[UiBadge] = Field(default_factory=list)


class ScenarioCatalogSummary(BaseModel):
    total: int = 0
    active: int = 0
    generated: int = 0
    archived: int = 0
    without_runs: int = 0
    stale_candidates: int = 0


class ScenarioCatalogResponse(BaseModel):
    meta: UIViewMeta
    summary: ScenarioCatalogSummary = Field(default_factory=ScenarioCatalogSummary)
    items: list[ScenarioCatalogItem] = Field(default_factory=list)
    filters_supported: list[str] = Field(default_factory=list)


class ScenarioTurnPreviewItem(BaseModel):
    turn_no: int
    speaker: str
    user_input: str
    expected_behaviors: list[Any] = Field(default_factory=list)
    forbidden_behaviors: list[Any] = Field(default_factory=list)
    red_flags: list[Any] = Field(default_factory=list)
    evaluation_criteria: dict[str, Any] = Field(default_factory=dict)


class ScenarioCriteriaSummary(BaseModel):
    global_expected_behaviors: list[Any] = Field(default_factory=list)
    global_forbidden_behaviors: list[Any] = Field(default_factory=list)
    global_red_flags: list[Any] = Field(default_factory=list)
    scenario_evaluation_criteria: dict[str, Any] = Field(default_factory=dict)
    turn_overrides: list[dict[str, Any]] = Field(default_factory=list)


class ScenarioLineageView(BaseModel):
    parent: UiEntityRef | None = None
    children: list[UiEntityRef] = Field(default_factory=list)
    siblings: list[UiEntityRef] = Field(default_factory=list)
    scenario_sets: list[UiEntityRef] = Field(default_factory=list)


class ScenarioOverviewBlock(BaseModel):
    description: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    latest_health: ScenarioHealthSummary = Field(default_factory=ScenarioHealthSummary)
    relationship_summary: dict[str, Any] = Field(default_factory=dict)
    turn_preview: list[ScenarioTurnPreviewItem] = Field(default_factory=list)


class ScenarioCatalogDetailResponse(BaseModel):
    meta: UIViewMeta
    header: ScenarioCatalogItem
    overview: ScenarioOverviewBlock = Field(default_factory=ScenarioOverviewBlock)
    turns: list[ScenarioTurnPreviewItem] = Field(default_factory=list)
    criteria: ScenarioCriteriaSummary = Field(default_factory=ScenarioCriteriaSummary)
    run_history: list[ScenarioLatestRunSummary] = Field(default_factory=list)
    derived_scenarios: list[ScenarioCatalogItem] = Field(default_factory=list)
    lineage: ScenarioLineageView = Field(default_factory=ScenarioLineageView)


class RunComparisonTurnDelta(BaseModel):
    turn_no: int
    baseline_score: float | None = None
    candidate_score: float | None = None
    score_delta: float | None = None
    baseline_critical_fail: bool | None = None
    candidate_critical_fail: bool | None = None


class RunComparisonSummary(BaseModel):
    compare_to_run_id: str
    compare_to_name: str
    final_score_delta: float | None = None
    critical_fail_changed: bool = False
    failure_delta: int | None = None
    critical_delta: int | None = None
    turn_deltas: list[RunComparisonTurnDelta] = Field(default_factory=list)
    status: DataStatus = "ready"
    note: str | None = None


class RunInspectorItem(BaseModel):
    turn_no: int
    scenario_turn_id: str
    speaker: str | None = None
    user_input: str | None = None
    execution_status: str
    score: float | None = None
    passed: bool | None = None
    critical_fail: bool = False
    failure_types: list[str] = Field(default_factory=list)
    request_payload: dict[str, Any] = Field(default_factory=dict)
    response_text: str = ""
    response_metadata: dict[str, Any] = Field(default_factory=dict)
    evaluation: dict[str, Any] | None = None


class RunFailureBucket(BaseModel):
    failure_type: str
    count: int
    turn_numbers: list[int] = Field(default_factory=list)


class RunHeader(BaseModel):
    run_id: str
    run_name: str
    status: str
    critical_fail: bool = False
    total_turns: int = 0
    completed_turns: int = 0
    final_score: float | None = None
    scenario: UiEntityRef | None = None
    project: UiEntityRef | None = None
    prompt: UiEntityRef | None = None
    model: UiEntityRef | None = None
    judge_model: UiEntityRef | None = None
    target: UiEntityRef | None = None
    baseline_run_id: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int | None = None


class RunScoreSummary(BaseModel):
    pass_rate: float | None = None
    pass_count: int = 0
    fail_count: int = 0
    critical_fail_count: int = 0
    error_count: int = 0
    average_score: float | None = None
    needs_review_count: int = 0


class RunDetailResponse(BaseModel):
    meta: UIViewMeta
    header: RunHeader
    snapshot: dict[str, Any] = Field(default_factory=dict)
    comparison: RunComparisonSummary | None = None
    score_summary: RunScoreSummary = Field(default_factory=RunScoreSummary)
    failure_analysis: dict[str, Any] = Field(default_factory=dict)
    inspector: dict[str, Any] = Field(default_factory=dict)
    raw_evidence: dict[str, Any] = Field(default_factory=dict)
