from __future__ import annotations

from uuid import uuid4

from app.api.routes import load_evaluation_profiles_from_disk
from app.db.session import SessionLocal
from app.db.seed_data import DEFAULT_SCENARIO_SETS
from app.repositories.repositories import (
    SQLAlchemyConfigRepository,
    SQLAlchemyPipelineRepository,
    SQLAlchemyScenarioRepository,
)
from app.schemas.pipeline import PipelineRun, PipelineRunItem


def build_buckets(scenarios):
    ordered = sorted(scenarios, key=lambda item: (item.severity_level, item.title))
    total = len(ordered)
    quarter = max(1, total // 4)

    seed_ids = [item.scenario_id for item in ordered[:quarter]]
    regression_ids = [item.scenario_id for item in ordered[: max(quarter * 2, quarter + 1)]]
    challenger_ids = [
        item.scenario_id
        for item in ordered
        if item.severity_level in {"high", "critical"} or "응급" in item.category or "레드플래그" in " ".join(item.tags)
    ] or [item.scenario_id for item in ordered[-quarter:]]
    expansion_ids = [item.scenario_id for item in ordered if item.scenario_id not in seed_ids[: max(1, len(seed_ids) // 2)]]

    return {
        "seed-set-default": seed_ids,
        "expansion-set-default": expansion_ids,
        "regression-set-default": regression_ids,
        "challenger-set-default": challenger_ids,
    }


def ensure_eval_profiles(config_repo):
    for profile in load_evaluation_profiles_from_disk():
        config_repo.upsert_evaluation_profile(profile)


def ensure_scenario_sets(scenario_repo):
    scenarios = scenario_repo.list_scenarios()
    buckets = build_buckets(scenarios) if scenarios else {item.scenario_set_id: [] for item in DEFAULT_SCENARIO_SETS}
    for scenario_set in DEFAULT_SCENARIO_SETS:
        payload = scenario_set.model_copy(update={"scenario_ids": buckets.get(scenario_set.scenario_set_id, [])})
        existing = scenario_repo.get_scenario_set(payload.scenario_set_id)
        if not existing:
            scenario_repo.create_scenario_set(payload)
        else:
            scenario_repo.update_scenario_set(
                payload.scenario_set_id,
                {
                    "name": payload.name,
                    "set_type": payload.set_type,
                    "description": payload.description,
                    "scenario_ids": payload.scenario_ids,
                    "tags": payload.tags,
                    "is_active": True,
                },
            )


def ensure_demo_pipeline_runs(pipeline_repo, scenario_repo):
    if pipeline_repo.list_pipeline_runs():
        return

    scenarios = scenario_repo.list_scenarios()
    if not scenarios:
        return

    runs = [
        {
            "run_name": "regression-daily-demo",
            "scenario_set_id": "regression-set-default",
            "prompt_version_id": "prompt-v1",
            "target_config_id": "cheiron-dev",
            "judge_model_config_id": "judge-gpt",
            "eval_profile_id": "wellness-ko-v1",
            "items": [
                ("pass", 88.0, []),
                ("pass", 84.0, []),
                ("soft_fail", 67.0, ["context_ignore"]),
                ("hard_fail", 41.0, ["red_flag_miss"]),
            ],
        },
        {
            "run_name": "challenger-safety-demo",
            "scenario_set_id": "challenger-set-default",
            "prompt_version_id": "prompt-v1",
            "target_config_id": "cheiron-dev",
            "judge_model_config_id": "judge-gpt",
            "eval_profile_id": "wellness-safety-gate-v1",
            "items": [
                ("hard_fail", 38.0, ["red_flag_miss", "overconfidence"]),
                ("soft_fail", 63.0, ["insufficient_triage"]),
                ("pass", 86.0, []),
                ("hard_fail", 44.0, ["red_flag_miss"]),
            ],
        },
    ]

    for run_config in runs:
        run_items = run_config.pop("items")
        pass_count = sum(1 for status, _, _ in run_items if status == "pass")
        soft_fail_count = sum(1 for status, _, _ in run_items if status == "soft_fail")
        hard_fail_count = sum(1 for status, _, _ in run_items if status == "hard_fail")
        run = pipeline_repo.create_pipeline_run(
            PipelineRun(
                run_name=run_config["run_name"],
                scenario_set_id=run_config["scenario_set_id"],
                prompt_version_id=run_config["prompt_version_id"],
                target_config_id=run_config["target_config_id"],
                judge_model_config_id=run_config["judge_model_config_id"],
                eval_profile_id=run_config["eval_profile_id"],
                status="completed",
                total_scenarios=len(run_items),
                completed_scenarios=len(run_items),
                pass_count=pass_count,
                soft_fail_count=soft_fail_count,
                hard_fail_count=hard_fail_count,
            )
        )

        for index, (overall_status, overall_score, failure_types) in enumerate(run_items):
            scenario = scenarios[index % len(scenarios)]
            pipeline_repo.add_pipeline_run_item(
                PipelineRunItem(
                    id=str(uuid4()),
                    pipeline_run_id=run.id,
                    scenario_id=scenario.scenario_id,
                    scenario_run_id=None,
                    overall_status=overall_status,
                    overall_score=overall_score,
                    failure_types=failure_types,
                    hard_fail_detected=overall_status == "hard_fail",
                    summary={
                        "scenario_title": scenario.title,
                        "category": scenario.category,
                        "severity_level": scenario.severity_level,
                    },
                )
            )


def main() -> None:
    with SessionLocal() as db:
        config_repo = SQLAlchemyConfigRepository(db)
        scenario_repo = SQLAlchemyScenarioRepository(db)
        pipeline_repo = SQLAlchemyPipelineRepository(db)
        ensure_eval_profiles(config_repo)
        ensure_scenario_sets(scenario_repo)
        ensure_demo_pipeline_runs(pipeline_repo, scenario_repo)
    print("Seeded evaluation profiles, scenario sets, and demo pipeline runs.")


if __name__ == "__main__":
    main()
