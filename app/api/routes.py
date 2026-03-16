from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.init_db import init_db
from app.db.seed_data import DEFAULT_MODEL_CONFIGS, DEFAULT_PROMPT_VERSIONS
from app.db.session import SessionLocal, get_db
from app.repositories.repositories import (
    SQLAlchemyConfigRepository,
    SQLAlchemyRunRepository,
    SQLAlchemyScenarioRepository,
    SQLAlchemyTestCaseRepository,
)
from app.schemas.scenario import (
    Project,
    ProjectCreate,
    ProjectUpdate,
    Scenario,
    ScenarioCreate,
    ScenarioRunCreate,
    ScenarioTurn,
    ScenarioTurnCreate,
    ScenarioTurnUpdate,
    ScenarioUpdate,
)
from app.schemas.test_case import (
    ModelConfig,
    ModelConfigCreate,
    ModelConfigUpdate,
    PromptVersion,
    PromptVersionCreate,
    PromptVersionUpdate,
    TestCase,
    TestCaseCreate,
    TestRunCreate,
)
from app.services.report_service import ReportService
from app.services.run_service import RunService
from app.services.scenario_service import ScenarioService

router = APIRouter(prefix="/api/v1")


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


def seed_default_configs() -> None:
    with SessionLocal() as db:
        config_repo = SQLAlchemyConfigRepository(db)
        for prompt in DEFAULT_PROMPT_VERSIONS:
            config_repo.upsert_prompt_version(prompt)
        for model in DEFAULT_MODEL_CONFIGS:
            config_repo.upsert_model_config(model)


@router.on_event("startup")
def seed_sample_cases_on_startup() -> None:
    init_db()
    seed_default_configs()
    seed_sample_cases()


def get_case_repo(db: Session = Depends(get_db)) -> SQLAlchemyTestCaseRepository:
    return SQLAlchemyTestCaseRepository(db)


def get_run_repo(db: Session = Depends(get_db)) -> SQLAlchemyRunRepository:
    return SQLAlchemyRunRepository(db)


def get_config_repo(db: Session = Depends(get_db)) -> SQLAlchemyConfigRepository:
    return SQLAlchemyConfigRepository(db)


def get_scenario_repo(db: Session = Depends(get_db)) -> SQLAlchemyScenarioRepository:
    return SQLAlchemyScenarioRepository(db)


