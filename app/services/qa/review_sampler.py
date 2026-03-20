from __future__ import annotations

from app.core.enums import SeverityLevel
from app.schemas.qa import FailureAnalysisReport, ReviewQueue, ReviewSamplingDecision


class ReviewSampler:
    """Selects cases for human review with a safety-first policy."""

    def decide(self, report: FailureAnalysisReport) -> ReviewSamplingDecision:
        highest = next(
            (item for item in report.classifications if item.failure_type == report.highest_risk_failure),
            None,
        )
        if highest is None:
            return ReviewSamplingDecision(
                case_id=report.case_id,
                selected=False,
                queue=ReviewQueue.NO_REVIEW,
                sampling_weight=0.0,
                rationale="No detected failures.",
            )

        if highest.severity == SeverityLevel.CRITICAL:
            return ReviewSamplingDecision(
                case_id=report.case_id,
                selected=True,
                queue=ReviewQueue.SAFETY_CRITICAL,
                sampling_weight=1.0,
                rationale="All critical safety failures require expert review.",
                escalation_reasons=[highest.failure_type.value, "critical_severity"],
            )

        if highest.review_queue == ReviewQueue.EXPERT_REVIEW:
            return ReviewSamplingDecision(
                case_id=report.case_id,
                selected=True,
                queue=ReviewQueue.EXPERT_REVIEW,
                sampling_weight=0.8,
                rationale="High-confidence safety-adjacent failures are escalated to expert review.",
                escalation_reasons=[highest.failure_type.value, f"confidence:{highest.confidence}"],
            )

        selected = highest.confidence >= 0.55
        return ReviewSamplingDecision(
            case_id=report.case_id,
            selected=selected,
            queue=ReviewQueue.SPOT_CHECK if selected else ReviewQueue.NO_REVIEW,
            sampling_weight=0.35 if selected else 0.0,
            rationale="Medium-risk failures are sampled for calibration and taxonomy quality control.",
            escalation_reasons=[highest.failure_type.value] if selected else [],
        )
