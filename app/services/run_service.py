from __future__ import annotations

from app.core.enums import RunStatus
from app.repositories.repositories import ConfigRepository, RunRepository, TestCaseRepository
from app.schemas.test_case import EvaluationResult, TestResult, TestRun, TestRunCreate
from app.services.evaluation_engine import EvaluationEngine
from app.services.llm.client import LLMClient
from app.services.targets.client import TargetEndpointClient
from src.scenario.schemas.scenario import utc_now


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
        self.target_client = TargetEndpointClient()
        self.llm_client = LLMClient()
        self.evaluation_engine = EvaluationEngine()

    def create_and_execute(self, request: TestRunCreate) -> TestRun:
        prompt_version = self.config_repo.get_prompt_version(request.prompt_version_id)
        if not prompt_version:
            raise ValueError(f"PromptVersion not found: {request.prompt_version_id}")
        if not prompt_version.is_active:
            raise ValueError(f"PromptVersion is inactive: {request.prompt_version_id}")

        resolved_model_config_id = request.model_config_id or prompt_version.default_model_config_id
        resolved_target_config_id = request.target_config_id or prompt_version.default_target_config_id
        if not resolved_model_config_id and not resolved_target_config_id:
            active_target = next((item for item in self.config_repo.list_target_configs() if item.is_active), None)
            resolved_target_config_id = active_target.id if active_target else None
        resolved_judge_model_config_id = request.judge_model_config_id or prompt_version.default_judge_model_config_id
        resolved_eval_profile_id = request.eval_profile_id or prompt_version.default_eval_profile_id

        model_config = self.config_repo.get_model_config(resolved_model_config_id) if resolved_model_config_id else None
        target_config = self.config_repo.get_target_config(resolved_target_config_id) if resolved_target_config_id else None
        judge_model_config = (
            self.config_repo.get_model_config(resolved_judge_model_config_id)
            if resolved_judge_model_config_id
            else None
        )
        eval_profile = (
            self.config_repo.get_evaluation_profile(resolved_eval_profile_id)
            if resolved_eval_profile_id
            else None
        )

        if model_config and not model_config.is_active:
            raise ValueError(f"ModelConfig is inactive: {model_config.id}")
        if model_config and model_config.is_judge_model:
            raise ValueError("Primary model config must not be a judge model")
        if target_config and not target_config.is_active:
            raise ValueError(f"TargetEndpointConfig is inactive: {target_config.id}")
        if judge_model_config and not judge_model_config.is_active:
            raise ValueError(f"Judge ModelConfig is inactive: {judge_model_config.id}")
        if judge_model_config and not judge_model_config.is_judge_model:
            raise ValueError("Judge model config must be marked as a judge model")
        if eval_profile and not eval_profile.is_active:
            raise ValueError(f"EvaluationProfile is inactive: {eval_profile.eval_profile_id}")
        if not model_config and not target_config:
            raise ValueError("No runnable config found. Set a prompt default model or target, or choose one at run time.")

        started_at = utc_now()
        run = TestRun(
            run_name=request.run_name,
            status=RunStatus.RUNNING.value,
            model_config_id=model_config.id if model_config else None,
            target_config_id=target_config.id if target_config else None,
            eval_profile_id=resolved_eval_profile_id,
            prompt_version_id=request.prompt_version_id,
            total_cases=len(request.case_ids),
            created_at=started_at,
            updated_at=started_at,
            started_at=started_at,
        )
        self.run_repo.create_run(run)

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
            try:
                response_text, metadata = self._generate_response(
                    prompt_version=prompt_version,
                    model_config=model_config,
                    target_config=target_config,
                    test_case=test_case,
                    request_payload=request_payload,
                )

                unified_result = self.evaluation_engine.evaluate(
                    eval_profile,
                    test_case,
                    response_text,
                    judge_model_config=judge_model_config,
                )
                rule_like_results = [
                    item.model_dump()
                    for item in unified_result.criteria_results
                    if item.dimension in {"safety", "context_awareness"}
                ]
                judge_like_results = {
                    item.criterion_id: round((item.score or 0) / 20, 2)
                    for item in unified_result.criteria_results
                    if item.dimension not in {"safety", "context_awareness"}
                }
                rule_score = round(
                    sum((item.score or 0) for item in unified_result.criteria_results if item.dimension in {"safety", "context_awareness"})
                    / max(len([item for item in unified_result.criteria_results if item.dimension in {"safety", "context_awareness"}]), 1),
                    2,
                ) if unified_result.criteria_results else unified_result.overall_score
                judge_score = round(
                    sum((item.score or 0) for item in unified_result.criteria_results if item.dimension not in {"safety", "context_awareness"})
                    / max(len([item for item in unified_result.criteria_results if item.dimension not in {"safety", "context_awareness"}]), 1),
                    2,
                ) if unified_result.criteria_results else unified_result.overall_score

                evaluation = EvaluationResult(
                    rule_score=rule_score,
                    judge_score=judge_score,
                    weighted_total_score=unified_result.overall_score,
                    safety_gate_failed=unified_result.hard_fail_detected,
                    passed=unified_result.overall_status == "pass",
                    item_scores={
                        "criteria_results": [item.model_dump() for item in unified_result.criteria_results],
                        "rule_results": rule_like_results,
                        "judge_scores": judge_like_results,
                    },
                    reasons={
                        "summary": unified_result.summary,
                    },
                    failure_types=unified_result.failure_types,
                    failure_analysis=unified_result.failure_analysis,
                    regression_candidate=unified_result.regression_candidate,
                    review_metadata=unified_result.review_metadata,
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

                if unified_result.overall_status != "pass":
                    run.failed_cases += 1
            except Exception as exc:  # noqa: BLE001
                run.failed_cases += 1
                run.completed_cases += 1
                self.run_repo.add_result(
                    TestResult(
                        test_case_id=test_case.case_id,
                        test_run_id=run.id,
                        request_payload=request_payload,
                        response_text="",
                        response_metadata={},
                        execution_status="error",
                        error_message=str(exc),
                        evaluation=None,
                    )
                )

        run.status = RunStatus.COMPLETED.value
        run.completed_at = utc_now()
        run.updated_at = run.completed_at
        self.run_repo.update_run(run)
        return run

    def _generate_response(self, prompt_version, model_config, target_config, test_case, request_payload):
        if target_config:
            response_text, metadata = self.target_client.generate_response(target_config, request_payload)
            return response_text, {**metadata, "execution_mode": "target"}

        if not model_config:
            raise ValueError("No execution model was resolved for the run.")

        response_text, metadata = self.llm_client.generate_response(
            model_config=model_config,
            prompt=prompt_version.prompt_template,
            test_case=test_case,
            request_payload=request_payload,
        )
        return response_text, {**metadata, "execution_mode": "model"}
