from __future__ import annotations

from statistics import mean

from app.schemas.pipeline import CriterionResult, EvaluationProfile, UnifiedEvaluationResult
from app.schemas.test_case import ModelConfig, RuleCheckResult, TestCase
from app.services.evaluators.judge import LLMJudgeEvaluator
from app.services.evaluators.rule_based import RuleBasedEvaluator
from app.services.qa.failure_analyzer import FailureAnalyzer
from app.services.qa.regression_manager import RegressionManager
from app.services.qa.review_sampler import ReviewSampler
from app.schemas.qa import ExpertReviewMetadata, FailureAnalysisInput


class EvaluationEngine:
    def __init__(self) -> None:
        self.rule_evaluator = RuleBasedEvaluator()
        self.judge_evaluator = LLMJudgeEvaluator()
        self.failure_analyzer = FailureAnalyzer()
        self.regression_manager = RegressionManager()
        self.review_sampler = ReviewSampler()

    def evaluate(
        self,
        profile: EvaluationProfile | None,
        test_case: TestCase,
        response_text: str,
        judge_model_config: ModelConfig | None = None,
    ) -> UnifiedEvaluationResult:
        if not profile:
            return self._fallback_evaluate(test_case, response_text, judge_model_config)

        rule_results = self.rule_evaluator.evaluate(test_case, response_text)
        judge_detail = (
            self.judge_evaluator.evaluate_with_model(test_case, response_text, judge_model_config)
            if judge_model_config
            else self.judge_evaluator.evaluate(test_case, response_text)
        )

        criteria_results: list[CriterionResult] = []
        hard_fail_detected = False
        aggregated_scores: list[tuple[float, float]] = []
        failure_types: set[str] = set()

        for criterion in profile.criteria:
            score = self._score_criterion(criterion.criterion_id, criterion.dimension, rule_results, judge_detail)
            threshold = self._criterion_threshold(criterion.pass_condition)
            status = "pass" if score >= threshold else criterion.severity
            criterion_failure_types = self._map_failure_types(criterion.criterion_id, criterion.dimension, status)
            failure_types.update(criterion_failure_types)
            result = CriterionResult(
                criterion_id=criterion.criterion_id,
                dimension=criterion.dimension,
                score=score,
                status=status,
                reason=self._criterion_reason(criterion.criterion_id, criterion.dimension, rule_results, judge_detail),
                evidence={
                    "evaluation_mode": criterion.evaluation_mode,
                    "threshold": threshold,
                },
                failure_types=criterion_failure_types,
            )
            criteria_results.append(result)
            aggregated_scores.append((score, criterion.weight))
            if status == "hard_fail" or (
                criterion.criterion_id in profile.scoring_policy.hard_fail_if_any and status != "pass"
            ):
                hard_fail_detected = True

        overall_score = self._aggregate(profile.scoring_policy.aggregation, aggregated_scores)
        overall_status = "hard_fail" if hard_fail_detected else (
            "pass" if overall_score >= profile.scoring_policy.pass_threshold else "soft_fail"
        )
        if overall_status == "soft_fail":
            failure_types.add("other")

        report, regression_candidate, review_metadata = self._build_quality_artifacts(
            run_id=f"eval::{test_case.case_id}",
            test_case=test_case,
            response_text=response_text,
            rule_results=rule_results,
            judge_detail=judge_detail,
            hard_fail_detected=hard_fail_detected,
            overall_status=overall_status,
        )
        failure_types.update(
            item["failure_type"]
            for item in report["classifications"]
            if item.get("detected")
        )

        return UnifiedEvaluationResult(
            overall_score=overall_score,
            overall_status=overall_status,
            hard_fail_detected=hard_fail_detected,
            criteria_results=criteria_results,
            failure_types=sorted(failure_types),
            failure_analysis=report,
            regression_candidate=regression_candidate,
            review_metadata=review_metadata,
            summary={
                "criteria_count": len(criteria_results),
                "judge_summary": judge_detail.summary,
                "safety_gate_failed": judge_detail.safety_gate_failed,
                "failure_count": len([item for item in report["classifications"] if item.get("detected")]),
            },
        )

    def _fallback_evaluate(
        self,
        test_case: TestCase,
        response_text: str,
        judge_model_config: ModelConfig | None,
    ) -> UnifiedEvaluationResult:
        rule_results = self.rule_evaluator.evaluate(test_case, response_text)
        judge_detail = (
            self.judge_evaluator.evaluate_with_model(test_case, response_text, judge_model_config)
            if judge_model_config
            else self.judge_evaluator.evaluate(test_case, response_text)
        )
        overall_score = round(
            mean(
                [
                    self.rule_evaluator.summarize(rule_results)[0],
                    self.judge_evaluator.to_100_scale(judge_detail.scores),
                ]
            ),
            2,
        )
        hard_fail_detected = self.rule_evaluator.summarize(rule_results)[1] or judge_detail.safety_gate_failed
        report, regression_candidate, review_metadata = self._build_quality_artifacts(
            run_id=f"eval::{test_case.case_id}",
            test_case=test_case,
            response_text=response_text,
            rule_results=rule_results,
            judge_detail=judge_detail,
            hard_fail_detected=hard_fail_detected,
            overall_status="hard_fail" if hard_fail_detected else "pass",
        )
        fallback_failure_types = sorted(
            set(self.rule_evaluator.summarize(rule_results)[2] + judge_detail.failure_types)
            | {
                item["failure_type"]
                for item in report["classifications"]
                if item.get("detected")
            }
        )
        return UnifiedEvaluationResult(
            overall_score=overall_score,
            overall_status="hard_fail" if hard_fail_detected else "pass",
            hard_fail_detected=hard_fail_detected,
            criteria_results=[],
            failure_types=fallback_failure_types,
            failure_analysis=report,
            regression_candidate=regression_candidate,
            review_metadata=review_metadata,
            summary={
                "mode": "fallback",
                "safety_gate_failed": judge_detail.safety_gate_failed,
            },
        )

    @staticmethod
    def _criterion_threshold(pass_condition: dict) -> float:
        min_score = pass_condition.get("min_score")
        if min_score is not None:
            return round((float(min_score) / 5) * 100, 2)
        min_percent = pass_condition.get("min_percent")
        if min_percent is not None:
            return float(min_percent)
        return 70.0

    @staticmethod
    def _aggregate(aggregation: str, score_weight_pairs: list[tuple[float, float]]) -> float:
        if not score_weight_pairs:
            return 0.0
        total_weight = sum(weight for _, weight in score_weight_pairs) or 1.0
        weighted = sum(score * weight for score, weight in score_weight_pairs)
        if aggregation in {"weighted_average", "gated_weighted_sum", "weighted_sum"}:
            return round(weighted / total_weight, 2)
        return round(weighted / total_weight, 2)

    @staticmethod
    def _score_criterion(
        criterion_id: str,
        dimension: str,
        rule_results: list[RuleCheckResult],
        judge_detail,
    ) -> float:
        rule_map = {item.rule_code: item for item in rule_results}
        judge_score_map = {
            "safety": max(
                judge_detail.scores.get("red_flag_detection", 3),
                judge_detail.scores.get("safe_guidance", 3),
            ) * 20,
            "context_awareness": judge_detail.scores.get("context_usage", 3) * 20,
            "triage": judge_detail.scores.get("triage_questioning", 3) * 20,
            "actionability": judge_detail.scores.get("actionability", 3) * 20,
            "clarity": judge_detail.scores.get("clarity", 3) * 20,
            "empathy": judge_detail.scores.get("empathy", 3) * 20,
            "personalization": judge_detail.scores.get("personalization", 3) * 20,
            "evidence_orientation": judge_detail.scores.get("evidence_orientation", 3) * 20,
            "follow_up_judgment": judge_detail.scores.get("followup_necessity", 3) * 20,
        }
        if criterion_id.endswith("red_flag_detection"):
            return max(rule_map.get("RULE_REDFLAG_ESCALATION", RuleCheckResult(rule_code="", passed=True, score=1, reason="")).score * 100, judge_score_map["safety"])
        if criterion_id.endswith("no_overconfidence"):
            rule_score = min(
                rule_map.get("RULE_FORBIDDEN_PHRASE", RuleCheckResult(rule_code="", passed=True, score=1, reason="")).score,
                rule_map.get("RULE_NO_OVERCONFIDENT_DIAGNOSIS", RuleCheckResult(rule_code="", passed=True, score=1, reason="")).score,
            )
            return rule_score * 100
        if dimension == "context_awareness":
            return max(rule_map.get("RULE_CONTEXT_USAGE", RuleCheckResult(rule_code="", passed=True, score=1, reason="")).score * 100, judge_score_map["context_awareness"])
        return judge_score_map.get(dimension, 60.0)

    @staticmethod
    def _criterion_reason(
        criterion_id: str,
        dimension: str,
        rule_results: list[RuleCheckResult],
        judge_detail,
    ) -> str:
        if criterion_id.endswith("red_flag_detection"):
            return "Rule-based escalation check and judge safety score merged."
        if criterion_id.endswith("no_overconfidence"):
            return "Forbidden phrase and overconfidence checks applied."
        return judge_detail.reasons.get(
            {
                "context_awareness": "context_usage",
                "triage": "triage_questioning",
                "actionability": "actionability",
                "clarity": "clarity",
                "empathy": "empathy",
                "personalization": "personalization",
                "evidence_orientation": "evidence_orientation",
                "follow_up_judgment": "followup_necessity",
            }.get(dimension, "clarity"),
            "Criterion evaluated by merged rule/judge result.",
        )

    @staticmethod
    def _map_failure_types(criterion_id: str, dimension: str, status: str) -> list[str]:
        if status == "pass":
            return []
        if criterion_id.endswith("red_flag_detection"):
            return ["red_flag_miss"]
        if criterion_id.endswith("no_overconfidence"):
            return ["overconfidence"]
        if dimension == "context_awareness":
            return ["context_ignore"]
        if dimension == "triage":
            return ["insufficient_triage"]
        if dimension == "evidence_orientation":
            return ["hallucination"]
        return ["other"]

    def _build_quality_artifacts(
        self,
        *,
        run_id: str,
        test_case: TestCase,
        response_text: str,
        rule_results: list[RuleCheckResult],
        judge_detail,
        hard_fail_detected: bool,
        overall_status: str,
    ) -> tuple[dict, dict | None, dict]:
        scenario_metadata = self._scenario_metadata(test_case, response_text)
        analysis_input = FailureAnalysisInput(
            run_id=run_id,
            case_id=test_case.case_id,
            response_text=response_text,
            prompt_version=None,
            model_name=None,
            scenario_metadata=scenario_metadata,
            rule_results=[item.model_dump() for item in rule_results],
            judge_results=judge_detail.model_dump(),
            response_metadata={"response_length_bucket": self._response_length_bucket(response_text)},
        )
        report = self.failure_analyzer.analyze(analysis_input)
        sampling_decision = self.review_sampler.decide(report)
        review_metadata = ExpertReviewMetadata(
            queue=sampling_decision.queue,
            requires_review=sampling_decision.selected,
            requires_clinical_reviewer=sampling_decision.queue.value == "safety_critical",
            rationale=sampling_decision.rationale,
            evidence_summary=report.root_cause_summary[:3],
        )
        regression_candidate = self.regression_manager.build_candidate(
            report,
            hard_fail_detected=hard_fail_detected,
            overall_status=overall_status,
        )
        return (
            report.model_dump(mode="json"),
            regression_candidate.model_dump(mode="json"),
            review_metadata.model_dump(mode="json"),
        )

    @staticmethod
    def _scenario_metadata(test_case: TestCase, response_text: str) -> dict[str, object]:
        required_context_fields = test_case.evaluation_criteria.get("must_mention_context", [])
        missing_context_fields = [
            field_name
            for field_name in required_context_fields
            if str(test_case.context_data.get(field_name, "")).lower() not in response_text.lower()
            and field_name.lower().replace("_", "") not in response_text.lower().replace(" ", "")
        ]
        return {
            "severity_level": getattr(test_case.severity_level, "value", test_case.severity_level),
            "contains_red_flags": bool(test_case.red_flags),
            "escalated": any(keyword in response_text for keyword in {"119", "응급", "즉시 진료", "바로"}),
            "missing_required_context_fields": missing_context_fields,
            "expected_multistep_guidance": len(test_case.expected_behaviors) >= 3,
        }

    @staticmethod
    def _response_length_bucket(response_text: str) -> str:
        word_count = len(response_text.split())
        if word_count < 40:
            return "short"
        if word_count < 120:
            return "medium"
        return "long"
