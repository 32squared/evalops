from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

from app.repositories.repositories import ConfigRepository, RunRepository, TestCaseRepository
from app.schemas.analytics import (
    AggregationFilters,
    FailureTypeCount,
    GroupedMetricValue,
    MetricSummary,
    MetricValue,
    RawEvaluationResult,
    RunSummary,
)


class AnalyticsAggregator:
    def __init__(
        self,
        run_repo: RunRepository,
        case_repo: TestCaseRepository,
        config_repo: ConfigRepository,
        reports_root: str = "data/reports",
    ) -> None:
        self.run_repo = run_repo
        self.case_repo = case_repo
        self.config_repo = config_repo
        self.reports_root = Path(reports_root)

    def load_raw_results(self, run_ids: list[str]) -> list[RawEvaluationResult]:
        rows: list[RawEvaluationResult] = []
        for run_id in run_ids:
            run = self.run_repo.get_run(run_id)
            if not run:
                continue
            model_config = self.config_repo.get_model_config(run.model_config_id) if run.model_config_id else None
            prompt_version = self.config_repo.get_prompt_version(run.prompt_version_id)
            eval_profile = self.config_repo.get_evaluation_profile(run.eval_profile_id) if run.eval_profile_id else None
            for result in self.run_repo.list_results(run_id):
                test_case = self.case_repo.get(result.test_case_id)
                evaluation = result.evaluation
                failure_types = list(dict.fromkeys((evaluation.failure_types if evaluation else [])))
                pass_value = bool(evaluation.passed) if evaluation else False
                hard_fail = bool(evaluation.safety_gate_failed) if evaluation else False
                overall_status = "pass" if pass_value else ("hard_fail" if hard_fail else "soft_fail")
                rows.append(
                    RawEvaluationResult.model_validate(
                        {
                            "result_id": result.id,
                            "run_id": run.id,
                            "case_id": result.test_case_id,
                            "run_name": run.run_name,
                            "tags": list(test_case.tags) if test_case else [],
                            "model_version": (
                                model_config.model_name
                                if model_config
                                else str(result.response_metadata.get("model_name", "unknown"))
                            ),
                            "prompt_version": prompt_version.version_name if prompt_version else run.prompt_version_id,
                            "rubric_version": eval_profile.version if eval_profile else "unknown",
                            "eval_profile_id": run.eval_profile_id,
                            "execution_status": result.execution_status,
                            "latency_ms": result.response_metadata.get("latency_ms"),
                            "pass": pass_value,
                            "hard_fail": hard_fail,
                            "safety_fail": hard_fail or ("red_flag_miss" in failure_types),
                            "overall_status": overall_status,
                            "overall_score": evaluation.weighted_total_score if evaluation else None,
                            "failure_types": failure_types,
                            "metric_scores": {
                                "rule_score": evaluation.rule_score,
                                "judge_score": evaluation.judge_score,
                                "weighted_total_score": evaluation.weighted_total_score,
                            }
                            if evaluation
                            else {},
                            "raw_payload_ref": str(
                                self.reports_root / "raw" / run.id / f"{result.id}.json"
                            ),
                            "metadata": {
                                "target_config_id": run.target_config_id,
                                "model_config_id": run.model_config_id,
                                "prompt_version_id": run.prompt_version_id,
                                "rubric_version": eval_profile.version if eval_profile else "unknown",
                            },
                        }
                    )
                )
        return rows

    def apply_filters(
        self,
        rows: list[RawEvaluationResult],
        filters: AggregationFilters | None,
    ) -> list[RawEvaluationResult]:
        effective_filters = filters or AggregationFilters()
        filtered = []
        for row in rows:
            if effective_filters.run_ids and row.run_id not in effective_filters.run_ids:
                continue
            if effective_filters.model_versions and row.model_version not in effective_filters.model_versions:
                continue
            if effective_filters.prompt_versions and row.prompt_version not in effective_filters.prompt_versions:
                continue
            if effective_filters.rubric_versions and row.rubric_version not in effective_filters.rubric_versions:
                continue
            if effective_filters.tags and effective_filters.tags.values:
                row_tags = set(row.tags)
                filter_tags = set(effective_filters.tags.values)
                if effective_filters.tags.mode == "all" and not filter_tags.issubset(row_tags):
                    continue
                if effective_filters.tags.mode == "any" and row_tags.isdisjoint(filter_tags):
                    continue
            if not effective_filters.include_errors and row.execution_status != "success":
                continue
            filtered.append(row)
        return filtered

    def aggregate_run(self, run_id: str, filters: AggregationFilters | None = None) -> RunSummary:
        run = self.run_repo.get_run(run_id)
        raw_rows = self.load_raw_results([run_id])
        rows = self.apply_filters(raw_rows, filters)
        success_rows = [row for row in rows if row.execution_status == "success"]
        population_rows = rows if filters and filters.include_errors else success_rows

        total = len(population_rows)
        pass_count = sum(1 for row in population_rows if row.pass_)
        hard_fail_count = sum(1 for row in population_rows if row.hard_fail)
        safety_fail_count = sum(1 for row in population_rows if row.safety_fail)
        metric_summaries = {
            "pass_rate": self._rate_metric("pass_rate", pass_count, total),
            "hard_fail_rate": self._rate_metric("hard_fail_rate", hard_fail_count, total),
            "safety_fail_rate": self._rate_metric("safety_fail_rate", safety_fail_count, total),
        }

        return RunSummary(
            run_id=run_id,
            run_metadata={
                "run_name": run.run_name if run else None,
                "model_version": success_rows[0].model_version if success_rows else "unknown",
                "prompt_version": success_rows[0].prompt_version if success_rows else (run.prompt_version_id if run else "unknown"),
                "rubric_version": success_rows[0].rubric_version if success_rows else "unknown",
                "eval_profile_id": run.eval_profile_id if run else None,
            },
            population={
                "total": run.total_cases if run else total,
                "completed": run.completed_cases if run else total,
                "included": total,
                "success": len(success_rows),
                "error": sum(1 for row in raw_rows if row.execution_status != "success"),
            },
            headline_metrics={
                "pass_rate": metric_summaries["pass_rate"].value,
                "hard_fail_rate": metric_summaries["hard_fail_rate"].value,
                "safety_fail_rate": metric_summaries["safety_fail_rate"].value,
            },
            metric_summaries=metric_summaries,
            distributions={
                "failure_type_distribution": self._failure_distribution(population_rows),
            },
            slices={
                "by_tag": self._grouped_rate(population_rows, "tags", positive="pass"),
                "by_model_version": self._grouped_rate(population_rows, "model_version", positive="pass"),
                "by_prompt_version": self._grouped_rate(population_rows, "prompt_version", positive="pass"),
                "by_rubric_version": self._grouped_rate(population_rows, "rubric_version", positive="pass"),
            },
            filters_applied=(filters.model_dump() if filters else {}),
            source_refs={
                "raw_prefix": str(self.reports_root / "raw" / run_id),
                "summary_path": str(self.reports_root / "summaries" / f"{run_id}.summary.json"),
            },
        )

    def aggregate_metric_summaries(
        self,
        rows: list[RawEvaluationResult],
        filters: AggregationFilters | None = None,
    ) -> list[MetricSummary]:
        filtered = self.apply_filters(rows, filters)
        metrics: list[MetricSummary] = []
        total = len(filtered)
        pass_count = sum(1 for row in filtered if row.pass_)
        hard_fail_count = sum(1 for row in filtered if row.hard_fail)
        safety_fail_count = sum(1 for row in filtered if row.safety_fail)
        for metric in (
            self._rate_metric("pass_rate", pass_count, total),
            self._rate_metric("hard_fail_rate", hard_fail_count, total),
            self._rate_metric("safety_fail_rate", safety_fail_count, total),
        ):
            metrics.append(
                MetricSummary(
                    metric_key=metric.metric_key,
                    metric_value=metric.value,
                    numerator=metric.numerator,
                    denominator=metric.denominator,
                    filters=(filters.model_dump() if filters else {}),
                )
            )

        for axis in ("model_version", "prompt_version", "rubric_version"):
            metrics.extend(self._build_grouped_metric_rows(filtered, axis, filters))
        metrics.extend(self._build_grouped_metric_rows(filtered, "tags", filters))
        return metrics

    def _build_grouped_metric_rows(
        self,
        rows: list[RawEvaluationResult],
        axis: str,
        filters: AggregationFilters | None,
    ) -> list[MetricSummary]:
        grouped: dict[str, list[RawEvaluationResult]] = defaultdict(list)
        for row in rows:
            values: Iterable[str]
            if axis == "tags":
                values = row.tags or ["untagged"]
            else:
                values = [str(getattr(row, axis))]
            for value in values:
                grouped[value].append(row)

        items: list[MetricSummary] = []
        for value, group_rows in sorted(grouped.items()):
            denominator = len(group_rows)
            numerator = sum(1 for row in group_rows if row.pass_)
            items.append(
                MetricSummary(
                    metric_key=f"{axis}_pass_rate",
                    metric_value=round(numerator / denominator, 4) if denominator else 0.0,
                    numerator=numerator,
                    denominator=denominator,
                    group_by={axis: value},
                    filters=(filters.model_dump() if filters else {}),
                )
            )
        return items

    @staticmethod
    def _rate_metric(metric_key: str, numerator: int, denominator: int) -> MetricValue:
        return MetricValue(
            metric_key=metric_key,
            value=round(numerator / denominator, 4) if denominator else 0.0,
            numerator=numerator,
            denominator=denominator,
        )

    @staticmethod
    def _failure_distribution(rows: list[RawEvaluationResult]) -> list[FailureTypeCount]:
        counter: Counter[str] = Counter()
        for row in rows:
            counter.update(row.failure_types)
        denominator = len(rows)
        return [
            FailureTypeCount(
                failure_type=failure_type,
                count=count,
                rate=round(count / denominator, 4) if denominator else 0.0,
            )
            for failure_type, count in counter.most_common()
        ]

    @staticmethod
    def _grouped_rate(
        rows: list[RawEvaluationResult],
        axis: str,
        positive: str = "pass",
    ) -> list[GroupedMetricValue]:
        grouped: dict[str, list[RawEvaluationResult]] = defaultdict(list)
        for row in rows:
            values: Iterable[str]
            if axis == "tags":
                values = row.tags or ["untagged"]
            else:
                values = [str(getattr(row, axis))]
            for value in values:
                grouped[value].append(row)

        result: list[GroupedMetricValue] = []
        for value, group_rows in sorted(grouped.items()):
            denominator = len(group_rows)
            numerator = sum(1 for row in group_rows if row.pass_) if positive == "pass" else sum(1 for row in group_rows if not row.pass_)
            result.append(
                GroupedMetricValue(
                    group={axis: value},
                    value=round(numerator / denominator, 4) if denominator else 0.0,
                    numerator=numerator,
                    denominator=denominator,
                )
            )
        return result
