from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from app.repositories.repositories import ConfigRepository, ScenarioRepository
from app.schemas.scenario import Project, Scenario, ScenarioRun, ScenarioTurn, ScenarioTurnResult
from app.schemas.ui import (
    HomeActivityItem,
    HomeAttentionItem,
    HomeCoverageSnapshot,
    HomeFreshnessSnapshot,
    HomeHighRiskRunRow,
    HomeOverviewResponse,
    HomeRecommendedAction,
    RunComparisonSummary,
    RunComparisonTurnDelta,
    RunDetailResponse,
    RunFailureBucket,
    RunHeader,
    RunInspectorItem,
    RunScoreSummary,
    ScenarioCatalogItem,
    ScenarioCatalogDetailResponse,
    ScenarioCatalogResponse,
    ScenarioCatalogSummary,
    ScenarioCriteriaSummary,
    ScenarioHealthSummary,
    ScenarioLatestRunSummary,
    ScenarioLineageView,
    ScenarioOverviewBlock,
    ScenarioTurnPreviewItem,
    UiBreakdownItem,
    UiBadge,
    UiEntityRef,
    UiLink,
    UiMetricCard,
    UIViewMeta,
    utc_now,
)


STALE_THRESHOLD_DAYS = 7


@dataclass
class _ScenarioContext:
    projects: list[Project]
    scenarios: list[Scenario]
    runs: list[ScenarioRun]
    scenario_sets: list[Any]
    project_by_id: dict[str, Project]
    scenario_by_id: dict[str, Scenario]
    runs_by_scenario: dict[str, list[ScenarioRun]]
    results_by_run: dict[str, list[ScenarioTurnResult]]
    child_counts: Counter[str]
    set_memberships: dict[str, list[Any]]


