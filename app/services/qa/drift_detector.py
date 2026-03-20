from __future__ import annotations

from app.schemas.qa import DriftDetectionReport, DriftMetric, DriftSnapshot


class DriftDetector:
    """Compares current failure patterns against a baseline for future monitoring."""

    def compare(self, baseline: DriftSnapshot, current: DriftSnapshot) -> DriftDetectionReport:
        metrics: list[DriftMetric] = []

        for failure_type, baseline_value in baseline.failure_rate_by_type.items():
            current_value = current.failure_rate_by_type.get(failure_type, 0.0)
            delta = round(current_value - baseline_value, 4)
            threshold = 0.05 if failure_type == "red_flag_miss" else 0.08
            metrics.append(
                DriftMetric(
                    metric_name=f"failure_rate:{failure_type}",
                    baseline_value=baseline_value,
                    current_value=current_value,
                    delta=delta,
                    threshold=threshold,
                    drifted=abs(delta) >= threshold,
                    notes="Failure-rate change over monitoring windows.",
                )
            )

        for score_key, baseline_value in baseline.judge_score_means.items():
            current_value = current.judge_score_means.get(score_key, baseline_value)
            delta = round(current_value - baseline_value, 4)
            metrics.append(
                DriftMetric(
                    metric_name=f"judge_score:{score_key}",
                    baseline_value=baseline_value,
                    current_value=current_value,
                    delta=delta,
                    threshold=0.4,
                    drifted=abs(delta) >= 0.4,
                    notes="Mean judge score change across windows.",
                )
            )

        drift_detected = any(metric.drifted for metric in metrics)
        actions = [
            "Re-sample expert review for impacted cohorts.",
            "Check whether prompt, model, or traffic mix changed between windows.",
            "Refresh the regression set if new high-severity patterns persist.",
        ] if drift_detected else []

        return DriftDetectionReport(
            baseline_window=baseline.window_label,
            current_window=current.window_label,
            metrics=metrics,
            drift_detected=drift_detected,
            recommended_actions=actions,
        )
