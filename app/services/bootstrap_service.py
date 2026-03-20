from __future__ import annotations

import json
from pathlib import Path

from app.db.init_db import init_db
from app.db.seed_data import (
    DEFAULT_EVALUATION_PROFILES,
    DEFAULT_MODEL_CONFIGS,
    DEFAULT_PROMPT_VERSIONS,
    DEFAULT_SCENARIO_SETS,
    DEFAULT_TARGET_ENDPOINT_CONFIGS,
)
from app.db.session import SessionLocal
from app.repositories.repositories import (
    SQLAlchemyConfigRepository,
    SQLAlchemyScenarioRepository,
    SQLAlchemyTestCaseRepository,
)
from app.schemas.pipeline import EvaluationProfile
from app.schemas.scenario import Project, Scenario
from app.schemas.test_case import TestCase


def build_scenario_set_buckets(scenarios: list[Scenario]) -> dict[str, list[str]]:
    if not scenarios:
        return {item.scenario_set_id: [] for item in DEFAULT_SCENARIO_SETS}

    ordered = sorted(scenarios, key=lambda item: (str(item.severity_level), item.title))
    total = len(ordered)
    quarter = max(1, total // 4)

    explicit_seed = [item.scenario_id for item in ordered if item.source_type == "seed"]
    explicit_generated = [item.scenario_id for item in ordered if item.source_type == "generated"]

    seed_ids = explicit_seed or [item.scenario_id for item in ordered[:quarter]]
    expansion_ids = explicit_generated or [
        item.scenario_id
        for item in ordered
        if item.scenario_id not in seed_ids[: max(1, len(seed_ids) // 2)]
    ]
    regression_ids = [
        item.scenario_id
        for item in ordered
        if "regression" in item.tags or item.source_type in {"seed", "generated"}
    ] or [item.scenario_id for item in ordered[: max(quarter * 2, quarter + 1)]]
    challenger_ids = [
        item.scenario_id
        for item in ordered
        if item.severity_level in {"high", "critical"}
        or "challenger" in item.tags
        or "edge-case" in item.tags
        or "red_flag" in item.tags
        or "응급" in item.category
        or "레드플래그" in " ".join(item.tags)
    ] or [item.scenario_id for item in ordered[-quarter:]]

    return {
        "seed-set-default": seed_ids,
        "expansion-set-default": expansion_ids,
        "regression-set-default": regression_ids,
        "challenger-set-default": challenger_ids,
    }


def seed_sample_cases() -> None:
    sample_path = Path("data/samples/test_cases.ko.json")
    if not sample_path.exists():
        return
    with SessionLocal() as db:
        case_repo = SQLAlchemyTestCaseRepository(db)
        if case_repo.list():
            return
        raw_items = json.loads(sample_path.read_text(encoding="utf-8"))
        for raw in raw_items:
            case_repo.upsert(TestCase(**raw))


def seed_sample_scenarios() -> None:
    sample_path = Path("data/samples/scenarios.ko.json")
    if not sample_path.exists():
        return

    with SessionLocal() as db:
        scenario_repo = SQLAlchemyScenarioRepository(db)
        if scenario_repo.list_scenarios():
            return

        raw_items = json.loads(sample_path.read_text(encoding="utf-8"))
        project_ids = sorted({raw.get("project_id") for raw in raw_items if raw.get("project_id")})

        for project_id in project_ids:
            existing_project = scenario_repo.get_project(project_id)
            if existing_project:
                continue
            scenario_repo.create_project(
                Project(
                    project_id=project_id,
                    name=f"Seeded Project {project_id}",
                    description="Auto-seeded project for sample scenarios",
                    domain_pack="wellness_ko",
                    tags=["seeded", "scenario"],
                )
            )

        for raw in raw_items:
            scenario_repo.create_scenario(Scenario(**raw))


def load_evaluation_profiles_from_disk() -> list[EvaluationProfile]:
    profile_dir = Path("data/eval_profiles")
    if not profile_dir.exists():
        return DEFAULT_EVALUATION_PROFILES
    items: list[EvaluationProfile] = []
    for path in sorted(profile_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        items.append(EvaluationProfile(**raw))
    return items or DEFAULT_EVALUATION_PROFILES


def seed_default_configs() -> None:
    with SessionLocal() as db:
        config_repo = SQLAlchemyConfigRepository(db)
        scenario_repo = SQLAlchemyScenarioRepository(db)
        scenarios = scenario_repo.list_scenarios()
        scenario_ids = [item.scenario_id for item in scenarios]
        set_buckets = build_scenario_set_buckets(scenarios)

        for prompt in DEFAULT_PROMPT_VERSIONS:
            config_repo.upsert_prompt_version(prompt)
        for model in DEFAULT_MODEL_CONFIGS:
            config_repo.upsert_model_config(model)
        for target in DEFAULT_TARGET_ENDPOINT_CONFIGS:
            config_repo.upsert_target_config(target)
        for profile in load_evaluation_profiles_from_disk():
            config_repo.upsert_evaluation_profile(profile)
        for scenario_set in DEFAULT_SCENARIO_SETS:
            existing = scenario_repo.get_scenario_set(scenario_set.scenario_set_id)
            seeded_set = scenario_set.model_copy(
                update={
                    "scenario_ids": set_buckets.get(scenario_set.scenario_set_id, scenario_ids)
                    if not scenario_set.scenario_ids
                    else scenario_set.scenario_ids
                }
            )
            if not existing:
                scenario_repo.create_scenario_set(seeded_set)
            elif not existing.scenario_ids and scenario_ids:
                scenario_repo.update_scenario_set(
                    existing.scenario_set_id,
                    {"scenario_ids": set_buckets.get(existing.scenario_set_id, scenario_ids)},
                )


def run_startup_bootstrap() -> None:
    init_db()
    seed_sample_scenarios()
    seed_default_configs()
    seed_sample_cases()