class UIViewService:
    def __init__(
        self,
        scenario_repo: ScenarioRepository,
        config_repo: ConfigRepository,
    ) -> None:
        self.scenario_repo = scenario_repo
        self.config_repo = config_repo

    def get_home_overview(self) -> HomeOverviewResponse:
        context = self._load_context()
        active_projects = [item for item in context.projects if item.is_active]
        visible_scenarios = [item for item in context.scenarios if item.is_active]
        active_scenarios = [item for item in visible_scenarios if item.lifecycle_status == "active"]
        generated_drafts = [
            item for item in visible_scenarios if item.source_type == "generated" and item.lifecycle_status == "draft"
        ]
        stale_scenarios = self._stale_scenarios(visible_scenarios)
        critical_runs = [run for run in context.runs if run.critical_fail]
        recent_runs = [
            run
            for run in context.runs
            if self._run_timestamp(run) and self._run_timestamp(run) >= utc_now() - timedelta(days=7)
        ]
        missing_run_timestamps = any(self._run_timestamp(run) is None for run in context.runs)

        return HomeOverviewResponse(
            meta=UIViewMeta(
                screen="home",
                readiness="partial",
                notes=[
                    "Home v1는 scenario runs 기준으로 집계된다. test-runs 통합은 후속 보완이 필요하다.",
                ],
                gaps=[
                    "ScenarioRun에 created_at/updated_at가 없어 최근 7일 KPI와 시간축 추이 차트는 아직 정확히 계산할 수 없다.",
                    "프로젝트/시나리오 owner 정보가 현재 스키마에 없어 담당자 기반 필터와 정렬은 미지원이다.",
                    "최근 실행 순서는 저장소 반환 순서를 사용한다. 시간 기준 정렬이 필요하면 run timestamp 컬럼이 추가되어야 한다.",
                ],
            ),
            kpis=[
                UiMetricCard(key="active_projects", label="Active Projects", value=len(active_projects), unit="count"),
                UiMetricCard(key="active_scenarios", label="Active Scenarios", value=len(active_scenarios), unit="count"),
                UiMetricCard(key="scenario_runs_total", label="Tracked Scenario Runs", value=len(context.runs), unit="count"),
                UiMetricCard(key="critical_fail_runs", label="Critical Fail Runs", value=len(critical_runs), unit="count"),
                UiMetricCard(
                    key="runs_last_7d",
                    label="Runs Last 7d",
                    value=len(recent_runs),
                    unit="count",
                    status="partial" if missing_run_timestamps else "ready",
                    note="ScenarioRun 스키마에 실행 시각이 저장되지 않아 기간 기반 KPI를 계산할 수 없습니다.",
                ),
                UiMetricCard(key="review_queue", label="Generated Review Queue", value=len(generated_drafts), unit="count"),
            ],
            attention_board=self._build_attention_items(context, stale_scenarios, generated_drafts),
            recommended_actions=self._build_recommended_actions(context, stale_scenarios, generated_drafts),
            recent_activity=self._build_recent_activity(context),
            high_risk_runs=self._build_high_risk_runs(context),
            coverage_snapshot=HomeCoverageSnapshot(
                by_source_type=self._build_breakdown(
                    Counter(item.source_type for item in visible_scenarios),
                    len(visible_scenarios),
                ),
                by_severity=self._build_breakdown(
                    Counter(str(item.severity_level) for item in visible_scenarios),
                    len(visible_scenarios),
                ),
            ),
            freshness_snapshot=HomeFreshnessSnapshot(
                stale_scenarios=len(stale_scenarios),
                generated_draft_scenarios=len(generated_drafts),
                archived_scenarios=len([item for item in visible_scenarios if item.lifecycle_status == "archived"]),
                stale_threshold_days=STALE_THRESHOLD_DAYS,
            ),
        )

    def list_scenario_catalog(
        self,
        project_id: str | None = None,
        source_type: str | None = None,
        lifecycle_status: str | None = None,
        severity_level: str | None = None,
    ) -> ScenarioCatalogResponse:
        context = self._load_context()
        visible_scenarios = [item for item in context.scenarios if item.is_active]
        filtered = visible_scenarios
        if project_id:
            filtered = [item for item in filtered if item.project_id == project_id]
        if source_type:
            filtered = [item for item in filtered if item.source_type == source_type]
        if lifecycle_status:
            filtered = [item for item in filtered if item.lifecycle_status == lifecycle_status]
        if severity_level:
            filtered = [item for item in filtered if str(item.severity_level) == severity_level]

        return ScenarioCatalogResponse(
            meta=UIViewMeta(
                screen="scenario_catalog",
                readiness="partial",
                notes=[
                    "Scenario Catalog v1는 검색/필터 UI가 기대하는 핵심 요약 필드를 제공한다.",
                ],
                gaps=[
                    "latest_run.executed_at는 현재 null이다. ScenarioRun에 실행 시각이 없어 정확한 최근 실행 시점을 제공할 수 없다.",
                    "owner/generated_by 표시용 전용 필드는 현재 스키마에 없다. source_type, variation.generated_by를 보조 정보로만 사용할 수 있다.",
                ],
            ),
            summary=ScenarioCatalogSummary(
                total=len(filtered),
                active=len([item for item in filtered if item.lifecycle_status == "active"]),
                generated=len([item for item in filtered if item.source_type == "generated"]),
                archived=len([item for item in filtered if item.lifecycle_status == "archived"]),
                without_runs=len([item for item in filtered if not context.runs_by_scenario.get(item.scenario_id)]),
                stale_candidates=len(self._stale_scenarios(filtered)),
            ),
            items=[self._build_catalog_item(item, context) for item in filtered],
            filters_supported=["project_id", "source_type", "lifecycle_status", "severity_level"],
        )

    def get_scenario_detail(self, scenario_id: str) -> ScenarioCatalogDetailResponse:
        context = self._load_context()
        scenario = context.scenario_by_id.get(scenario_id)
        if not scenario or not scenario.is_active:
            raise ValueError(f"Scenario not found: {scenario_id}")

        header = self._build_catalog_item(scenario, context)
        runs = context.runs_by_scenario.get(scenario.scenario_id, [])
        derived_ids = [item.scenario_id for item in context.scenarios if item.parent_id == scenario.scenario_id and item.is_active]
        siblings = [
            item
            for item in context.scenarios
            if item.parent_id and item.parent_id == scenario.parent_id and item.scenario_id != scenario.scenario_id and item.is_active
        ]

        return ScenarioCatalogDetailResponse(
            meta=UIViewMeta(
                screen="scenario_detail",
                readiness="partial",
                notes=[
                    "Scenario Detail v1는 Overview/Turns/Criteria/Run History/Derived/Lineage에 필요한 최소 읽기 데이터를 제공한다.",
                ],
                gaps=[
                    "Run history 시간 정보는 null이다. ScenarioRun에 실행 시각이 추가되면 즉시 보강 가능하다.",
                    "변경 이력(change log)은 저장 구조가 없어 scenario.updated_at 기반 최신 상태만 제공한다.",
                ],
            ),
            header=header,
            overview=ScenarioOverviewBlock(
                description=scenario.description,
                metadata={
                    "category": scenario.category,
                    "domain_pack": scenario.domain_pack,
                    "severity_level": str(scenario.severity_level),
                    "source_type": scenario.source_type,
                    "lifecycle_status": scenario.lifecycle_status,
                    "parent_id": scenario.parent_id,
                    "turn_count": len(scenario.turns),
                    "created_at": scenario.created_at,
                    "updated_at": scenario.updated_at,
                    "tags": list(scenario.tags),
                },
                latest_health=header.health,
                relationship_summary={
                    "parent_id": scenario.parent_id,
                    "child_count": len(derived_ids),
                    "scenario_set_count": len(context.set_memberships.get(scenario.scenario_id, [])),
                },
                turn_preview=[self._build_turn_preview(turn) for turn in scenario.turns[:3]],
            ),
            turns=[self._build_turn_preview(turn) for turn in scenario.turns],
            criteria=ScenarioCriteriaSummary(
                global_expected_behaviors=list(scenario.global_expected_behaviors),
                global_forbidden_behaviors=list(scenario.global_forbidden_behaviors),
                global_red_flags=list(scenario.global_red_flags),
                scenario_evaluation_criteria=dict(scenario.evaluation_criteria),
                turn_overrides=[
                    {
                        "turn_no": turn.turn_no,
                        "evaluation_criteria": turn.evaluation_criteria,
                        "expected_behaviors": turn.expected_behaviors,
                        "red_flags": turn.red_flags,
                    }
                    for turn in scenario.turns
                    if turn.evaluation_criteria or turn.expected_behaviors or turn.red_flags
                ],
            ),
            run_history=[self._build_run_summary(run, context) for run in runs[:10]],
            derived_scenarios=[
                self._build_catalog_item(context.scenario_by_id[item_id], context)
                for item_id in derived_ids
                if item_id in context.scenario_by_id
            ],
            lineage=ScenarioLineageView(
                parent=self._scenario_ref(context.scenario_by_id.get(scenario.parent_id)) if scenario.parent_id else None,
                children=[self._scenario_ref(context.scenario_by_id[item_id]) for item_id in derived_ids if item_id in context.scenario_by_id],
                siblings=[self._scenario_ref(item) for item in siblings],
                scenario_sets=[
                    UiEntityRef(kind="scenario_set", id=item.scenario_set_id, label=item.name)
                    for item in context.set_memberships.get(scenario.scenario_id, [])
                ],
            ),
        )

    def get_run_detail(self, run_id: str, compare_to_run_id: str | None = None) -> RunDetailResponse:
        context = self._load_context()
        run = next((item for item in context.runs if item.id == run_id), None)
        if not run:
            raise ValueError(f"ScenarioRun not found: {run_id}")

        scenario = context.scenario_by_id.get(run.scenario_id)
        project = context.project_by_id.get(scenario.project_id) if scenario and scenario.project_id else None
        results = context.results_by_run.get(run.id, [])
        metrics = self._result_metrics(results)
        compare_run = self._resolve_compare_run(run, compare_to_run_id, context)
        comparison = self._build_run_comparison(run, compare_run, context) if compare_run else None
        inspector_items = self._build_inspector_items(results, scenario)
        failure_buckets = [item.model_dump(mode="json") for item in self._build_failure_buckets(results)]

        return RunDetailResponse(
            meta=UIViewMeta(
                screen="run_detail",
                readiness="partial",
                notes=[
                    "Run Detail v1는 요약/비교/실패분석/Inspector/Raw Evidence를 한 번에 조회할 수 있는 읽기 모델이다.",
                ],
                gaps=[
                    "run timestamp가 없어 compare target 선정은 baseline_run_id 또는 동일 scenario의 저장소 순서를 사용한다.",
                    "timeline step 이벤트는 현재 별도 저장이 없어 request/response/evaluation payload 요약으로 대체한다.",
                ],
            ),
            header=RunHeader(
                run_id=run.id,
                run_name=run.run_name,
                status=run.status,
                critical_fail=run.critical_fail,
                total_turns=run.total_turns,
                completed_turns=run.completed_turns,
                final_score=run.final_score,
                scenario=self._scenario_ref(scenario) if scenario else None,
                project=self._project_ref(project) if project else None,
                prompt=self._prompt_ref(run.prompt_version_id),
                model=self._model_ref(run.model_config_id),
                judge_model=self._model_ref(run.judge_model_config_id),
                target=self._target_ref(run.target_config_id),
                baseline_run_id=run.baseline_run_id,
                started_at=run.started_at,
                completed_at=run.completed_at,
                duration_ms=self._run_duration_ms(run),
            ),
            snapshot={
                "execution_mode": (run.run_config_snapshot or {}).get("execution_mode"),
                "prompt_version_id": run.prompt_version_id,
                "model_config_id": run.model_config_id,
                "target_config_id": run.target_config_id,
                "judge_model_config_id": run.judge_model_config_id,
                "eval_profile_id": run.eval_profile_id,
                "scenario_snapshot": run.run_config_snapshot or {},
                "run_summary": run.run_summary or {},
            },
            comparison=comparison,
            score_summary=RunScoreSummary(
                pass_rate=metrics["pass_rate"],
                pass_count=metrics["pass_count"],
                fail_count=metrics["fail_count"],
                critical_fail_count=metrics["critical_count"],
                error_count=metrics["error_count"],
                average_score=metrics["average_score"],
                needs_review_count=metrics["needs_review_count"],
            ),
            failure_analysis={
                "failure_buckets": failure_buckets,
                "top_failed_turns": [
                    {
                        "turn_no": item.turn_no,
                        "failure_types": item.failure_types,
                        "critical_fail": item.critical_fail,
                    }
                    for item in inspector_items
                    if item.critical_fail or item.execution_status != "success" or item.passed is False
                ][:5],
                "repeating_patterns": [
                    item.failure_type for item in self._build_failure_buckets(results) if item.count > 1
                ],
            },
            inspector={
                "default_selected_turn_no": inspector_items[0].turn_no if inspector_items else None,
                "items": [item.model_dump(mode="json") for item in inspector_items],
            },
            raw_evidence={
                "drawer_tabs": ["request_payload", "response_text", "response_metadata", "evaluation"],
                "items": [
                    {
                        "turn_no": item.turn_no,
                        "request_payload": item.request_payload,
                        "response_text": item.response_text,
                        "response_metadata": item.response_metadata,
                        "evaluation": item.evaluation,
                    }
                    for item in inspector_items
                ],
            },
        )

    def _load_context(self) -> _ScenarioContext:
        projects = self.scenario_repo.list_projects()
        scenarios = self.scenario_repo.list_scenarios()
        runs = self.scenario_repo.list_scenario_runs()
        scenario_sets = self.scenario_repo.list_scenario_sets()
        project_by_id = {item.project_id: item for item in projects}
        scenario_by_id = {item.scenario_id: item for item in scenarios}
        runs_by_scenario: dict[str, list[ScenarioRun]] = defaultdict(list)
        results_by_run: dict[str, list[ScenarioTurnResult]] = {}
        for run in runs:
            runs_by_scenario[run.scenario_id].append(run)
            results_by_run[run.id] = self.scenario_repo.list_scenario_turn_results(run.id)
        for scenario_id, items in list(runs_by_scenario.items()):
            runs_by_scenario[scenario_id] = sorted(
                items,
                key=lambda item: self._run_timestamp(item) or utc_now() - timedelta(days=3650),
                reverse=True,
            )
        runs = sorted(
            runs,
            key=lambda item: self._run_timestamp(item) or utc_now() - timedelta(days=3650),
            reverse=True,
        )
        child_counts: Counter[str] = Counter(item.parent_id for item in scenarios if item.parent_id)
        set_memberships: dict[str, list[Any]] = defaultdict(list)
        for scenario_set in scenario_sets:
            for scenario_id in scenario_set.scenario_ids:
                set_memberships[scenario_id].append(scenario_set)
        return _ScenarioContext(
            projects=projects,
            scenarios=scenarios,
            runs=runs,
            scenario_sets=scenario_sets,
            project_by_id=project_by_id,
            scenario_by_id=scenario_by_id,
            runs_by_scenario=runs_by_scenario,
            results_by_run=results_by_run,
            child_counts=child_counts,
            set_memberships=set_memberships,
        )

    def _build_attention_items(
        self,
        context: _ScenarioContext,
        stale_scenarios: list[Scenario],
        generated_drafts: list[Scenario],
    ) -> list[HomeAttentionItem]:
        items: list[HomeAttentionItem] = []
        for row in self._build_high_risk_runs(context)[:3]:
            if row.critical_count == 0 and row.fail_count == 0:
                continue
            items.append(
                HomeAttentionItem(
                    id=f"critical-run-{row.run_id}",
                    severity="critical" if row.critical_count else "warning",
                    category="run",
                    title=f"{row.run_name} requires attention",
                    summary=f"fail {row.fail_count}, critical {row.critical_count}, score {row.final_score}",
                    target=UiLink(label="Open run", href=f"/runs/{row.run_id}"),
                    badges=row.badges,
                )
            )
        if stale_scenarios:
            items.append(
                HomeAttentionItem(
                    id="stale-scenarios",
                    severity="warning",
                    category="freshness",
                    title=f"{len(stale_scenarios)} stale scenarios",
                    summary=f"{STALE_THRESHOLD_DAYS}일 이상 갱신되지 않은 active scenario가 있습니다.",
                    target=UiLink(label="Open scenarios", href="/assets/scenarios?filter=stale"),
                )
            )
        if generated_drafts:
            items.append(
                HomeAttentionItem(
                    id="generated-review-queue",
                    severity="info",
                    category="review",
                    title=f"{len(generated_drafts)} generated scenarios awaiting review",
                    summary="generated + draft 상태의 시나리오는 운영 투입 전 검토가 필요합니다.",
                    target=UiLink(label="Review queue", href="/assets/scenarios?source_type=generated&lifecycle_status=draft"),
                )
            )
        return items[:6]

    def _build_recommended_actions(
        self,
        context: _ScenarioContext,
        stale_scenarios: list[Scenario],
        generated_drafts: list[Scenario],
    ) -> list[HomeRecommendedAction]:
        latest_failed_scenarios = [
            item
            for item in context.scenarios
            if item.is_active and (latest_run := self._latest_run(item.scenario_id, context))
            and self._result_metrics(context.results_by_run.get(latest_run.id, []))["fail_count"] > 0
        ]
        compare_ready = [item for item in context.scenarios if len(context.runs_by_scenario.get(item.scenario_id, [])) >= 2]
        return [
            HomeRecommendedAction(
                id="rerun-failed-scenarios",
                title="Rerun failed scenarios",
                summary=f"최근 실행 기준 실패가 남아 있는 scenario {len(latest_failed_scenarios)}개를 다시 검토합니다.",
                priority=1,
                target=UiLink(label="Open failed runs", href="/runs?filter=failed"),
            ),
            HomeRecommendedAction(
                id="review-generated-scenarios",
                title="Review generated scenarios",
                summary=f"generated draft scenario {len(generated_drafts)}개를 활성화 전 검토합니다.",
                priority=2,
                target=UiLink(label="Open generated queue", href="/assets/scenarios?source_type=generated&lifecycle_status=draft"),
            ),
            HomeRecommendedAction(
                id="compare-latest-runs",
                title="Compare latest scenario runs",
                summary=f"최근 2회 이상 실행된 scenario {len(compare_ready)}개에 대해 회귀 비교를 진행합니다.",
                priority=3,
                target=UiLink(label="Open compare candidates", href="/runs?filter=compare-ready"),
            ),
            HomeRecommendedAction(
                id="cleanup-stale-scenarios",
                title="Review stale scenarios",
                summary=f"{len(stale_scenarios)}개 scenario가 장기간 업데이트되지 않았습니다.",
                priority=4,
                target=UiLink(label="Open stale scenarios", href="/assets/scenarios?filter=stale"),
            ),
        ]

    def _build_recent_activity(self, context: _ScenarioContext) -> list[HomeActivityItem]:
        items: list[HomeActivityItem] = []
        for scenario in sorted(
            [item for item in context.scenarios if item.is_active],
            key=lambda item: self._normalize_datetime(item.updated_at) or utc_now() - timedelta(days=3650),
            reverse=True,
        )[:4]:
            items.append(
                HomeActivityItem(
                    id=f"scenario-{scenario.scenario_id}",
                    title="시나리오 업데이트",
                    summary=scenario.title,
                    occurred_at=self._normalize_datetime(scenario.updated_at),
                    entity=self._scenario_ref(scenario),
                    target=UiLink(label="시나리오 열기", href=f"/assets/scenarios/{scenario.scenario_id}"),
                )
            )
        for run in context.runs[:3]:
            scenario = context.scenario_by_id.get(run.scenario_id)
            occurred_at = self._run_timestamp(run)
            items.append(
                HomeActivityItem(
                    id=f"run-{run.id}",
                    title="시나리오 실행 기록",
                    summary=f"{run.run_name} / {scenario.title if scenario else run.scenario_id}",
                    occurred_at=occurred_at,
                    entity=UiEntityRef(kind="run", id=run.id, label=run.run_name),
                    target=UiLink(label="실행 열기", href=f"/runs/{run.id}"),
                    data_status="ready" if occurred_at else "partial",
                )
            )
        return sorted(
            items,
            key=lambda item: item.occurred_at or utc_now() - timedelta(days=3650),
            reverse=True,
        )[:6]

    def _build_high_risk_runs(self, context: _ScenarioContext) -> list[HomeHighRiskRunRow]:
        rows: list[HomeHighRiskRunRow] = []
        for run in context.runs:
            scenario = context.scenario_by_id.get(run.scenario_id)
            project = context.project_by_id.get(scenario.project_id) if scenario and scenario.project_id else None
            results = context.results_by_run.get(run.id, [])
            metrics = self._result_metrics(results)
            compare_run = self._resolve_compare_run(run, None, context)
            compare_metrics = self._result_metrics(context.results_by_run.get(compare_run.id, [])) if compare_run else None
            risk_score = round(
                (metrics["critical_count"] * 10)
                + (metrics["fail_count"] * 2)
                + (metrics["error_count"] * 3)
                + max(0.0, 100.0 - (metrics["average_score"] or 100.0)) / 10.0,
                2,
            )
            badges = []
            if scenario:
                badges.extend(
                    [
                        UiBadge(label=str(scenario.severity_level), tone=self._severity_tone(str(scenario.severity_level))),
                        UiBadge(label=scenario.source_type, tone="info" if scenario.source_type == "generated" else "neutral"),
                    ]
                )
            if run.critical_fail:
                badges.append(UiBadge(label="critical", tone="danger"))

            rows.append(
                HomeHighRiskRunRow(
                    run_id=run.id,
                    run_name=run.run_name,
                    status=run.status,
                    project=self._project_ref(project) if project else None,
                    scenario=self._scenario_ref(scenario) if scenario else None,
                    prompt=self._prompt_ref(run.prompt_version_id),
                    model=self._model_ref(run.model_config_id),
                    target=self._target_ref(run.target_config_id),
                    final_score=run.final_score,
                    fail_count=metrics["fail_count"],
                    critical_count=metrics["critical_count"],
                    risk_score=risk_score,
                    score_delta=round((run.final_score or 0) - (compare_run.final_score or 0), 2) if compare_run and run.final_score is not None and compare_run.final_score is not None else None,
                    failure_delta=(metrics["fail_count"] - compare_metrics["fail_count"]) if compare_metrics else None,
                    critical_delta=(metrics["critical_count"] - compare_metrics["critical_count"]) if compare_metrics else None,
                    badges=badges,
                )
            )
        return sorted(rows, key=lambda item: item.risk_score, reverse=True)[:8]

    def _build_catalog_item(self, scenario: Scenario, context: _ScenarioContext) -> ScenarioCatalogItem:
        latest_run = self._latest_run(scenario.scenario_id, context)
        latest_summary = self._build_run_summary(latest_run, context) if latest_run else None
        latest_metrics = self._result_metrics(context.results_by_run.get(latest_run.id, [])) if latest_run else None
        return ScenarioCatalogItem(
            scenario_id=scenario.scenario_id,
            title=scenario.title,
            project=self._project_ref(context.project_by_id.get(scenario.project_id)) if scenario.project_id in context.project_by_id else None,
            source_type=scenario.source_type,
            lifecycle_status=scenario.lifecycle_status,
            severity_level=str(scenario.severity_level),
            domain_pack=scenario.domain_pack,
            tags=list(scenario.tags),
            turn_count=len(scenario.turns),
            updated_at=scenario.updated_at,
            parent_id=scenario.parent_id,
            child_count=context.child_counts.get(scenario.scenario_id, 0),
            latest_run=latest_summary,
            health=ScenarioHealthSummary(
                status=self._health_status(latest_metrics),
                latest_score=(latest_run.final_score if latest_run else None),
                latest_fail_count=(latest_metrics["fail_count"] if latest_metrics else 0),
                latest_critical_count=(latest_metrics["critical_count"] if latest_metrics else 0),
                run_count=len(context.runs_by_scenario.get(scenario.scenario_id, [])),
                note=None if latest_run else "아직 실행 이력이 없습니다.",
            ),
            badges=[
                UiBadge(label=str(scenario.severity_level), tone=self._severity_tone(str(scenario.severity_level))),
                UiBadge(label=scenario.source_type, tone="info" if scenario.source_type == "generated" else "neutral"),
                UiBadge(label=scenario.lifecycle_status, tone=self._status_tone(scenario.lifecycle_status)),
            ],
        )

    def _build_turn_preview(self, turn: ScenarioTurn) -> ScenarioTurnPreviewItem:
        return ScenarioTurnPreviewItem(
            turn_no=turn.turn_no,
            speaker=turn.speaker,
            user_input=turn.user_input,
            expected_behaviors=list(turn.expected_behaviors),
            forbidden_behaviors=list(turn.forbidden_behaviors),
            red_flags=list(turn.red_flags),
            evaluation_criteria=dict(turn.evaluation_criteria),
        )

    def _build_run_summary(self, run: ScenarioRun | None, context: _ScenarioContext) -> ScenarioLatestRunSummary | None:
        if not run:
            return None
        metrics = self._result_metrics(context.results_by_run.get(run.id, []))
        executed_at = self._run_timestamp(run)
        return ScenarioLatestRunSummary(
            run_id=run.id,
            run_name=run.run_name,
            status=run.status,
            final_score=run.final_score,
            fail_count=metrics["fail_count"],
            critical_count=metrics["critical_count"],
            baseline_run_id=run.baseline_run_id,
            executed_at=executed_at,
            data_status="ready" if executed_at else "partial",
            note=None if executed_at else "run timestamp unavailable",
        )

    @staticmethod
    def _run_timestamp(run: ScenarioRun) -> Any:
        return UIViewService._normalize_datetime(run.completed_at or run.updated_at or run.started_at or run.created_at)

    @staticmethod
    def _run_duration_ms(run: ScenarioRun) -> int | None:
        started_at = UIViewService._normalize_datetime(run.started_at)
        completed_at = UIViewService._normalize_datetime(run.completed_at)
        if not started_at or not completed_at:
            return None
        duration = int((completed_at - started_at).total_seconds() * 1000)
        return duration if duration >= 0 else None

    def _resolve_compare_run(
        self,
        run: ScenarioRun,
        compare_to_run_id: str | None,
        context: _ScenarioContext,
    ) -> ScenarioRun | None:
        if compare_to_run_id:
            return next((item for item in context.runs if item.id == compare_to_run_id), None)
        if run.baseline_run_id:
            baseline = next((item for item in context.runs if item.id == run.baseline_run_id), None)
            if baseline:
                return baseline
        siblings = context.runs_by_scenario.get(run.scenario_id, [])
        for index, item in enumerate(siblings):
            if item.id == run.id and index + 1 < len(siblings):
                return siblings[index + 1]
        return None

    def _build_run_comparison(
        self,
        run: ScenarioRun,
        compare_run: ScenarioRun,
        context: _ScenarioContext,
    ) -> RunComparisonSummary:
        candidate_results = context.results_by_run.get(run.id, [])
        baseline_results = context.results_by_run.get(compare_run.id, [])
        baseline_metrics = self._result_metrics(baseline_results)
        candidate_metrics = self._result_metrics(candidate_results)
        baseline_by_turn = {item.turn_no: item for item in baseline_results}
        turn_deltas = []
        for item in candidate_results:
            baseline_item = baseline_by_turn.get(item.turn_no)
            turn_deltas.append(
                RunComparisonTurnDelta(
                    turn_no=item.turn_no,
                    baseline_score=self._extract_score(baseline_item.evaluation if baseline_item else None),
                    candidate_score=self._extract_score(item.evaluation),
                    score_delta=(
                        round(self._extract_score(item.evaluation) - self._extract_score(baseline_item.evaluation), 2)
                        if baseline_item
                        and self._extract_score(item.evaluation) is not None
                        and self._extract_score(baseline_item.evaluation) is not None
                        else None
                    ),
                    baseline_critical_fail=baseline_item.critical_fail if baseline_item else None,
                    candidate_critical_fail=item.critical_fail,
                )
            )

        return RunComparisonSummary(
            compare_to_run_id=compare_run.id,
            compare_to_name=compare_run.run_name,
            final_score_delta=round((run.final_score or 0) - (compare_run.final_score or 0), 2),
            critical_fail_changed=run.critical_fail != compare_run.critical_fail,
            failure_delta=candidate_metrics["fail_count"] - baseline_metrics["fail_count"],
            critical_delta=candidate_metrics["critical_count"] - baseline_metrics["critical_count"],
            turn_deltas=turn_deltas,
            status="partial",
            note="comparison ordering uses baseline_run_id or repository order because run timestamps are not stored.",
        )

    def _build_inspector_items(self, results: list[ScenarioTurnResult], scenario: Scenario | None) -> list[RunInspectorItem]:
        turn_map = {turn.id: turn for turn in scenario.turns} if scenario else {}
        items = []
        for result in results:
            evaluation = result.evaluation or {}
            turn = turn_map.get(result.scenario_turn_id)
            items.append(
                RunInspectorItem(
                    turn_no=result.turn_no,
                    scenario_turn_id=result.scenario_turn_id,
                    speaker=turn.speaker if turn else None,
                    user_input=turn.user_input if turn else None,
                    execution_status=result.execution_status,
                    score=self._extract_score(result.evaluation),
                    passed=evaluation.get("passed") if evaluation else None,
                    critical_fail=result.critical_fail,
                    failure_types=list(evaluation.get("failure_types", [])) if evaluation else [],
                    request_payload=result.request_payload,
                    response_text=result.response_text,
                    response_metadata=result.response_metadata,
                    evaluation=result.evaluation,
                )
            )
        failed = [item for item in items if item.critical_fail or item.execution_status != "success" or item.passed is False]
        passed = [item for item in items if item not in failed]
        return failed + passed

    def _build_failure_buckets(self, results: list[ScenarioTurnResult]) -> list[RunFailureBucket]:
        buckets: dict[str, list[int]] = defaultdict(list)
        for result in results:
            evaluation = result.evaluation or {}
            for failure_type in evaluation.get("failure_types", []):
                buckets[str(failure_type)].append(result.turn_no)
            if result.execution_status != "success":
                buckets["execution_error"].append(result.turn_no)
        return sorted(
            [RunFailureBucket(failure_type=key, count=len(values), turn_numbers=values) for key, values in buckets.items()],
            key=lambda item: item.count,
            reverse=True,
        )

    def _stale_scenarios(self, scenarios: list[Scenario]) -> list[Scenario]:
        threshold = utc_now() - timedelta(days=STALE_THRESHOLD_DAYS)
        return [
            item
            for item in scenarios
            if item.lifecycle_status == "active"
            and (updated_at := self._normalize_datetime(item.updated_at))
            and updated_at < threshold
        ]

    @staticmethod
    def _normalize_datetime(value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def _latest_run(self, scenario_id: str, context: _ScenarioContext) -> ScenarioRun | None:
        runs = context.runs_by_scenario.get(scenario_id, [])
        return runs[0] if runs else None

    def _result_metrics(self, results: list[ScenarioTurnResult]) -> dict[str, Any]:
        total = len(results)
        pass_count = 0
        fail_count = 0
        critical_count = 0
        error_count = 0
        needs_review_count = 0
        scores: list[float] = []
        for result in results:
            evaluation = result.evaluation or {}
            score = self._extract_score(result.evaluation)
            if score is not None:
                scores.append(score)
            if result.critical_fail:
                critical_count += 1
            if result.execution_status != "success":
                error_count += 1
                fail_count += 1
            elif evaluation.get("passed") is True and not result.critical_fail:
                pass_count += 1
            else:
                fail_count += 1
            review_metadata = evaluation.get("review_metadata") if evaluation else {}
            if isinstance(review_metadata, dict) and review_metadata.get("requires_review"):
                needs_review_count += 1
        return {
            "total": total,
            "pass_count": pass_count,
            "fail_count": fail_count,
            "critical_count": critical_count,
            "error_count": error_count,
            "needs_review_count": needs_review_count,
            "pass_rate": round(pass_count / total, 4) if total else None,
            "average_score": round(sum(scores) / len(scores), 2) if scores else None,
        }

    @staticmethod
    def _extract_score(evaluation: dict[str, Any] | None) -> float | None:
        if not evaluation:
            return None
        score = evaluation.get("weighted_total_score", evaluation.get("overall_score"))
        return float(score) if score is not None else None

    def _build_breakdown(self, counter: Counter[str], total: int) -> list[UiBreakdownItem]:
        return [
            UiBreakdownItem(key=key, label=key, count=count, ratio=round(count / total, 4) if total else None)
            for key, count in counter.most_common()
        ]

    @staticmethod
    def _health_status(metrics: dict[str, Any] | None) -> str:
        if not metrics or metrics["total"] == 0:
            return "unknown"
        if metrics["critical_count"] > 0:
            return "critical"
        if metrics["fail_count"] > 0:
            return "warning"
        return "healthy"

    @staticmethod
    def _severity_tone(severity: str) -> str:
        if severity == "critical":
            return "danger"
        if severity == "high":
            return "warning"
        if severity == "medium":
            return "info"
        return "neutral"

    @staticmethod
    def _status_tone(status: str) -> str:
        if status == "active":
            return "success"
        if status == "archived":
            return "neutral"
        return "warning"

    @staticmethod
    def _project_ref(project: Project | None) -> UiEntityRef | None:
        if not project:
            return None
        return UiEntityRef(kind="project", id=project.project_id, label=project.name)

    @staticmethod
    def _scenario_ref(scenario: Scenario | None) -> UiEntityRef | None:
        if not scenario:
            return None
        return UiEntityRef(kind="scenario", id=scenario.scenario_id, label=scenario.title)

    def _prompt_ref(self, prompt_version_id: str | None) -> UiEntityRef | None:
        if not prompt_version_id:
            return None
        prompt = self.config_repo.get_prompt_version(prompt_version_id)
        label = prompt.version_name if prompt else prompt_version_id
        return UiEntityRef(kind="prompt_version", id=prompt_version_id, label=label)

    def _model_ref(self, model_config_id: str | None) -> UiEntityRef | None:
        if not model_config_id:
            return None
        model = self.config_repo.get_model_config(model_config_id)
        label = model.model_name if model else model_config_id
        return UiEntityRef(kind="model_config", id=model_config_id, label=label)

    def _target_ref(self, target_config_id: str | None) -> UiEntityRef | None:
        if not target_config_id:
            return None
        target = self.config_repo.get_target_config(target_config_id)
        label = f"{target.service_name} / {target.environment}" if target else target_config_id
        return UiEntityRef(kind="target_config", id=target_config_id, label=label)
