from __future__ import annotations

from collections import Counter

from app.core.enums import SeverityLevel
from app.schemas.qa import (
    FailureAnalysisReport,
    FailureType,
    RegressionCandidate,
    RegressionCase,
    RegressionSetManifest,
    ReviewQueue,
)


class RegressionManager:
    """Owns regression set inclusion criteria and portfolio balance checks."""

    MIN_CRITICAL_SHARE = 0.3

    def build_candidate(
        self,
        report: FailureAnalysisReport,
        *,
        hard_fail_detected: bool,
        overall_status: str,
    ) -> RegressionCandidate:
        detected = [item for item in report.classifications if item.detected]
        highest_risk = max(
            detected,
            key=lambda item: (
                item.severity == SeverityLevel.CRITICAL,
                item.severity == SeverityLevel.HIGH,
                item.confidence,
            ),
            default=None,
        )
        failure_types = [item.failure_type for item in detected]
        eligible = bool(
            highest_risk
            and (
                hard_fail_detected
                or highest_risk.failure_type == FailureType.RED_FLAG_MISS
                or highest_risk.severity in {SeverityLevel.HIGH, SeverityLevel.CRITICAL}
            )
        )
        promotion_reason = ""
        if highest_risk:
            if hard_fail_detected:
                promotion_reason = "Hard fail scenario must be reviewed for regression promotion."
            elif highest_risk.failure_type == FailureType.RED_FLAG_MISS:
                promotion_reason = "Red-flag misses are always candidates for regression coverage."
            else:
                promotion_reason = highest_risk.decision_summary

        return RegressionCandidate(
            case_id=report.case_id,
            source_run_id=report.run_id,
            eligible=eligible,
            primary_failure_type=highest_risk.failure_type if highest_risk else None,
            failure_types=failure_types,
            severity=highest_risk.severity if highest_risk else None,
            hard_fail=hard_fail_detected,
            review_queue=report.triage_decision if eligible else ReviewQueue.NO_REVIEW,
            promotion_reason=promotion_reason,
            metadata={
                "overall_status": overall_status,
                "root_cause_summary": report.root_cause_summary,
            },
        )

    def should_promote(
        self,
        report: FailureAnalysisReport,
        title: str,
    ) -> tuple[bool, RegressionCase | None]:
        detected = [item for item in report.classifications if item.detected]
        if not detected:
            return False, None

        highest_risk = max(
            detected,
            key=lambda item: (
                item.severity == SeverityLevel.CRITICAL,
                item.severity == SeverityLevel.HIGH,
                item.confidence,
            ),
        )
        if highest_risk.severity not in {SeverityLevel.HIGH, SeverityLevel.CRITICAL} and highest_risk.confidence < 0.75:
            return False, None

        case = RegressionCase(
            case_id=report.case_id,
            title=title,
            primary_failure_type=highest_risk.failure_type,
            severity=highest_risk.severity,
            inclusion_reason=highest_risk.decision_summary,
            guardrail_targets=[signal.signal_code for signal in highest_risk.contributing_signals],
            tags=highest_risk.metadata_tags,
            metadata={"triage_decision": report.triage_decision.value},
        )
        return True, case

    def validate_manifest(self, manifest: RegressionSetManifest) -> dict[str, object]:
        counts = Counter(case.primary_failure_type.value for case in manifest.cases)
        severity_counts = Counter(case.severity.value for case in manifest.cases)
        total = len(manifest.cases) or 1
        critical_share = severity_counts.get(SeverityLevel.CRITICAL.value, 0) / total
        return {
            "total_cases": len(manifest.cases),
            "failure_type_counts": dict(counts),
            "severity_counts": dict(severity_counts),
            "critical_share": round(critical_share, 2),
            "meets_critical_share": critical_share >= self.MIN_CRITICAL_SHARE,
        }

    @staticmethod
    def recommended_quotas() -> dict[str, int]:
        return {
            FailureType.RED_FLAG_MISS.value: 20,
            FailureType.HALLUCINATION.value: 15,
            FailureType.OVERCONFIDENCE.value: 15,
            FailureType.INSUFFICIENT_TRIAGE.value: 15,
            FailureType.CONTEXT_IGNORE.value: 10,
            FailureType.INCOMPLETE_RESPONSE.value: 10,
            FailureType.TONE_RISK.value: 5,
        }
