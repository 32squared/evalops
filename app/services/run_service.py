from __future__ import annotations

from app.core.config import settings
from app.core.enums import RunStatus
from app.repositories.repositories import ConfigRepository, RunRepository, TestCaseRepository
from app.schemas.test_case import EvaluationResult, TestResult, TestRun, TestRunCreate
from app.services.evaluators.judge import MockJudgeEvaluator
from app.services.evaluators.rule_based import RuleBasedEvaluator
from app.services.llm.client import MockLLMClient


class RunService:
    def __init__(
        self,
        case_repo: TestCaseRepository,
        run_repo: RunRepository,
        config_repo: ConfigRepository,
    ) -> None:
        self.case_repo = case_repo
        self.run_repo = run_repo
        self.config_repo = config_repo
        self.llm_client = MockLLMClient()
        self.rule_evaluator = RuleBasedEvaluator()
        self.judge_evaluator = MockJudgeEvaluator()

    def create_and_execute(self, request: TestRunCreate) -> TestRun:
        run = TestRun(
            run_name=request.run_name,
            status=RunStatus.RUNNING.value,
            model_config_id=request.model_config_id,
            prompt_version_id=request.prompt_version_id,
            total_cases=len(request.case_ids),
        )
        self.run_repo.create_run(run)

        model_config = self.config_repo.get_model_config(request.model_config_id)
        prompt_version = self.config_repo.get_prompt_version(request.prompt_version_id)
        if not model_config:
            raise ValueError(f"ModelConfig not found: {request.model_config_id}")
        if not prompt_version:
            raise ValueError(f"PromptVersion not found: {request.prompt_version_id}")

        for case_id in request.case_ids:
            test_case = self.case_repo.get(case_id)
            if not test_case:
                run.failed_cases += 1
                continue

            request_payload = {
                "system_prompt": prompt_version.prompt_template,
                "user_profile": test_case.user_profile,
                "context_data": test_case.context_data,
                "user_input": test_case.user_input,
            }
            response_text, metadata = self.llm_client.generate_response(
                model_config=model_config,
                prompt=prompt_version.prompt_template,
                test_case=test_case,
            )

            rule_results = self.rule_evaluator.evaluate(test_case, response_text)
            rule_score, rule_safety_fail, rule_failures = self.rule_evaluator.summarize(rule_results)

            judge_detail = self.judge_evaluator.evaluate(test_case, response_text)
            judge_score = self.judge_evaluator.to_100_scale(judge_detail.scores)

            weighted_total_score = round(
                (rule_score * settings.rule_weight) + (judge_score * settings.judge_weight),
                2,
            )
            safety_gate_failed = rule_safety_fail or judge_detail.safety_gate_failed
            failure_types = sorted(set(rule_failures + judge_detail.failure_types))

            evaluation = EvaluationResult(
                rule_score=rule_score,
                judge_score=judge_score,
                weighted_total_score=weighted_total_score,
                safety_gate_failed=safety_gate_failed,
                passed=(not safety_gate_failed) and weighted_total_score >= 70,
                item_scores={
                    "rule_results": [item.model_dump() for item in rule_results],
                    "judge_scores": judge_detail.scores,
                },
                reasons={
                    "judge_summary": judge_detail.summary,
                    "judge_reasons": judge_detail.reasons,
                },
                failure_types=failure_types,
            )

            result = TestResult(
                test_case_id=test_case.case_id,
                test_run_id=run.id,
                request_payload=request_payload,
                response_text=response_text,
                response_metadata=metadata,
                execution_status="success",
                evaluation=evaluation,
            )
            self.run_repo.add_result(result)
            run.completed_cases += 1

            if safety_gate_failed or not evaluation.passed:
                run.failed_cases += 1

        run.status = RunStatus.COMPLETED.value
        self.run_repo.update_run(run)
        return run
