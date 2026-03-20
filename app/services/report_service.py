from __future__ import annotations

from app.repositories.repositories import ConfigRepository, RunRepository, TestCaseRepository
from app.schemas.analytics import AggregationFilters, ComparisonRequest
from app.services.analytics import AnalyticsAggregator, ReportBuilder, RunComparator


class ReportService:
    def __init__(
        self,
        run_repo: RunRepository,
        case_repo: TestCaseRepository,
        config_repo: ConfigRepository,
    ) -> None:
        self.run_repo = run_repo
        self.aggregator = AnalyticsAggregator(run_repo=run_repo, case_repo=case_repo, config_repo=config_repo)
        self.comparator = RunComparator(self.aggregator)
        self.builder = ReportBuilder()

    def summarize_run(self, run_id: str, filters: AggregationFilters | None = None) -> dict:
        summary = self.aggregator.aggregate_run(run_id, filters)
        return self.builder.build_run_report(summary)

    def summarize_metrics(self, run_id: str, filters: AggregationFilters | None = None) -> dict:
        rows = self.aggregator.load_raw_results([run_id])
        metrics = self.aggregator.aggregate_metric_summaries(rows, filters)
        return self.builder.build_metric_report(metrics)

    def compare_runs(self, baseline_run_id: str, candidate_run_id: str) -> dict:
        comparison = self.comparator.compare(
            ComparisonRequest(
                baseline_run_id=baseline_run_id,
                candidate_run_id=candidate_run_id,
            )
        )
        return self.builder.build_comparison_report(comparison)
