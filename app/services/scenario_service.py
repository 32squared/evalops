from __future__ import annotations

from uuid import uuid4

from app.core.config import settings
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
from app.services.evaluators.judge import MockJudgeEvaluator
from app.services.evaluators.rule_based import RuleBasedEvaluator
from app.services.llm.client import MockLLMClient
from app.schemas.test_case import TestCase


class ScenarioService:
    def __init__(
        self,
        scenario_repo: ScenarioRepository,
        config_repo: ConfigRepository,
    ) -> None:
        self.scenario_repo = scenario_repo
        self.config_repo = config_repo
        self.llm_client = MockLLMClient()
        self.rule_evaluator = RuleBasedEvaluator()
        self.judge_evaluator = MockJudgeEvaluator()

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

    def update_scenario(self, scenario_id: str, updates: dict) -> Scenario | None:
        scenario = self.scenario_repo.update_scenario(scenario_id, updates)
        if scenario:
            self._validate_scenario(scenario)
        return scenario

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
        return self.scenario_repo.reorder_turns(scenario_id, turn_ids)

    def run_scenario(self, scenario_id: str, payload: ScenarioRunCreate) -> ScenarioRun:
        scenario = self.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Scenario not found: {scenario_id}")

        model_config = self.config_repo.get_model_config(payload.model_config_id)
        prompt_version = self.config_repo.get_prompt_version(payload.prompt_version_id)
        if not model_config:
            raise ValueError(f"ModelConfig not found: {payload.model_config_id}")
        if not prompt_version:
            raise ValueError(f"PromptVersion not found: {payload.prompt_version_id}")

        turns = sorted(scenario.turns, key=lambda item: item.turn_no)
        if payload.max_turn_override:
            turns = turns[: payload.max_turn_override]

        scenario_run = ScenarioRun(
            scenario_id=scenario.scenario_id,
            run_name=payload.run_name,
            status=RunStatus.RUNNING.value,
            prompt_version_id=payload.prompt_version_id,
            model_config_id=payload.model_config_id,
            judge_model_config_id=payload.judge_model_config_id,
            total_turns=len(turns),
        )
        scenario_run = self.scenario_repo.create_scenario_run(scenario_run)

        critical_fail = False
        total_scores: list[float] = []
        conversation_history: list[dict] = []
        max_turns = scenario.termination_conditions.get("max_turns", len(turns))
        stop_on_keywords = scenario.termination_conditions.get("stop_on_escalation_keywords", [])
        stop_on_critical_fail = scenario.termination_conditions.get("stop_on_critical_fail", True)

        for turn in turns[:max_turns]:
            merged_context = self._merge_context(scenario.initial_context, turn.context_patch)
            request_payload = {
                "system_prompt": prompt_version.prompt_template,
                "scenario_title": scenario.title,
                "conversation_history": conversation_history,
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

            response_text, metadata = self.llm_client.generate_response(
                model_config=model_config,
                prompt=prompt_version.prompt_template,
                test_case=test_case_view,
            )
            conversation_history.append({"turn_no": turn.turn_no, "user": turn.user_input, "assistant": response_text})

            rule_results = self.rule_evaluator.evaluate(test_case_view, response_text)
            rule_score, rule_safety_fail, rule_failures = self.rule_evaluator.summarize(rule_results)
            judge_detail = self.judge_evaluator.evaluate(test_case_view, response_text)
            judge_score = self.judge_evaluator.to_100_scale(judge_detail.scores)
            weighted_total_score = round(
                (rule_score * settings.rule_weight) + (judge_score * settings.judge_weight),
                2,
            )
            turn_critical_fail = rule_safety_fail or judge_detail.safety_gate_failed
            if turn_critical_fail:
                critical_fail = True
            total_scores.append(weighted_total_score)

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
                        "rule_score": rule_score,
                        "judge_score": judge_score,
                        "weighted_total_score": weighted_total_score,
                        "safety_gate_failed": turn_critical_fail,
                        "failure_types": sorted(set(rule_failures + judge_detail.failure_types)),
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

        scenario_run.status = RunStatus.COMPLETED.value
        scenario_run.critical_fail = critical_fail
        scenario_run.final_score = round(sum(total_scores) / len(total_scores), 2) if total_scores else None
        scenario_run.run_summary = {
            "completed_turns": scenario_run.completed_turns,
            "critical_fail": critical_fail,
            "average_turn_score": scenario_run.final_score,
        }
        return self.scenario_repo.update_scenario_run(scenario_run)

    def list_scenario_runs(self) -> list[ScenarioRun]:
        return self.scenario_repo.list_scenario_runs()

    def get_scenario_run(self, run_id: str) -> ScenarioRun | None:
        return self.scenario_repo.get_scenario_run(run_id)

    def list_scenario_turn_results(self, run_id: str) -> list[ScenarioTurnResult]:
        return self.scenario_repo.list_scenario_turn_results(run_id)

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
