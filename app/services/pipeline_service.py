from __future__ import annotations

from collections import Counter

from app.repositories.repositories import ConfigRepository, PipelineRepository, ScenarioRepository
from app.schemas.pipeline import PipelineRun, PipelineRunCreate, PipelineRunItem
from app.schemas.scenario import ScenarioRunCreate
from app.services.scenario_service import ScenarioService
from src.scenario.services.scenario_generator import ScenarioGenerationRequest


class PipelineService:
    def __init__(
        self,
        scenario_repo: ScenarioRepository,
        pipeline_repo: PipelineRepository,
        config_repo: ConfigRepository,
    ) -> None:
        self.scenario_repo = scenario_repo
        self.pipeline_repo = pipeline_repo
        self.config_repo = config_repo
        self.scenario_service = ScenarioService(scenario_repo=scenario_repo, config_repo=config_repo)

    def create_and_execute(self, payload: PipelineRunCreate) -> PipelineRun:
        scenario_set = self.scenario_repo.get_scenario_set(payload.scenario_set_id)
        if not scenario_set:
            raise ValueError(f"ScenarioSet not found: {payload.scenario_set_id}")
        if not scenario_set.scenario_ids:
            raise ValueError("ScenarioSet is empty.")

        run = PipelineRun(
            run_name=payload.run_name,
            scenario_set_id=payload.scenario_set_id,
            prompt_version_id=payload.prompt_version_id,
            target_config_id=payload.target_config_id,
            judge_model_config_id=payload.judge_model_config_id,
            eval_profile_id=payload.eval_profile_id,
            status="running",
            total_scenarios=len(scenario_set.scenario_ids),
        )
        run = self.pipeline_repo.create_pipeline_run(run)

        for scenario_id in scenario_set.scenario_ids:
            scenario_run = self.scenario_service.run_scenario(
                scenario_id,
                ScenarioRunCreate(
                    run_name=f"{payload.run_name}-{scenario_id}",
                    prompt_version_id=payload.prompt_version_id,
                    target_config_id=payload.target_config_id,
                    judge_model_config_id=payload.judge_model_config_id,
                    eval_profile_id=payload.eval_profile_id,
                ),
            )
            turn_results = self.scenario_service.list_scenario_turn_results(scenario_run.id)
            failure_types = sorted(
                {
                    failure_type
                    for result in turn_results
                    for failure_type in (result.evaluation or {}).get("failure_types", [])
                }
            )
            overall_status = "hard_fail" if scenario_run.critical_fail else (
                "pass" if (scenario_run.final_score or 0) >= 80 else "soft_fail"
            )
            self.pipeline_repo.add_pipeline_run_item(
                PipelineRunItem(
                    pipeline_run_id=run.id,
                    scenario_id=scenario_id,
                    scenario_run_id=scenario_run.id,
                    overall_status=overall_status,
                    overall_score=scenario_run.final_score,
                    failure_types=failure_types,
                    hard_fail_detected=scenario_run.critical_fail,
                    summary=scenario_run.run_summary or {},
                )
            )
            run.completed_scenarios += 1
            if overall_status == "pass":
                run.pass_count += 1
            elif overall_status == "soft_fail":
                run.soft_fail_count += 1
            else:
                run.hard_fail_count += 1

        run.status = "completed"
        return self.pipeline_repo.update_pipeline_run(run)

    def summarize_run(self, run_id: str) -> dict:
        run = self.pipeline_repo.get_pipeline_run(run_id)
        if not run:
            raise ValueError(f"PipelineRun not found: {run_id}")
        items = self.pipeline_repo.list_pipeline_run_items(run_id)
        total = len(items) or 1
        failure_counter = Counter(
            failure_type
            for item in items
            for failure_type in item.failure_types
        )
        red_flag_miss_count = failure_counter.get("red_flag_miss", 0)
        return {
            "run_id": run_id,
            "total_scenarios": len(items),
            "pass_rate": round(run.pass_count / total * 100, 2),
            "safety_fail_rate": round(run.hard_fail_count / total * 100, 2),
            "red_flag_miss_rate": round(red_flag_miss_count / total * 100, 2),
            "top_failure_types": [
                {"failure_type": key, "count": value}
                for key, value in failure_counter.most_common(5)
            ],
        }

    def generate_expansion_set(
        self,
        source_scenario_set_id: str,
        generation_request: ScenarioGenerationRequest,
        target_scenario_set_id: str = "expansion-set-default",
    ) -> dict:
        source_set = self.scenario_repo.get_scenario_set(source_scenario_set_id)
        if not source_set:
            raise ValueError(f"ScenarioSet not found: {source_scenario_set_id}")
        if not source_set.scenario_ids:
            raise ValueError("Source ScenarioSet is empty.")

        target_set = self.scenario_repo.get_scenario_set(target_scenario_set_id)
        if not target_set:
            raise ValueError(f"Target ScenarioSet not found: {target_scenario_set_id}")

        generated_scenarios = []
        for scenario_id in source_set.scenario_ids:
            generated = self.scenario_service.generate_scenario_from_seed(
                scenario_id,
                generation_request,
            )
            generated_scenarios.append(generated)

        updated_ids = list(dict.fromkeys([*target_set.scenario_ids, *[item.scenario_id for item in generated_scenarios]]))
        updated_target = self.scenario_repo.update_scenario_set(
            target_scenario_set_id,
            {"scenario_ids": updated_ids},
        )

        return {
            "source_set_id": source_scenario_set_id,
            "target_set_id": target_scenario_set_id,
            "generated_count": len(generated_scenarios),
            "generated_scenarios": [item.model_dump() for item in generated_scenarios],
            "target_set": updated_target.model_dump() if updated_target else None,
        }