def get_run_service(
    case_repo: SQLAlchemyTestCaseRepository = Depends(get_case_repo),
    run_repo: SQLAlchemyRunRepository = Depends(get_run_repo),
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> RunService:
    return RunService(case_repo=case_repo, run_repo=run_repo, config_repo=config_repo)


def get_report_service(
    run_repo: SQLAlchemyRunRepository = Depends(get_run_repo),
) -> ReportService:
    return ReportService(run_repo=run_repo)


def get_scenario_service(
    scenario_repo: SQLAlchemyScenarioRepository = Depends(get_scenario_repo),
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ScenarioService:
    return ScenarioService(scenario_repo=scenario_repo, config_repo=config_repo)


@router.post("/test-cases", response_model=TestCase)
def create_test_case(
    payload: TestCaseCreate,
    case_repo: SQLAlchemyTestCaseRepository = Depends(get_case_repo),
) -> TestCase:
    test_case = TestCase(**payload.model_dump())
    return case_repo.upsert(test_case)


@router.get("/test-cases", response_model=list[TestCase])
def list_test_cases(
    case_repo: SQLAlchemyTestCaseRepository = Depends(get_case_repo),
) -> list[TestCase]:
    return case_repo.list()


@router.get("/test-cases/{case_id}", response_model=TestCase)
def get_test_case(
    case_id: str,
    case_repo: SQLAlchemyTestCaseRepository = Depends(get_case_repo),
) -> TestCase:
    item = case_repo.get(case_id)
    if not item:
        raise HTTPException(status_code=404, detail="Test case not found")
    return item


@router.get("/scenarios", response_model=list[Scenario])
def list_scenarios(
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> list[Scenario]:
    return scenario_service.list_scenarios()


@router.get("/projects", response_model=list[Project])
def list_projects(
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> list[Project]:
    return scenario_service.list_projects()


@router.post("/projects", response_model=Project)
def create_project(
    payload: ProjectCreate,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Project:
    return scenario_service.create_project(payload)


@router.get("/projects/{project_id}", response_model=Project)
def get_project(
    project_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Project:
    item = scenario_service.get_project(project_id)
    if not item:
        raise HTTPException(status_code=404, detail="Project not found")
    return item


@router.put("/projects/{project_id}", response_model=Project)
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Project:
    item = scenario_service.update_project(project_id, payload.model_dump(exclude_unset=True))
    if not item:
        raise HTTPException(status_code=404, detail="Project not found")
    return item


@router.delete("/projects/{project_id}", response_model=Project)
def delete_project(
    project_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Project:
    item = scenario_service.delete_project(project_id)
    if not item:
        raise HTTPException(status_code=404, detail="Project not found")
    return item


@router.get("/projects/{project_id}/scenarios", response_model=list[Scenario])
def list_project_scenarios(
    project_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> list[Scenario]:
    return scenario_service.list_scenarios_by_project(project_id)


@router.post("/projects/{project_id}/scenarios", response_model=Scenario)
def create_scenario(
    project_id: str,
    payload: ScenarioCreate,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Scenario:
    try:
        return scenario_service.create_scenario(project_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/scenarios/{scenario_id}", response_model=Scenario)
def get_scenario(
    scenario_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Scenario:
    item = scenario_service.get_scenario(scenario_id)
    if not item:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return item


@router.put("/scenarios/{scenario_id}", response_model=Scenario)
def update_scenario(
    scenario_id: str,
    payload: ScenarioUpdate,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Scenario:
    try:
        item = scenario_service.update_scenario(scenario_id, payload.model_dump(exclude_unset=True))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not item:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return item


@router.delete("/scenarios/{scenario_id}", response_model=Scenario)
def delete_scenario(
    scenario_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Scenario:
    item = scenario_service.delete_scenario(scenario_id)
    if not item:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return item


@router.post("/scenarios/{scenario_id}/turns", response_model=ScenarioTurn)
def add_scenario_turn(
    scenario_id: str,
    payload: ScenarioTurnCreate,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> ScenarioTurn:
    try:
        return scenario_service.add_turn(scenario_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/scenario-turns/{turn_id}", response_model=ScenarioTurn)
def update_scenario_turn(
    turn_id: str,
    payload: ScenarioTurnUpdate,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> ScenarioTurn:
    item = scenario_service.update_turn(turn_id, payload.model_dump(exclude_unset=True))
    if not item:
        raise HTTPException(status_code=404, detail="ScenarioTurn not found")
    return item


@router.delete("/scenario-turns/{turn_id}")
def delete_scenario_turn(
    turn_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> dict:
    deleted = scenario_service.delete_turn(turn_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="ScenarioTurn not found")
    return {"deleted": True}


@router.post("/scenario-turns/{turn_id}/duplicate", response_model=ScenarioTurn)
def duplicate_scenario_turn(
    turn_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> ScenarioTurn:
    item = scenario_service.duplicate_turn(turn_id)
    if not item:
        raise HTTPException(status_code=404, detail="ScenarioTurn not found")
    return item


@router.post("/scenarios/{scenario_id}/reorder-turns")
def reorder_scenario_turns(
    scenario_id: str,
    payload: dict,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> list[ScenarioTurn]:
    return scenario_service.reorder_turns(scenario_id, payload.get("turn_ids", []))


@router.post("/scenarios/{scenario_id}/run")
def run_scenario(
    scenario_id: str,
    payload: ScenarioRunCreate,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> dict:
    try:
        run = scenario_service.run_scenario(scenario_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"run": run, "results": scenario_service.list_scenario_turn_results(run.id)}


@router.get("/scenario-runs")
def list_scenario_runs(
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> list[dict]:
    runs = scenario_service.list_scenario_runs()
    return [{"run": run, "results_count": len(scenario_service.list_scenario_turn_results(run.id))} for run in runs]


@router.get("/scenario-runs/{run_id}")
def get_scenario_run(
    run_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> dict:
    run = scenario_service.get_scenario_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="ScenarioRun not found")
    return {"run": run, "results": scenario_service.list_scenario_turn_results(run.id)}


@router.get("/scenario-runs/{run_id}/results")
def list_scenario_run_results(
    run_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> list[dict]:
    return [item.model_dump() for item in scenario_service.list_scenario_turn_results(run_id)]


@router.post("/test-runs")
def create_test_run(
    payload: TestRunCreate,
    run_service: RunService = Depends(get_run_service),
    report_service: ReportService = Depends(get_report_service),
) -> dict:
    try:
        run = run_service.create_and_execute(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"run": run, "summary": report_service.summarize_run(run.id)}


@router.get("/test-runs/{run_id}")
def get_test_run(
    run_id: str,
    run_repo: SQLAlchemyRunRepository = Depends(get_run_repo),
    report_service: ReportService = Depends(get_report_service),
) -> dict:
    run = run_repo.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"run": run, "summary": report_service.summarize_run(run_id)}


@router.get("/test-runs")
def list_test_runs(
    run_repo: SQLAlchemyRunRepository = Depends(get_run_repo),
    report_service: ReportService = Depends(get_report_service),
) -> list[dict]:
    runs = run_repo.list_runs()
    return [{"run": run, "summary": report_service.summarize_run(run.id)} for run in runs]


@router.get("/test-runs/{run_id}/results")
def list_run_results(
    run_id: str,
    run_repo: SQLAlchemyRunRepository = Depends(get_run_repo),
) -> list[dict]:
    return [item.model_dump() for item in run_repo.list_results(run_id)]


@router.get("/reports/export")
def export_results(
    run_id: str,
    run_repo: SQLAlchemyRunRepository = Depends(get_run_repo),
) -> dict:
    return {
        "format": "json",
        "data": [item.model_dump() for item in run_repo.list_results(run_id)],
    }


@router.get("/prompt-versions", response_model=list[PromptVersion])
def list_prompt_versions(
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> list[PromptVersion]:
    return config_repo.list_prompt_versions()


@router.get("/prompt-versions/{prompt_version_id}", response_model=PromptVersion)
def get_prompt_version(
    prompt_version_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> PromptVersion:
    item = config_repo.get_prompt_version(prompt_version_id)
    if not item:
        raise HTTPException(status_code=404, detail="PromptVersion not found")
    return item


@router.post("/prompt-versions", response_model=PromptVersion)
def create_prompt_version(
    payload: PromptVersionCreate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> PromptVersion:
    return config_repo.upsert_prompt_version(PromptVersion(**payload.model_dump()))


@router.put("/prompt-versions/{prompt_version_id}", response_model=PromptVersion)
def update_prompt_version(
    prompt_version_id: str,
    payload: PromptVersionUpdate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> PromptVersion:
    item = config_repo.update_prompt_version(
        prompt_version_id,
        payload.model_dump(exclude_unset=True),
    )
    if not item:
        raise HTTPException(status_code=404, detail="PromptVersion not found")
    return item


@router.post("/prompt-versions/{prompt_version_id}/activate", response_model=PromptVersion)
def activate_prompt_version(
    prompt_version_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> PromptVersion:
    item = config_repo.activate_prompt_version(prompt_version_id)
    if not item:
        raise HTTPException(status_code=404, detail="PromptVersion not found")
    return item


@router.delete("/prompt-versions/{prompt_version_id}", response_model=PromptVersion)
def soft_delete_prompt_version(
    prompt_version_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> PromptVersion:
    item = config_repo.soft_delete_prompt_version(prompt_version_id)
    if not item:
        raise HTTPException(status_code=404, detail="PromptVersion not found")
    return item


@router.get("/model-configs", response_model=list[ModelConfig])
def list_model_configs(
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> list[ModelConfig]:
    return config_repo.list_model_configs()


@router.get("/model-configs/{model_config_id}", response_model=ModelConfig)
def get_model_config(
    model_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    item = config_repo.get_model_config(model_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return item


@router.post("/model-configs", response_model=ModelConfig)
def create_model_config(
    payload: ModelConfigCreate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    return config_repo.upsert_model_config(ModelConfig(**payload.model_dump()))


@router.put("/model-configs/{model_config_id}", response_model=ModelConfig)
def update_model_config(
    model_config_id: str,
    payload: ModelConfigUpdate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    item = config_repo.update_model_config(
        model_config_id,
        payload.model_dump(exclude_unset=True),
    )
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return item


@router.post("/model-configs/{model_config_id}/activate", response_model=ModelConfig)
def activate_model_config(
    model_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    item = config_repo.activate_model_config(model_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return item


@router.delete("/model-configs/{model_config_id}", response_model=ModelConfig)
def soft_delete_model_config(
    model_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    item = config_repo.soft_delete_model_config(model_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return item
