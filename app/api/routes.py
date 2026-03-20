from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.repositories import (
    SQLAlchemyConfigRepository,
    SQLAlchemyPipelineRepository,
    SQLAlchemyRunRepository,
    SQLAlchemyScenarioRepository,
    SQLAlchemyTestCaseRepository,
)
from app.schemas.pipeline import (
    EvaluationProfile,
    EvaluationProfileCreate,
    EvaluationProfileUpdate,
    PipelineRunCreate,
    ScenarioSet,
    ScenarioSetCreate,
    ScenarioSetUpdate,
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
from app.schemas.ui import (
    HomeOverviewResponse,
    RunDetailResponse,
    ScenarioCatalogDetailResponse,
    ScenarioCatalogResponse,
)
from app.schemas.test_case import (
    ModelConnectionTestResponse,
    ModelConfig,
    ModelConfigCreate,
    ModelConfigUpdate,
    PromptVersion,
    PromptVersionCreate,
    PromptVersionUpdate,
    TargetConnectionTestResponse,
    TargetEndpointConfig,
    TargetEndpointConfigCreate,
    TargetEndpointConfigUpdate,
    TestCase,
    TestCaseCreate,
    TestRunCreate,
)
from app.services import bootstrap_service
from app.services.llm.client import LLMClient
from app.services.report_service import ReportService
from app.services.run_service import RunService
from app.services.scenario_service import ScenarioService
from app.services.pipeline_service import PipelineService
from app.services.ui_view_service import UIViewService
from app.services.targets.client import TargetEndpointClient
from src.scenario.services.scenario_generator import ScenarioGenerationRequest

router = APIRouter(prefix="/api/v1")


def build_scenario_set_buckets(scenarios: list[Scenario]) -> dict[str, list[str]]:
    return bootstrap_service.build_scenario_set_buckets(scenarios)
    _compat_unused = (False

        or "응급" in item.category
        or "레드플래그" in " ".join(item.tags)
    )


def seed_sample_cases() -> None:
    bootstrap_service.seed_sample_cases()


def seed_sample_scenarios() -> None:
    bootstrap_service.seed_sample_scenarios()


def load_evaluation_profiles_from_disk() -> list[EvaluationProfile]:
    return bootstrap_service.load_evaluation_profiles_from_disk()


def seed_default_configs() -> None:
    bootstrap_service.seed_default_configs()


@router.on_event("startup")
def seed_sample_cases_on_startup() -> None:
    bootstrap_service.run_startup_bootstrap()


def get_case_repo(db: Session = Depends(get_db)) -> SQLAlchemyTestCaseRepository:
    return SQLAlchemyTestCaseRepository(db)


def get_run_repo(db: Session = Depends(get_db)) -> SQLAlchemyRunRepository:
    return SQLAlchemyRunRepository(db)


def get_config_repo(db: Session = Depends(get_db)) -> SQLAlchemyConfigRepository:
    return SQLAlchemyConfigRepository(db)


def get_scenario_repo(db: Session = Depends(get_db)) -> SQLAlchemyScenarioRepository:
    return SQLAlchemyScenarioRepository(db)


def get_pipeline_repo(db: Session = Depends(get_db)) -> SQLAlchemyPipelineRepository:
    return SQLAlchemyPipelineRepository(db)


def get_run_service(
    case_repo: SQLAlchemyTestCaseRepository = Depends(get_case_repo),
    run_repo: SQLAlchemyRunRepository = Depends(get_run_repo),
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> RunService:
    return RunService(case_repo=case_repo, run_repo=run_repo, config_repo=config_repo)


def get_report_service(
    run_repo: SQLAlchemyRunRepository = Depends(get_run_repo),
    case_repo: SQLAlchemyTestCaseRepository = Depends(get_case_repo),
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ReportService:
    return ReportService(run_repo=run_repo, case_repo=case_repo, config_repo=config_repo)


def get_scenario_service(
    scenario_repo: SQLAlchemyScenarioRepository = Depends(get_scenario_repo),
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ScenarioService:
    return ScenarioService(scenario_repo=scenario_repo, config_repo=config_repo)


def get_pipeline_service(
    scenario_repo: SQLAlchemyScenarioRepository = Depends(get_scenario_repo),
    pipeline_repo: SQLAlchemyPipelineRepository = Depends(get_pipeline_repo),
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> PipelineService:
    return PipelineService(scenario_repo=scenario_repo, pipeline_repo=pipeline_repo, config_repo=config_repo)


def get_ui_view_service(
    scenario_repo: SQLAlchemyScenarioRepository = Depends(get_scenario_repo),
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> UIViewService:
    return UIViewService(scenario_repo=scenario_repo, config_repo=config_repo)


def sanitize_model_config(item: ModelConfig) -> ModelConfig:
    extra_config = dict(item.extra_config or {})
    if extra_config.get("api_key"):
        extra_config["api_key"] = "********"
    headers = extra_config.get("headers")
    if isinstance(headers, dict):
        sanitized_headers = dict(headers)
        for key in list(sanitized_headers.keys()):
            if key.lower() == "authorization":
                sanitized_headers[key] = "********"
        extra_config["headers"] = sanitized_headers
    return item.model_copy(update={"extra_config": extra_config})


def sanitize_target_config(item: TargetEndpointConfig) -> TargetEndpointConfig:
    extra_config = dict(item.extra_config or {})
    if extra_config.get("api_key"):
        extra_config["api_key"] = "********"
    headers = extra_config.get("headers")
    if isinstance(headers, dict):
        sanitized_headers = dict(headers)
        for key in list(sanitized_headers.keys()):
            if key.lower() == "authorization":
                sanitized_headers[key] = "********"
        extra_config["headers"] = sanitized_headers
    return item.model_copy(update={"extra_config": extra_config})


def validate_prompt_version_links(payload: dict, config_repo: SQLAlchemyConfigRepository) -> None:
    default_model_config_id = payload.get("default_model_config_id")
    if default_model_config_id:
        model = config_repo.get_model_config(default_model_config_id)
        if not model or not model.is_active:
            raise HTTPException(status_code=400, detail=f"Default model config not found: {default_model_config_id}")
        if model.is_judge_model:
            raise HTTPException(status_code=400, detail="Default model config must not be a judge model")

    default_judge_model_config_id = payload.get("default_judge_model_config_id")
    if default_judge_model_config_id:
        judge_model = config_repo.get_model_config(default_judge_model_config_id)
        if not judge_model or not judge_model.is_active:
            raise HTTPException(
                status_code=400,
                detail=f"Default judge model config not found: {default_judge_model_config_id}",
            )
        if not judge_model.is_judge_model:
            raise HTTPException(status_code=400, detail="Default judge model config must be a judge model")

    default_target_config_id = payload.get("default_target_config_id")
    if default_target_config_id:
        target = config_repo.get_target_config(default_target_config_id)
        if not target or not target.is_active:
            raise HTTPException(status_code=400, detail=f"Default target config not found: {default_target_config_id}")

    default_eval_profile_id = payload.get("default_eval_profile_id")
    if default_eval_profile_id:
        eval_profile = config_repo.get_evaluation_profile(default_eval_profile_id)
        if not eval_profile or not eval_profile.is_active:
            raise HTTPException(status_code=400, detail=f"Default evaluation profile not found: {default_eval_profile_id}")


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


@router.get("/scenario-sets", response_model=list[ScenarioSet])
def list_scenario_sets(
    scenario_repo: SQLAlchemyScenarioRepository = Depends(get_scenario_repo),
) -> list[ScenarioSet]:
    return scenario_repo.list_scenario_sets()


@router.get("/scenario-sets/{scenario_set_id}", response_model=ScenarioSet)
def get_scenario_set(
    scenario_set_id: str,
    scenario_repo: SQLAlchemyScenarioRepository = Depends(get_scenario_repo),
) -> ScenarioSet:
    item = scenario_repo.get_scenario_set(scenario_set_id)
    if not item:
        raise HTTPException(status_code=404, detail="ScenarioSet not found")
    return item


@router.post("/scenario-sets/{scenario_set_id}/expand")
def expand_scenario_set(
    scenario_set_id: str,
    payload: ScenarioGenerationRequest,
    target_scenario_set_id: str = Query(default="expansion-set-default"),
    pipeline_service: PipelineService = Depends(get_pipeline_service),
) -> dict:
    try:
        return pipeline_service.generate_expansion_set(
            source_scenario_set_id=scenario_set_id,
            generation_request=payload,
            target_scenario_set_id=target_scenario_set_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/scenario-sets", response_model=ScenarioSet)
def create_scenario_set(
    payload: ScenarioSetCreate,
    scenario_repo: SQLAlchemyScenarioRepository = Depends(get_scenario_repo),
) -> ScenarioSet:
    return scenario_repo.create_scenario_set(ScenarioSet(**payload.model_dump()))


@router.put("/scenario-sets/{scenario_set_id}", response_model=ScenarioSet)
def update_scenario_set(
    scenario_set_id: str,
    payload: ScenarioSetUpdate,
    scenario_repo: SQLAlchemyScenarioRepository = Depends(get_scenario_repo),
) -> ScenarioSet:
    item = scenario_repo.update_scenario_set(scenario_set_id, payload.model_dump(exclude_unset=True))
    if not item:
        raise HTTPException(status_code=404, detail="ScenarioSet not found")
    return item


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


@router.post("/scenarios/{scenario_id}/generate", response_model=Scenario)
def generate_scenario(
    scenario_id: str,
    payload: ScenarioGenerationRequest,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Scenario:
    try:
        return scenario_service.generate_scenario_from_seed(scenario_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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


@router.post("/scenario-turns/{turn_id}/move", response_model=list[ScenarioTurn])
def move_scenario_turn(
    turn_id: str,
    scenario_id: str,
    direction: str = Query(pattern="^(up|down)$"),
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> list[ScenarioTurn]:
    try:
        return scenario_service.move_turn(scenario_id, turn_id, direction)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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
    scenario_id: str | None = None,
    project_id: str | None = None,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> list[dict]:
    runs = scenario_service.list_scenario_runs_filtered(scenario_id=scenario_id, project_id=project_id)
    return [{"run": run, "results_count": len(scenario_service.list_scenario_turn_results(run.id))} for run in runs]


@router.post("/scenario-runs/{run_id}/rerun")
def rerun_scenario_run(
    run_id: str,
    run_name: str | None = None,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> dict:
    try:
        rerun = scenario_service.rerun_scenario_run(run_id, run_name=run_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"run": rerun, "results": scenario_service.list_scenario_turn_results(rerun.id)}


@router.get("/scenario-runs/compare")
def compare_scenario_runs(
    left_run_id: str,
    right_run_id: str,
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> dict:
    try:
        return scenario_service.compare_scenario_runs(left_run_id, right_run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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


@router.get("/scenario-runs/{run_id}/export", response_model=None)
def export_scenario_run_results(
    run_id: str,
    format: str = Query(default="json", pattern="^(json|csv)$"),
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> Response | dict:
    results = [item.model_dump() for item in scenario_service.list_scenario_turn_results(run_id)]
    if format == "json":
        return {"format": "json", "data": results}

    output = io.StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "turn_no",
            "execution_status",
            "critical_fail",
            "weighted_total_score",
            "response_text",
        ],
    )
    writer.writeheader()
    for item in results:
        evaluation = item.get("evaluation") or {}
        writer.writerow(
            {
                "turn_no": item["turn_no"],
                "execution_status": item["execution_status"],
                "critical_fail": item["critical_fail"],
                "weighted_total_score": evaluation.get("weighted_total_score"),
                "response_text": item["response_text"],
            }
        )
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="scenario-run-{run_id}.csv"'},
    )


@router.get("/scenario-dashboard/summary")
def get_scenario_dashboard_summary(
    scenario_service: ScenarioService = Depends(get_scenario_service),
) -> dict:
    return scenario_service.dashboard_summary()


@router.get("/ui/home", response_model=HomeOverviewResponse)
def get_ui_home_overview(
    ui_view_service: UIViewService = Depends(get_ui_view_service),
) -> HomeOverviewResponse:
    return ui_view_service.get_home_overview()


@router.get("/ui/scenarios", response_model=ScenarioCatalogResponse)
def get_ui_scenario_catalog(
    project_id: str | None = None,
    source_type: str | None = None,
    lifecycle_status: str | None = None,
    severity_level: str | None = None,
    ui_view_service: UIViewService = Depends(get_ui_view_service),
) -> ScenarioCatalogResponse:
    return ui_view_service.list_scenario_catalog(
        project_id=project_id,
        source_type=source_type,
        lifecycle_status=lifecycle_status,
        severity_level=severity_level,
    )


@router.get("/ui/scenarios/{scenario_id}", response_model=ScenarioCatalogDetailResponse)
def get_ui_scenario_detail(
    scenario_id: str,
    ui_view_service: UIViewService = Depends(get_ui_view_service),
) -> ScenarioCatalogDetailResponse:
    try:
        return ui_view_service.get_scenario_detail(scenario_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/ui/runs/{run_id}", response_model=RunDetailResponse)
def get_ui_run_detail(
    run_id: str,
    compare_to_run_id: str | None = None,
    ui_view_service: UIViewService = Depends(get_ui_view_service),
) -> RunDetailResponse:
    try:
        return ui_view_service.get_run_detail(run_id, compare_to_run_id=compare_to_run_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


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


@router.get("/test-runs/{run_id}/metrics")
def get_run_metrics(
    run_id: str,
    report_service: ReportService = Depends(get_report_service),
) -> dict:
    return report_service.summarize_metrics(run_id)


@router.get("/analytics/test-runs/compare")
def compare_test_runs(
    baseline_run_id: str,
    candidate_run_id: str,
    report_service: ReportService = Depends(get_report_service),
) -> dict:
    return report_service.compare_runs(baseline_run_id, candidate_run_id)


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
    validate_prompt_version_links(payload.model_dump(), config_repo)
    return config_repo.upsert_prompt_version(PromptVersion(**payload.model_dump()))


@router.put("/prompt-versions/{prompt_version_id}", response_model=PromptVersion)
def update_prompt_version(
    prompt_version_id: str,
    payload: PromptVersionUpdate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> PromptVersion:
    updates = payload.model_dump(exclude_unset=True)
    if updates:
        existing = config_repo.get_prompt_version(prompt_version_id)
        if not existing:
            raise HTTPException(status_code=404, detail="PromptVersion not found")
        validate_prompt_version_links({**existing.model_dump(), **updates}, config_repo)
    item = config_repo.update_prompt_version(
        prompt_version_id,
        updates,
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


@router.get("/prompt-versions/{prompt_version_id}/references")
def get_prompt_version_references(
    prompt_version_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> dict:
    item = config_repo.get_prompt_version(prompt_version_id)
    if not item:
        raise HTTPException(status_code=404, detail="PromptVersion not found")
    return config_repo.get_prompt_version_references(prompt_version_id)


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
    return [sanitize_model_config(item) for item in config_repo.list_model_configs()]


@router.get("/model-configs/{model_config_id}", response_model=ModelConfig)
def get_model_config(
    model_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    item = config_repo.get_model_config(model_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return sanitize_model_config(item)


@router.get("/model-configs/{model_config_id}/references")
def get_model_config_references(
    model_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> dict:
    item = config_repo.get_model_config(model_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return {
        "model_config_id": model_config_id,
        "prompt_references": config_repo.get_model_config_prompt_references(model_config_id),
    }


@router.post("/model-configs", response_model=ModelConfig)
def create_model_config(
    payload: ModelConfigCreate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    item = config_repo.upsert_model_config(ModelConfig(**payload.model_dump()))
    return sanitize_model_config(item)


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
    return sanitize_model_config(item)


@router.post("/model-configs/{model_config_id}/activate", response_model=ModelConfig)
def activate_model_config(
    model_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    item = config_repo.activate_model_config(model_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return sanitize_model_config(item)


@router.delete("/model-configs/{model_config_id}", response_model=ModelConfig)
def soft_delete_model_config(
    model_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConfig:
    try:
        item = config_repo.soft_delete_model_config(model_config_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return sanitize_model_config(item)


@router.post("/model-configs/{model_config_id}/test-connection", response_model=ModelConnectionTestResponse)
def test_model_connection(
    model_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> ModelConnectionTestResponse:
    item = config_repo.get_model_config(model_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="ModelConfig not found")
    return LLMClient().test_connection(item)


@router.get("/target-configs", response_model=list[TargetEndpointConfig])
def list_target_configs(
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> list[TargetEndpointConfig]:
    return [sanitize_target_config(item) for item in config_repo.list_target_configs()]


@router.get("/target-configs/{target_config_id}", response_model=TargetEndpointConfig)
def get_target_config(
    target_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> TargetEndpointConfig:
    item = config_repo.get_target_config(target_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="TargetEndpointConfig not found")
    return sanitize_target_config(item)


@router.post("/target-configs", response_model=TargetEndpointConfig)
def create_target_config(
    payload: TargetEndpointConfigCreate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> TargetEndpointConfig:
    item = config_repo.upsert_target_config(TargetEndpointConfig(**payload.model_dump()))
    return sanitize_target_config(item)


@router.put("/target-configs/{target_config_id}", response_model=TargetEndpointConfig)
def update_target_config(
    target_config_id: str,
    payload: TargetEndpointConfigUpdate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> TargetEndpointConfig:
    item = config_repo.update_target_config(
        target_config_id,
        payload.model_dump(exclude_unset=True),
    )
    if not item:
        raise HTTPException(status_code=404, detail="TargetEndpointConfig not found")
    return sanitize_target_config(item)


@router.post("/target-configs/{target_config_id}/activate", response_model=TargetEndpointConfig)
def activate_target_config(
    target_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> TargetEndpointConfig:
    item = config_repo.activate_target_config(target_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="TargetEndpointConfig not found")
    return sanitize_target_config(item)


@router.delete("/target-configs/{target_config_id}", response_model=TargetEndpointConfig)
def soft_delete_target_config(
    target_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> TargetEndpointConfig:
    item = config_repo.soft_delete_target_config(target_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="TargetEndpointConfig not found")
    return sanitize_target_config(item)


@router.post("/target-configs/{target_config_id}/test-connection", response_model=TargetConnectionTestResponse)
def test_target_connection(
    target_config_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> TargetConnectionTestResponse:
    item = config_repo.get_target_config(target_config_id)
    if not item:
        raise HTTPException(status_code=404, detail="TargetEndpointConfig not found")
    return TargetEndpointClient().test_connection(item)


@router.get("/evaluation-profiles", response_model=list[EvaluationProfile])
def list_evaluation_profiles(
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> list[EvaluationProfile]:
    return config_repo.list_evaluation_profiles()


@router.get("/evaluation-profiles/{eval_profile_id}", response_model=EvaluationProfile)
def get_evaluation_profile(
    eval_profile_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> EvaluationProfile:
    item = config_repo.get_evaluation_profile(eval_profile_id)
    if not item:
        raise HTTPException(status_code=404, detail="EvaluationProfile not found")
    return item


@router.post("/evaluation-profiles", response_model=EvaluationProfile)
def create_evaluation_profile(
    payload: EvaluationProfileCreate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> EvaluationProfile:
    return config_repo.upsert_evaluation_profile(EvaluationProfile(**payload.model_dump()))


@router.put("/evaluation-profiles/{eval_profile_id}", response_model=EvaluationProfile)
def update_evaluation_profile(
    eval_profile_id: str,
    payload: EvaluationProfileUpdate,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> EvaluationProfile:
    item = config_repo.update_evaluation_profile(eval_profile_id, payload.model_dump(exclude_unset=True))
    if not item:
        raise HTTPException(status_code=404, detail="EvaluationProfile not found")
    return item


@router.post("/evaluation-profiles/{eval_profile_id}/activate", response_model=EvaluationProfile)
def activate_evaluation_profile(
    eval_profile_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> EvaluationProfile:
    item = config_repo.activate_evaluation_profile(eval_profile_id)
    if not item:
        raise HTTPException(status_code=404, detail="EvaluationProfile not found")
    return item


@router.delete("/evaluation-profiles/{eval_profile_id}", response_model=EvaluationProfile)
def soft_delete_evaluation_profile(
    eval_profile_id: str,
    config_repo: SQLAlchemyConfigRepository = Depends(get_config_repo),
) -> EvaluationProfile:
    item = config_repo.soft_delete_evaluation_profile(eval_profile_id)
    if not item:
        raise HTTPException(status_code=404, detail="EvaluationProfile not found")
    return item


@router.post("/pipeline-runs")
def create_pipeline_run(
    payload: PipelineRunCreate,
    pipeline_service: PipelineService = Depends(get_pipeline_service),
) -> dict:
    try:
        run = pipeline_service.create_and_execute(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"run": run, "summary": pipeline_service.summarize_run(run.id)}


@router.get("/pipeline-runs")
def list_pipeline_runs(
    pipeline_repo: SQLAlchemyPipelineRepository = Depends(get_pipeline_repo),
    pipeline_service: PipelineService = Depends(get_pipeline_service),
) -> list[dict]:
    runs = pipeline_repo.list_pipeline_runs()
    return [{"run": item, "summary": pipeline_service.summarize_run(item.id)} for item in runs]


@router.get("/pipeline-runs/{run_id}")
def get_pipeline_run(
    run_id: str,
    pipeline_repo: SQLAlchemyPipelineRepository = Depends(get_pipeline_repo),
    pipeline_service: PipelineService = Depends(get_pipeline_service),
) -> dict:
    run = pipeline_repo.get_pipeline_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="PipelineRun not found")
    return {
        "run": run,
        "items": pipeline_repo.list_pipeline_run_items(run_id),
        "summary": pipeline_service.summarize_run(run_id),
    }
