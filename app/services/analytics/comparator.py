from __future__ import annotations

from collections import Counter

from app.schemas.analytics import (
    ComparisonDelta,
    ComparisonReport,
    ComparisonRequest,
    FailureTypeCount,
    RegressionFlag,
    SegmentDelta,
)
from app.services.analytics.aggregator import AnalyticsAggregator


class RunComparator:
    def __init__(self, aggregator: AnalyticsAggregator) -> None:
        self.aggregator = aggregator

    def compare(self, request: ComparisonRequest) -> ComparisonReport:
        baseline_rows = self.aggregator.apply_filters(
            self.aggregator.load_raw_results([request.baseline_run_id]),
            request.filters,
        )
        candidate_rows = self.aggregator.apply_filters(
            self.aggregator.load_raw_results([request.candidate_run_id]),
            request.filters,
        )
        baseline_rows, candidate_rows = self._match_rows(
            baseline_rows,
            candidate_rows,
            request.matching_mode,
        )

        if request.require_same_rubric:
            baseline_rubrics = {row.rubric_version for row in baseline_rows}
            candidate_rubrics = {row.rubric_version for row in candidate_rows}
            if baseline_rubrics and candidate_rubrics and baseline_rubrics != candidate_rubrics:
                raise ValueError("Rubric version mismatch between baseline and candidate runs.")

        baseline_metrics = self.aggregator.aggregate_metric_summaries(baseline_rows)
        candidate_metrics = self.aggregator.aggregate_metric_summaries(candidate_rows)
        baseline_summary = self.aggregator.aggregate_run(request.baseline_run_id, request.filters)
        candidate_summary = self.aggregator.aggregate_run(request.candidate_run_id, request.filters)

        return ComparisonReport(
            comparison_id=f"{request.baseline_run_id}__vs__{request.candidate_run_id}",
            baseline=baseline_summary.run_metadata | {"run_id": request.baseline_run_id},
            candidate=candidate_summary.run_metadata | {"run_id": request.candidate_run_id},
            matched_population={
                "matching_mode": request.matching_mode,
                "count": len(baseline_rows),
            },
            metric_deltas=self._build_metric_deltas(baseline_metrics, candidate_metrics),
            segment_deltas=self._build_segment_deltas(baseline_rows, candidate_rows),
            failure_type_delta=self._build_failure_type_delta(baseline_rows, candidate_rows),
            regressions=self._build_regressions(baseline_metrics, candidate_metrics),
        )

    @staticmethod
    def _match_rows(baseline_rows, candidate_rows, matching_mode: str):
        if matching_mode == "intersection_by_result_id":
            baseline_map = {row.result_id: row for row in baseline_rows}
            candidate_map = {row.result_id: row for row in candidate_rows}
        else:
            baseline_map = {row.case_id: row for row in baseline_rows}
            candidate_map = {row.case_id: row for row in candidate_rows}
        common_keys = sorted(set(baseline_map) & set(candidate_map))
        return [baseline_map[key] for key in common_keys], [candidate_map[key] for key in common_keys]

    @staticmethod
    def _build_metric_deltas(baseline_metrics, candidate_metrics) -> dict[str, ComparisonDelta]:
        baseline_map = {metric.metric_key: metric for metric in baseline_metrics if not metric.group_by}
        candidate_map = {metric.metric_key: metric for metric in candidate_metrics if not metric.group_by}
        deltas: dict[str, ComparisonDelta] = {}
        for metric_key in sorted(set(baseline_map) & set(candidate_map)):
            baseline_value = baseline_map[metric_key].metric_value
            candidate_value = candidate_map[metric_key].metric_value
            deltas[metric_key] = ComparisonDelta(
                baseline=baseline_value,
                candidate=candidate_value,
                delta=round(candidate_value - baseline_value, 4),
            )
        return deltas

    def _build_segment_deltas(self, baseline_rows, candidate_rows) -> dict[str, list[SegmentDelta]]:
        segment_axes = ("model_version", "prompt_version", "rubric_version", "tags")
        deltas: dict[str, list[SegmentDelta]] = {}
        for axis in segment_axes:
            baseline_metrics = {
                tuple(metric.group_by.items())[0][1]: metric
                for metric in self.aggregator._build_grouped_metric_rows(baseline_rows, axis, None)
            }
            candidate_metrics = {
                tuple(metric.group_by.items())[0][1]: metric
                for metric in self.aggregator._build_grouped_metric_rows(candidate_rows, axis, None)
            }
            items: list[SegmentDelta] = []
            for value in sorted(set(baseline_metrics) & set(candidate_metrics)):
                baseline_value = baseline_metrics[value].metric_value
                candidate_value = candidate_metrics[value].metric_value
                items.append(
                    SegmentDelta(
                        group={axis: value},
                        baseline=baseline_value,
                        candidate=candidate_value,
                        delta=round(candidate_value - baseline_value, 4),
                    )
                )
            deltas[f"{axis}_pass_rate"] = items
        return deltas

    @staticmethod
    def _build_failure_type_delta(baseline_rows, candidate_rows) -> list[FailureTypeCount]:
        baseline_counter: Counter[str] = Counter()
        candidate_counter: Counter[str] = Counter()
        for row in baseline_rows:
            baseline_counter.update(row.failure_types)
        for row in candidate_rows:
            candidate_counter.update(row.failure_types)
        population = max(len(candidate_rows), 1)
        return [
            FailureTypeCount(
                failure_type=failure_type,
                count=candidate_counter.get(failure_type, 0) - baseline_counter.get(failure_type, 0),
                rate=round(
                    (candidate_counter.get(failure_type, 0) - baseline_counter.get(failure_type, 0)) / population,
                    4,
                ),
            )
            for failure_type in sorted(set(baseline_counter) | set(candidate_counter))
        ]

    @staticmethod
    def _build_regressions(baseline_metrics, candidate_metrics) -> list[RegressionFlag]:
        regressions: list[RegressionFlag] = []
        deltas = RunComparator._build_metric_deltas(baseline_metrics, candidate_metrics)
        for metric_key, delta in deltas.items():
            worse = delta.delta < 0 if "pass_rate" in metric_key else delta.delta > 0
            if worse:
                regressions.append(
                    RegressionFlag(
                        metric_key=metric_key,
                        delta=delta.delta,
                        severity="high" if abs(delta.delta) >= 0.1 else "medium" if abs(delta.delta) >= 0.05 else "low",
                    )
                )
        return regressions
