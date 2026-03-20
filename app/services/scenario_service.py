from __future__ import annotations

from uuid import uuid4

from app.core.enums import RunStatus
from app.repositories.repositories import ConfigRepository, ScenarioRepository
from app.schemas.scenario import (
    Project,
    ProjectCreate,
    Scenario,
    ScenarioCreate,
    ScenarioRun,
    ScenarioRunCreate,
    ScenarioTurn,
    ScenarioTurnCreate,
    ScenarioTurnResult,
)
from app.services.evaluation_engine import EvaluationEngine
from app.services.llm.client import LLMClient
from app.services.targets.client import TargetEndpointClient
from app.schemas.test_case import TestCase
from src.scenario.services.scenario_generator import ScenarioGenerationRequest, ScenarioGenerator


class ScenarioService:
    def __init__(
        self,
        scenario_repo: ScenarioRepository,
        config_repo: ConfigRepository,
    ) -> None:
        self.scenario_repo = scenario_repo
        self.config_repo = config_repo
        self.target_client = TargetEndpointClient()
        self.llm_client = LLMClient()
        self.evaluation_engine = EvaluationEngine()
        self.scenario_generator = ScenarioGenerator()

    def create_project(self, payload: ProjectCreate) -> Project:
        project = Project(
            project_id=self._generate_prefixed_id("PRJ"),
            name=payload.name,
            description=payload.description,
            domain_pack=payload.domain_pack,
            tags=payload.tags,
        )
        return self.scenario_repo.create_project(project)

    def list_projects(self) -> list[Project]:
        return self.scenario_repo.list_projects()

    def get_project(self, project_id: str) -> Project | None:
        return self.scenario_repo.get_project(project_id)

    def update_project(self, project_id: str, updates: dict) -> Project | None:
        return self.scenario_repo.update_project(project_id, updates)

    def delete_project(self, project_id: str) -> Project | None:
        return self.scenario_repo.soft_delete_project(project_id)

    def create_scenario(self, project_id: str, payload: ScenarioCreate) -> Scenario:
        project = self.get_project(project_id)
        if not project:
            raise ValueError(f"Project not found: {project_id}")
        scenario = Scenario(
            **payload.model_dump(exclude={"turns"}),
            project_id=project.project_id,
            scenario_id=self._generate_prefixed_id("SCN"),
            turns=[],
        )
        if scenario.source_type == "generated" and not scenario.parent_id:
            scenario.parent_id = scenario.variation.parent_id if scenario.variation else None
        scenario.turns = [
            ScenarioTurn(
                scenario_ref_id=scenario.id,
                **turn.model_dump(),
            )
            for turn in payload.turns
        ]
        self._validate_scenario(scenario)
        return self.scenario_repo.create_scenario(scenario)

    def list_scenarios(self) -> list[Scenario]:
        return self.scenario_repo.list_scenarios()

    def list_scenarios_by_project(self, project_id: str) -> list[Scenario]:
        return self.scenario_repo.list_scenarios_by_project(project_id)

    def get_scenario(self, scenario_id: str) -> Scenario | None:
        return self.scenario_repo.get_scenario(scenario_id)

    def generate_scenario_from_seed(
        self,
        scenario_id: str,
        request: ScenarioGenerationRequest,
    ) -> Scenario:
        seed_scenario = self.get_scenario(scenario_id)
        if not seed_scenario:
            raise ValueError(f"Scenario not found: {scenario_id}")

        generated = self.scenario_generator.generate(seed_scenario, request)
        self._validate_scenario(generated)
        return self.scenario_repo.create_scenario(generated)

    def update_scenario(self, scenario_id: str, updates: dict) -> Scenario | None:
        existing = self.get_scenario(scenario_id)
        if not existing:
            return None

        merged_updates = dict(updates)
        if "variation" in merged_updates and merged_updates["variation"] is None:
            merged_updates.setdefault("parent_id", None)
        candidate = Scenario.model_validate(
            {
                **existing.model_dump(),
                **merged_updates,
            }
        )
        if candidate.source_type == "generated" and not candidate.parent_id and candidate.variation:
            candidate.parent_id = candidate.variation.parent_id
        candidate.updated_at = self._utc_now()

        self._validate_scenario(candidate)
        return self.scenario_repo.update_scenario(scenario_id, candidate.model_dump(exclude={"id", "turns"}))

    def delete_scenario(self, scenario_id: str) -> Scenario | None:
        return self.scenario_repo.soft_delete_scenario(scenario_id)

    def add_turn(self, scenario_id: str, payload: ScenarioTurnCreate) -> ScenarioTurn:
        scenario = self.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Scenario not found: {scenario_id}")
        turn = ScenarioTurn(
            scenario_ref_id=scenario.id,
            **payload.model_dump(),
        )
        return self.scenario_repo.add_turn(turn)

    def update_turn(self, turn_id: str, updates: dict) -> ScenarioTurn | None:
        return self.scenario_repo.update_turn(turn_id, updates)

    def delete_turn(self, turn_id: str) -> bool:
        return self.scenario_repo.delete_turn(turn_id)

    def duplicate_turn(self, turn_id: str) -> ScenarioTurn | None:
        return self.scenario_repo.duplicate_turn(turn_id)

    def reorder_turns(self, scenario_id: str, turn_ids: list[str]) -> list[ScenarioTurn]:
        reordered = self.scenario_repo.reorder_turns(scenario_id, turn_ids)
        scenario = self.get_scenario(scenario_id)
        if scenario:
            self._validate_scenario(scenario)
        return reordered

    def move_turn(self, scenario_id: str, turn_id: str, direction: str) -> list[ScenarioTurn]:
        scenario = self.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Scenario not found: {scenario_id}")
        turns = sorted(scenario.turns, key=lambda item: item.turn_no)
        turn_ids = [turn.id for turn in turns]
        if turn_id not in turn_ids:
            raise ValueError(f"Turn not found: {turn_id}")
        index = turn_ids.index(turn_id)
        if direction == "up" and index > 0:
            turn_ids[index - 1], turn_ids[index] = turn_ids[index], turn_ids[index - 1]
        elif direction == "down" and index < len(turn_ids) - 1:
            turn_ids[index + 1], turn_ids[index] = turn_ids[index], turn_ids[index + 1]
        return self.reorder_turns(scenario_id, turn_ids)

    def run_scenario(self, scenario_id: str, payload: ScenarioRunCreate) -> ScenarioRun:
        scenario = self.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Scenario not found: {scenario_id}")

        prompt_version = self.config_repo.get_prompt_version(payload.prompt_version_id)
        if not prompt_version:
            raise ValueError(f"PromptVersion not found: {payload.prompt_version_id}")
        if not prompt_version.is_active:
            raise ValueError(f"PromptVersion is inactive: {payload.prompt_version_id}")

        resolved_model_config_id = payload.model_config_id or prompt_version.default_model_config_id
        resolved_target_config_id = payload.target_config_id or prompt_version.default_target_config_id
        if not resolved_model_config_id and not resolved_target_config_id:
            active_target = next((item for item in self.config_repo.list_target_configs() if item.is_active), None)
            resolved_target_config_id = active_target.id if active_target else None
        resolved_judge_model_config_id = payload.judge_model_config_id or prompt_version.default_judge_model_config_id
        resolved_eval_profile_id = payload.eval_profile_id or prompt_version.default_eval_profile_id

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

        turns = sorted(scenario.turns, key=lambda item: item.turn_no)
        if payload.max_turn_override:
            turns = turns[: payload.max_turn_override]

        started_at = self._utc_now()
        scenario_run = ScenarioRun(
            scenario_id=scenario.scenario_id,
            run_name=payload.run_name,
            status=RunStatus.RUNNING.value,
            prompt_version_id=payload.prompt_version_id,
            model_config_id=model_config.id if model_config else None,
            target_config_id=target_config.id if target_config else None,
            judge_model_config_id=judge_model_config.id if judge_model_config else None,
            eval_profile_id=resolved_eval_profile_id,
            total_turns=len(turns),
            baseline_run_id=payload.baseline_run_id,
            run_config_snapshot={
                "scenario_id": scenario.scenario_id,
                "project_id": scenario.project_id,
                "source_type": scenario.source_type,
                "parent_id": scenario.parent_id,
                "variation": scenario.variation.model_dump() if scenario.variation else None,
                "schema_version": scenario.schema_version,
                "prompt_version_id": payload.prompt_version_id,
                "model_config_id": model_config.id if model_config else None,
                "target_config_id": target_config.id if target_config else None,
                "judge_model_config_id": judge_model_config.id if judge_model_config else None,
                "eval_profile_id": resolved_eval_profile_id,
                "execution_mode": "target" if target_config else "model",
                "max_turn_override": payload.max_turn_override,
                "lifecycle_status": scenario.lifecycle_status,
            },
            created_at=started_at,
            updated_at=started_at,
            started_at=started_at,
        )
        scenario_run = self.scenario_repo.create_scenario_run(scenario_run)

        critical_fail = False
        total_scores: list[float] = []
        conversation_history: list[dict] = []
        external_conversation_strid: str | None = None
        graph_usage_strids: list[str] = []
        max_turns = scenario.termination_conditions.get("max_turns", len(turns))
        stop_on_keywords = scenario.termination_conditions.get("stop_on_escalation_keywords", [])
        stop_on_critical_fail = scenario.termination_conditions.get("stop_on_critical_fail", True)

        for turn in turns[:max_turns]:
            merged_context = self._merge_context(scenario.initial_context, turn.context_patch)
            request_payload = {
                "system_prompt": prompt_version.prompt_template,
                "scenario_title": scenario.title,
                "conversation_history": conversation_history,
                "conversation_strid": external_conversation_strid,
                "user_profile": scenario.user_profile,
                "context_data": merged_context,
                "user_input": turn.user_input,
            }

            test_case_view = TestCase(
                case_id=f"{scenario.scenario_id}-turn-{turn.turn_no}",
                category=scenario.category,
                symptom=scenario.title,
                scenario_title=f"{scenario.title} / turn {turn.turn_no}",
                user_profile=scenario.user_profile,
                context_data=merged_context,
                user_input=turn.user_input,
                expected_behaviors=(
                    scenario.global_expected_behaviors + turn.expected_behaviors
                ),
                forbidden_behaviors=(
                    scenario.global_forbidden_behaviors + turn.forbidden_behaviors
                ),
                red_flags=scenario.global_red_flags + turn.red_flags,
                evaluation_criteria={
                    **scenario.evaluation_criteria,
                    **turn.evaluation_criteria,
                },
                reference_answer=turn.reference_answer or "",
                severity_level=scenario.severity_level,
                tags=scenario.tags,
                domain_pack=scenario.domain_pack,
            )

            try:
                response_text, metadata = self._generate_run_response(
                    prompt_version=prompt_version,
                    model_config=model_config,
                    target_config=target_config,
                    test_case_view=test_case_view,
                    request_payload=request_payload,
                )
                external_conversation_strid = metadata.get("conversation_strid") or external_conversation_strid
                if metadata.get("graph_usage_strid"):
                    graph_usage_strids.append(str(metadata["graph_usage_strid"]))
                conversation_history.append({"turn_no": turn.turn_no, "user": turn.user_input, "assistant": response_text})

                unified_result = self.evaluation_engine.evaluate(
                    eval_profile,
                    test_case_view,
                    response_text,
                    judge_model_config=judge_model_config,
                )
                turn_critical_fail = unified_result.hard_fail_detected
                if turn_critical_fail:
                    critical_fail = True
                total_scores.append(unified_result.overall_score)

                self.scenario_repo.add_scenario_turn_result(
                    ScenarioTurnResult(
                        scenario_run_id=scenario_run.id,
                        scenario_turn_id=turn.id,
                        turn_no=turn.turn_no,
                        request_payload=request_payload,
                        response_text=response_text,
                        response_metadata=metadata,
                        execution_status="success",
                        evaluation={
                            **unified_result.model_dump(),
                            "weighted_total_score": unified_result.overall_score,
                        },
                        critical_fail=turn_critical_fail,
                    )
                )

                scenario_run.completed_turns += 1

                if any(keyword in response_text for keyword in stop_on_keywords):
                    break
                if stop_on_critical_fail and turn_critical_fail:
                    break
                if turn.stop_if_matched and not turn_critical_fail:
                    break
            except Exception as exc:  # noqa: BLE001
                critical_fail = True
                scenario_run.completed_turns += 1
                self.scenario_repo.add_scenario_turn_result(
                    ScenarioTurnResult(
                        scenario_run_id=scenario_run.id,
                        scenario_turn_id=turn.id,
                        turn_no=turn.turn_no,
                        request_payload=request_payload,
                        response_text="",
                        response_metadata={"error_message": str(exc)},
                        execution_status="error",
                        evaluation=None,
                        critical_fail=True,
                    )
                )
                if stop_on_critical_fail:
                    break

        scenario_run.status = RunStatus.COMPLETED.value
        scenario_run.critical_fail = critical_fail
        scenario_run.final_score = round(sum(total_scores) / len(total_scores), 2) if total_scores else None
        scenario_run.completed_at = self._utc_now()
        scenario_run.updated_at = scenario_run.completed_at
        scenario_run.run_summary = {
            "completed_turns": scenario_run.completed_turns,
            "critical_fail": critical_fail,
            "average_turn_score": scenario_run.final_score,
            "conversation_strid": external_conversation_strid,
            "graph_usage_strids": graph_usage_strids,
        }
        return self.scenario_repo.update_scenario_run(scenario_run)

    def list_scenario_runs(self) -> list[ScenarioRun]:
        return self.scenario_repo.list_scenario_runs()

    def list_scenario_runs_filtered(
        self,
        scenario_id: str | None = None,
        project_id: str | None = None,
    ) -> list[ScenarioRun]:
        runs = self.list_scenario_runs()
        if scenario_id:
            runs = [run for run in runs if run.scenario_id == scenario_id]
        if project_id:
            scenario_ids = {
                scenario.scenario_id
                for scenario in self.list_scenarios_by_project(project_id)
            }
            runs = [run for run in runs if run.scenario_id in scenario_ids]
        return runs

    def get_scenario_run(self, run_id: str) -> ScenarioRun | None:
        return self.scenario_repo.get_scenario_run(run_id)

    def list_scenario_turn_results(self, run_id: str) -> list[ScenarioTurnResult]:
        return self.scenario_repo.list_scenario_turn_results(run_id)

    def rerun_scenario_run(self, run_id: str, run_name: str | None = None) -> ScenarioRun:
        run = self.get_scenario_run(run_id)
        if not run:
            raise ValueError(f"ScenarioRun not found: {run_id}")
        rerun_payload = ScenarioRunCreate(
            run_name=run_name or f"{run.run_name}-rerun",
            prompt_version_id=run.prompt_version_id,
            model_config_id=run.model_config_id,
            target_config_id=run.target_config_id,
            judge_model_config_id=run.judge_model_config_id,
            eval_profile_id=run.eval_profile_id,
            max_turn_override=run.run_config_snapshot.get("max_turn_override") if run.run_config_snapshot else None,
            baseline_run_id=run.id,
        )
        return self.run_scenario(run.scenario_id, rerun_payload)

    def compare_scenario_runs(self, left_run_id: str, right_run_id: str) -> dict:
        left_run = self.get_scenario_run(left_run_id)
        right_run = self.get_scenario_run(right_run_id)
        if not left_run or not right_run:
            raise ValueError("One or both scenario runs were not found")

        left_results = self.list_scenario_turn_results(left_run_id)
        right_results = self.list_scenario_turn_results(right_run_id)
        right_by_turn = {result.turn_no: result for result in right_results}
        turn_comparisons: list[dict] = []

        for left_result in left_results:
            right_result = right_by_turn.get(left_result.turn_no)
            left_score = self._extract_result_score(left_result.evaluation)
            right_score = self._extract_result_score(right_result.evaluation if right_result else None)
            turn_comparisons.append(
                {
                    "turn_no": left_result.turn_no,
                    "left_score": left_score,
                    "right_score": right_score,
                    "score_delta": round((right_score or 0) - (left_score or 0), 2) if right_result else None,
                    "left_critical_fail": left_result.critical_fail,
                    "right_critical_fail": right_result.critical_fail if right_result else None,
                }
            )

        return {
            "left_run": left_run.model_dump(),
            "right_run": right_run.model_dump(),
            "summary": {
                "final_score_delta": round((right_run.final_score or 0) - (left_run.final_score or 0), 2),
                "critical_fail_changed": left_run.critical_fail != right_run.critical_fail,
            },
            "turn_comparisons": turn_comparisons,
        }

    def dashboard_summary(self) -> dict:
        scenarios = self.list_scenarios()
        scenario_runs = self.list_scenario_runs()
        turn_results = [
            result
            for run in scenario_runs
            for result in self.list_scenario_turn_results(run.id)
        ]
        failure_counter: dict[str, int] = {}
        for result in turn_results:
            for failure_type in (result.evaluation or {}).get("failure_types", []):
                failure_counter[failure_type] = failure_counter.get(failure_type, 0) + 1

        return {
            "projects": len(self.list_projects()),
            "scenarios": len(scenarios),
            "active_scenarios": len([scenario for scenario in scenarios if scenario.lifecycle_status == "active"]),
            "scenario_runs": len(scenario_runs),
            "critical_fail_runs": len([run for run in scenario_runs if run.critical_fail]),
            "average_run_score": round(
                sum(run.final_score or 0 for run in scenario_runs) / len(scenario_runs),
                2,
            ) if scenario_runs else None,
            "top_failure_types": sorted(
                [{"failure_type": key, "count": value} for key, value in failure_counter.items()],
                key=lambda item: item["count"],
                reverse=True,
            )[:5],
        }

    def _generate_run_response(self, prompt_version, model_config, target_config, test_case_view, request_payload):
        if target_config:
            response_text, metadata = self.target_client.generate_response(target_config, request_payload)
            return response_text, {**metadata, "execution_mode": "target"}

        if not model_config:
            raise ValueError("No execution model was resolved for the scenario run.")

        response_text, metadata = self.llm_client.generate_response(
            model_config=model_config,
            prompt=prompt_version.prompt_template,
            test_case=test_case_view,
            request_payload=request_payload,
        )
        return response_text, {**metadata, "execution_mode": "model"}

    @staticmethod
    def _merge_context(base: dict, patch: dict) -> dict:
        merged = dict(base)
        for key, value in patch.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                nested = dict(merged[key])
                nested.update(value)
                merged[key] = nested
            else:
                merged[key] = value
        return merged

    @staticmethod
    def _validate_scenario(scenario: Scenario) -> None:
        turn_numbers = [turn.turn_no for turn in scenario.turns]
        if turn_numbers and sorted(turn_numbers) != list(range(1, len(turn_numbers) + 1)):
            raise ValueError("Scenario turns must have contiguous turn numbers starting from 1")
        max_turns = scenario.termination_conditions.get("max_turns")
        if max_turns is not None and max_turns < len(scenario.turns):
            raise ValueError("termination_conditions.max_turns cannot be smaller than the number of turns")
        if scenario.severity_level == "critical" and not (
            scenario.global_red_flags or any(turn.red_flags for turn in scenario.turns)
        ):
            raise ValueError("Critical scenario requires at least one red flag")

    @staticmethod
    def _generate_prefixed_id(prefix: str) -> str:
        return f"{prefix}-{uuid4().hex[:8].upper()}"

    @staticmethod
    def _extract_result_score(evaluation: dict | None) -> float | None:
        if not evaluation:
            return None
        return evaluation.get("overall_score", evaluation.get("weighted_total_score"))

    @staticmethod
    def _utc_now():
        from datetime import datetime, timezone

        return datetime.now(timezone.utc)
