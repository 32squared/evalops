from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.schemas.analytics import ComparisonReport, MetricSummary, RunSummary


class ReportBuilder:
    def __init__(self, reports_root: str = "data/reports") -> None:
        self.reports_root = Path(reports_root)

    def build_run_report(self, summary: RunSummary) -> dict[str, Any]:
        return {
            "report_version": "1.0",
            "report_type": "run_summary",
            "run_id": summary.run_id,
            "generated_at": summary.generated_at.isoformat(),
            "run_metadata": summary.run_metadata,
            "population": summary.population,
            "headline": summary.headline_metrics,
            "metric_summary": {
                key: metric.model_dump()
                for key, metric in summary.metric_summaries.items()
            },
            "failure_type_distribution": [
                item.model_dump() for item in summary.distributions.get("failure_type_distribution", [])
            ],
            "slices": {
                key: [item.model_dump() for item in values]
                for key, values in summary.slices.items()
            },
            "filters": summary.filters_applied,
            "source_refs": summary.source_refs,
        }

    def build_metric_report(self, metrics: list[MetricSummary]) -> dict[str, Any]:
        return {
            "report_version": "1.0",
            "report_type": "metric_summary",
            "generated_at": metrics[0].generated_at.isoformat() if metrics else None,
            "results": [metric.model_dump(mode="json") for metric in metrics],
        }

    def build_comparison_report(self, comparison: ComparisonReport) -> dict[str, Any]:
        return {
            "report_version": "1.0",
            "report_type": "comparison_report",
            "comparison_id": comparison.comparison_id,
            "generated_at": comparison.generated_at.isoformat(),
            "baseline": comparison.baseline,
            "candidate": comparison.candidate,
            "matched_population": comparison.matched_population,
            "metric_deltas": {
                key: value.model_dump() for key, value in comparison.metric_deltas.items()
            },
            "segment_deltas": {
                key: [item.model_dump() for item in values]
                for key, values in comparison.segment_deltas.items()
            },
            "failure_type_delta": [item.model_dump() for item in comparison.failure_type_delta],
            "regressions": [item.model_dump() for item in comparison.regressions],
        }

    def write_json(self, payload: dict[str, Any], path: str) -> None:
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
