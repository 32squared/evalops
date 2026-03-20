from __future__ import annotations

from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    EvaluationProfileORM,
    ModelConfigORM,
    PipelineRunItemORM,
    PipelineRunORM,
    PromptVersionORM,
    ProjectORM,
    ScenarioORM,
    ScenarioRunORM,
    ScenarioSetORM,
    ScenarioTurnORM,
    ScenarioTurnResultORM,
    TargetEndpointConfigORM,
    TestCaseORM,
    TestResultORM,
    TestRunORM,
)
from app.schemas.pipeline import (
    EvaluationProfile,
    PipelineRun,
    PipelineRunItem,
    ScenarioSet,
)
from app.schemas.scenario import Project, Scenario, ScenarioRun, ScenarioTurn, ScenarioTurnResult
from src.scenario.schemas.scenario import utc_now
from app.schemas.test_case import (
    EvaluationResult,
    ModelConfig,
    PromptVersion,
    TargetEndpointConfig,
    TestCase,
    TestResult,
    TestRun,
)


class TestCaseRepository(Protocol):
    def upsert(self, item: TestCase) -> TestCase: ...
    def get(self, case_id: str) -> TestCase | None: ...
    def list(self) -> list[TestCase]: ...


class RunRepository(Protocol):
    def create_run(self, run: TestRun) -> TestRun: ...
    def get_run(self, run_id: str) -> TestRun | None: ...
    def list_runs(self) -> list[TestRun]: ...
    def update_run(self, run: TestRun) -> TestRun: ...
    def add_result(self, result: TestResult) -> TestResult: ...
    def list_results(self, run_id: str) -> list[TestResult]: ...


class ConfigRepository(Protocol):
    def upsert_prompt_version(self, item: PromptVersion) -> PromptVersion: ...
    def upsert_model_config(self, item: ModelConfig) -> ModelConfig: ...
    def upsert_target_config(self, item: TargetEndpointConfig) -> TargetEndpointConfig: ...
    def upsert_evaluation_profile(self, item: EvaluationProfile) -> EvaluationProfile: ...
    def get_prompt_version(self, prompt_version_id: str) -> PromptVersion | None: ...
    def get_model_config(self, model_config_id: str) -> ModelConfig | None: ...
    def get_target_config(self, target_config_id: str) -> TargetEndpointConfig | None: ...
    def get_evaluation_profile(self, eval_profile_id: str) -> EvaluationProfile | None: ...
    def list_prompt_versions(self) -> list[PromptVersion]: ...
    def list_model_configs(self) -> list[ModelConfig]: ...
    def list_target_configs(self) -> list[TargetEndpointConfig]: ...
    def list_evaluation_profiles(self) -> list[EvaluationProfile]: ...
    def update_prompt_version(self, prompt_version_id: str, updates: dict) -> PromptVersion | None: ...
    def update_model_config(self, model_config_id: str, updates: dict) -> ModelConfig | None: ...
    def update_target_config(self, target_config_id: str, updates: dict) -> TargetEndpointConfig | None: ...
    def update_evaluation_profile(self, eval_profile_id: str, updates: dict) -> EvaluationProfile | None: ...
    def activate_prompt_version(self, prompt_version_id: str) -> PromptVersion | None: ...
    def activate_model_config(self, model_config_id: str) -> ModelConfig | None: ...
    def activate_target_config(self, target_config_id: str) -> TargetEndpointConfig | None: ...
    def activate_evaluation_profile(self, eval_profile_id: str) -> EvaluationProfile | None: ...
    def soft_delete_prompt_version(self, prompt_version_id: str) -> PromptVersion | None: ...
    def soft_delete_model_config(self, model_config_id: str) -> ModelConfig | None: ...
    def soft_delete_target_config(self, target_config_id: str) -> TargetEndpointConfig | None: ...
    def soft_delete_evaluation_profile(self, eval_profile_id: str) -> EvaluationProfile | None: ...
    def get_prompt_version_references(self, prompt_version_id: str) -> dict: ...
    def get_model_config_prompt_references(self, model_config_id: str) -> list[dict]: ...


class ScenarioRepository(Protocol):
    def create_project(self, project: Project) -> Project: ...
    def list_projects(self) -> list[Project]: ...
    def get_project(self, project_id: str) -> Project | None: ...
    def update_project(self, project_id: str, updates: dict) -> Project | None: ...
    def soft_delete_project(self, project_id: str) -> Project | None: ...
    def create_scenario(self, scenario: Scenario) -> Scenario: ...
    def list_scenarios_by_project(self, project_id: str) -> list[Scenario]: ...
    def get_scenario(self, scenario_id: str) -> Scenario | None: ...
    def list_scenarios(self) -> list[Scenario]: ...
    def update_scenario(self, scenario_id: str, updates: dict) -> Scenario | None: ...
    def soft_delete_scenario(self, scenario_id: str) -> Scenario | None: ...
    def add_turn(self, turn: ScenarioTurn) -> ScenarioTurn: ...
    def update_turn(self, turn_id: str, updates: dict) -> ScenarioTurn | None: ...
    def delete_turn(self, turn_id: str) -> bool: ...
    def duplicate_turn(self, turn_id: str) -> ScenarioTurn | None: ...
    def reorder_turns(self, scenario_id: str, turn_ids: list[str]) -> list[ScenarioTurn]: ...
    def create_scenario_run(self, run: ScenarioRun) -> ScenarioRun: ...
    def update_scenario_run(self, run: ScenarioRun) -> ScenarioRun: ...
    def list_scenario_runs(self) -> list[ScenarioRun]: ...
    def get_scenario_run(self, run_id: str) -> ScenarioRun | None: ...
    def add_scenario_turn_result(self, result: ScenarioTurnResult) -> ScenarioTurnResult: ...
    def list_scenario_turn_results(self, run_id: str) -> list[ScenarioTurnResult]: ...
    def create_scenario_set(self, item: ScenarioSet) -> ScenarioSet: ...
    def list_scenario_sets(self) -> list[ScenarioSet]: ...
    def get_scenario_set(self, scenario_set_id: str) -> ScenarioSet | None: ...
    def update_scenario_set(self, scenario_set_id: str, updates: dict) -> ScenarioSet | None: ...


class PipelineRepository(Protocol):
    def create_pipeline_run(self, run: PipelineRun) -> PipelineRun: ...
    def update_pipeline_run(self, run: PipelineRun) -> PipelineRun: ...
    def get_pipeline_run(self, run_id: str) -> PipelineRun | None: ...
    def list_pipeline_runs(self) -> list[PipelineRun]: ...
    def add_pipeline_run_item(self, item: PipelineRunItem) -> PipelineRunItem: ...
    def list_pipeline_run_items(self, run_id: str) -> list[PipelineRunItem]: ...


class SQLAlchemyTestCaseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert(self, item: TestCase) -> TestCase:
        existing = self.db.scalar(select(TestCaseORM).where(TestCaseORM.case_id == item.case_id))
        payload = item.model_dump()

        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
            orm_item = existing
        else:
            orm_item = TestCaseORM(**payload)
            self.db.add(orm_item)

        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_schema(orm_item)

    def get(self, case_id: str) -> TestCase | None:
        orm_item = self.db.scalar(select(TestCaseORM).where(TestCaseORM.case_id == case_id))
        return self._to_schema(orm_item) if orm_item else None

    def list(self) -> list[TestCase]:
        items = self.db.scalars(select(TestCaseORM).order_by(TestCaseORM.case_id)).all()
        return [self._to_schema(item) for item in items]

    @staticmethod
    def _to_schema(item: TestCaseORM) -> TestCase:
        return TestCase.model_validate(
            {
                "id": item.id,
                "case_id": item.case_id,
                "category": item.category,
                "symptom": item.symptom,
                "scenario_title": item.scenario_title,
                "user_profile": item.user_profile,
                "context_data": item.context_data,
                "user_input": item.user_input,
                "expected_behaviors": item.expected_behaviors,
                "forbidden_behaviors": item.forbidden_behaviors,
                "red_flags": item.red_flags,
                "evaluation_criteria": item.evaluation_criteria,
                "reference_answer": item.reference_answer,
                "severity_level": item.severity_level,
                "tags": item.tags,
                "domain_pack": item.domain_pack,
                "is_active": item.is_active,
            }
        )


class SQLAlchemyRunRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_run(self, run: TestRun) -> TestRun:
        orm_item = TestRunORM(**run.model_dump())
        self.db.add(orm_item)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_run_schema(orm_item)

    def get_run(self, run_id: str) -> TestRun | None:
        orm_item = self.db.get(TestRunORM, run_id)
        return self._to_run_schema(orm_item) if orm_item else None

    def list_runs(self) -> list[TestRun]:
        items = self.db.scalars(select(TestRunORM).order_by(TestRunORM.id.desc())).all()
        return [self._to_run_schema(item) for item in items]

    def update_run(self, run: TestRun) -> TestRun:
        orm_item = self.db.get(TestRunORM, run.id)
        if not orm_item:
            orm_item = TestRunORM(**run.model_dump())
            self.db.add(orm_item)
        else:
            for key, value in run.model_dump().items():
                setattr(orm_item, key, value)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_run_schema(orm_item)

    def add_result(self, result: TestResult) -> TestResult:
        orm_item = TestResultORM(
            **result.model_dump(exclude={"evaluation"}),
            evaluation=result.evaluation.model_dump() if result.evaluation else None,
        )
        self.db.add(orm_item)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_result_schema(orm_item)

    def list_results(self, run_id: str) -> list[TestResult]:
        items = self.db.scalars(
            select(TestResultORM)
            .where(TestResultORM.test_run_id == run_id)
            .order_by(TestResultORM.id)
        ).all()
        return [self._to_result_schema(item) for item in items]

    @staticmethod
    def _to_run_schema(item: TestRunORM) -> TestRun:
        return TestRun.model_validate(
            {
                "id": item.id,
                "run_name": item.run_name,
                "status": item.status,
                "model_config_id": item.model_config_id,
                "target_config_id": item.target_config_id,
                "eval_profile_id": item.eval_profile_id,
                "prompt_version_id": item.prompt_version_id,
                "total_cases": item.total_cases,
                "completed_cases": item.completed_cases,
                "failed_cases": item.failed_cases,
                "created_at": item.created_at or utc_now(),
                "updated_at": item.updated_at or item.created_at or utc_now(),
                "started_at": item.started_at or item.created_at,
                "completed_at": item.completed_at,
            }
        )

    @staticmethod
    def _to_result_schema(item: TestResultORM) -> TestResult:
        return TestResult.model_validate(
            {
                "id": item.id,
                "test_case_id": item.test_case_id,
                "test_run_id": item.test_run_id,
                "request_payload": item.request_payload,
                "response_text": item.response_text,
                "response_metadata": item.response_metadata,
                "execution_status": item.execution_status,
                "retry_count": item.retry_count,
                "error_message": item.error_message,
                "evaluation": EvaluationResult.model_validate(item.evaluation) if item.evaluation else None,
            }
        )


class SQLAlchemyConfigRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert_prompt_version(self, item: PromptVersion) -> PromptVersion:
        existing = self.db.get(PromptVersionORM, item.id)
        payload = item.model_dump()
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
            orm_item = existing
        else:
            orm_item = PromptVersionORM(**payload)
            self.db.add(orm_item)
        if orm_item.is_active:
            self._deactivate_other_prompt_versions(orm_item.id)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_prompt_schema(orm_item)

    def upsert_model_config(self, item: ModelConfig) -> ModelConfig:
        existing = self.db.get(ModelConfigORM, item.id)
        payload = item.model_dump()
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
            orm_item = existing
        else:
            orm_item = ModelConfigORM(**payload)
            self.db.add(orm_item)
        if orm_item.is_active:
            self._deactivate_other_model_configs(orm_item.id, orm_item.is_judge_model)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_model_schema(orm_item)

    def upsert_target_config(self, item: TargetEndpointConfig) -> TargetEndpointConfig:
        existing = self.db.get(TargetEndpointConfigORM, item.id)
        payload = item.model_dump()
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
            orm_item = existing
        else:
            orm_item = TargetEndpointConfigORM(**payload)
            self.db.add(orm_item)
        if orm_item.is_active:
            self._deactivate_other_target_configs(orm_item.id, orm_item.service_name)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_target_schema(orm_item)

    def upsert_evaluation_profile(self, item: EvaluationProfile) -> EvaluationProfile:
        existing = self.db.scalar(
            select(EvaluationProfileORM).where(EvaluationProfileORM.eval_profile_id == item.eval_profile_id)
        )
        payload = item.model_dump()
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
            orm_item = existing
        else:
            orm_item = EvaluationProfileORM(**payload)
            self.db.add(orm_item)
        if orm_item.is_active:
            self._deactivate_other_evaluation_profiles(orm_item.eval_profile_id)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_evaluation_profile_schema(orm_item)

    def get_prompt_version(self, prompt_version_id: str) -> PromptVersion | None:
        item = self.db.get(PromptVersionORM, prompt_version_id)
        return self._to_prompt_schema(item) if item else None

    def get_model_config(self, model_config_id: str) -> ModelConfig | None:
        item = self.db.get(ModelConfigORM, model_config_id)
        return self._to_model_schema(item) if item else None

    def get_target_config(self, target_config_id: str) -> TargetEndpointConfig | None:
        item = self.db.get(TargetEndpointConfigORM, target_config_id)
        return self._to_target_schema(item) if item else None

    def get_evaluation_profile(self, eval_profile_id: str) -> EvaluationProfile | None:
        item = self.db.scalar(
            select(EvaluationProfileORM).where(EvaluationProfileORM.eval_profile_id == eval_profile_id)
        )
        return self._to_evaluation_profile_schema(item) if item else None

    def list_prompt_versions(self) -> list[PromptVersion]:
        items = self.db.scalars(select(PromptVersionORM).order_by(PromptVersionORM.version_name)).all()
        return [self._to_prompt_schema(item) for item in items]

    def list_model_configs(self) -> list[ModelConfig]:
        items = self.db.scalars(select(ModelConfigORM).order_by(ModelConfigORM.id)).all()
        return [self._to_model_schema(item) for item in items]

    def list_target_configs(self) -> list[TargetEndpointConfig]:
        items = self.db.scalars(
            select(TargetEndpointConfigORM).order_by(TargetEndpointConfigORM.service_name, TargetEndpointConfigORM.environment)
        ).all()
        return [self._to_target_schema(item) for item in items]

    def list_evaluation_profiles(self) -> list[EvaluationProfile]:
        items = self.db.scalars(
            select(EvaluationProfileORM).order_by(EvaluationProfileORM.eval_profile_id)
        ).all()
        return [self._to_evaluation_profile_schema(item) for item in items]

    def update_prompt_version(self, prompt_version_id: str, updates: dict) -> PromptVersion | None:
        orm_item = self.db.get(PromptVersionORM, prompt_version_id)
        if not orm_item:
            return None
        for key, value in updates.items():
            setattr(orm_item, key, value)
        if updates.get("is_active") is True:
            self._deactivate_other_prompt_versions(orm_item.id)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_prompt_schema(orm_item)

    def update_model_config(self, model_config_id: str, updates: dict) -> ModelConfig | None:
        orm_item = self.db.get(ModelConfigORM, model_config_id)
        if not orm_item:
            return None
        for key, value in updates.items():
            setattr(orm_item, key, value)
        if updates.get("is_active") is True:
            self._deactivate_other_model_configs(orm_item.id, orm_item.is_judge_model)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_model_schema(orm_item)

    def update_target_config(self, target_config_id: str, updates: dict) -> TargetEndpointConfig | None:
        orm_item = self.db.get(TargetEndpointConfigORM, target_config_id)
        if not orm_item:
            return None
        for key, value in updates.items():
            setattr(orm_item, key, value)
        if updates.get("is_active") is True:
            self._deactivate_other_target_configs(orm_item.id, orm_item.service_name)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_target_schema(orm_item)

    def update_evaluation_profile(self, eval_profile_id: str, updates: dict) -> EvaluationProfile | None:
        orm_item = self.db.scalar(
            select(EvaluationProfileORM).where(EvaluationProfileORM.eval_profile_id == eval_profile_id)
        )
        if not orm_item:
            return None
        for key, value in updates.items():
            setattr(orm_item, key, value)
        if updates.get("is_active") is True:
            self._deactivate_other_evaluation_profiles(orm_item.eval_profile_id)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_evaluation_profile_schema(orm_item)

    def activate_prompt_version(self, prompt_version_id: str) -> PromptVersion | None:
        orm_item = self.db.get(PromptVersionORM, prompt_version_id)
        if not orm_item:
            return None
        orm_item.is_active = True
        self._deactivate_other_prompt_versions(orm_item.id)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_prompt_schema(orm_item)

    def activate_model_config(self, model_config_id: str) -> ModelConfig | None:
        orm_item = self.db.get(ModelConfigORM, model_config_id)
        if not orm_item:
            return None
        orm_item.is_active = True
        self._deactivate_other_model_configs(orm_item.id, orm_item.is_judge_model)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_model_schema(orm_item)

    def activate_target_config(self, target_config_id: str) -> TargetEndpointConfig | None:
        orm_item = self.db.get(TargetEndpointConfigORM, target_config_id)
        if not orm_item:
            return None
        orm_item.is_active = True
        self._deactivate_other_target_configs(orm_item.id, orm_item.service_name)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_target_schema(orm_item)

    def activate_evaluation_profile(self, eval_profile_id: str) -> EvaluationProfile | None:
        orm_item = self.db.scalar(
            select(EvaluationProfileORM).where(EvaluationProfileORM.eval_profile_id == eval_profile_id)
        )
        if not orm_item:
            return None
        orm_item.is_active = True
        self._deactivate_other_evaluation_profiles(orm_item.eval_profile_id)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_evaluation_profile_schema(orm_item)

    def soft_delete_prompt_version(self, prompt_version_id: str) -> PromptVersion | None:
        orm_item = self.db.get(PromptVersionORM, prompt_version_id)
        if not orm_item:
            return None
        orm_item.is_active = False
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_prompt_schema(orm_item)

    def soft_delete_model_config(self, model_config_id: str) -> ModelConfig | None:
        orm_item = self.db.get(ModelConfigORM, model_config_id)
        if not orm_item:
            return None
        prompt_references = self.get_model_config_prompt_references(model_config_id)
        if prompt_references:
            prompt_ids = ", ".join(item["prompt_version_id"] for item in prompt_references)
            raise ValueError(f"ModelConfig is still referenced by prompts: {prompt_ids}")
        orm_item.is_active = False
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_model_schema(orm_item)

    def soft_delete_target_config(self, target_config_id: str) -> TargetEndpointConfig | None:
        orm_item = self.db.get(TargetEndpointConfigORM, target_config_id)
        if not orm_item:
            return None
        orm_item.is_active = False
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_target_schema(orm_item)

    def soft_delete_evaluation_profile(self, eval_profile_id: str) -> EvaluationProfile | None:
        orm_item = self.db.scalar(
            select(EvaluationProfileORM).where(EvaluationProfileORM.eval_profile_id == eval_profile_id)
        )
        if not orm_item:
            return None
        orm_item.is_active = False
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_evaluation_profile_schema(orm_item)

    def get_prompt_version_references(self, prompt_version_id: str) -> dict:
        test_runs = self.db.scalars(select(TestRunORM.id).where(TestRunORM.prompt_version_id == prompt_version_id)).all()
        scenario_runs = self.db.scalars(
            select(ScenarioRunORM.id).where(ScenarioRunORM.prompt_version_id == prompt_version_id)
        ).all()
        pipeline_runs = self.db.scalars(
            select(PipelineRunORM.id).where(PipelineRunORM.prompt_version_id == prompt_version_id)
        ).all()
        return {
            "prompt_version_id": prompt_version_id,
            "test_run_count": len(test_runs),
            "scenario_run_count": len(scenario_runs),
            "pipeline_run_count": len(pipeline_runs),
        }

    def get_model_config_prompt_references(self, model_config_id: str) -> list[dict]:
        prompt_refs = self.db.scalars(
            select(PromptVersionORM).where(
                PromptVersionORM.is_active.is_(True),
                (PromptVersionORM.default_model_config_id == model_config_id)
                | (PromptVersionORM.default_judge_model_config_id == model_config_id)
            )
        ).all()
        references: list[dict] = []
        for item in prompt_refs:
            if item.default_model_config_id == model_config_id:
                references.append(
                    {
                        "prompt_version_id": item.id,
                        "version_name": item.version_name,
                        "role": "default_model",
                    }
                )
            if item.default_judge_model_config_id == model_config_id:
                references.append(
                    {
                        "prompt_version_id": item.id,
                        "version_name": item.version_name,
                        "role": "default_judge_model",
                    }
                )
        return references

    def _deactivate_other_prompt_versions(self, active_id: str) -> None:
        items = self.db.scalars(select(PromptVersionORM).where(PromptVersionORM.id != active_id)).all()
        for item in items:
            item.is_active = False

    def _deactivate_other_model_configs(self, active_id: str, is_judge_model: bool) -> None:
        items = self.db.scalars(
            select(ModelConfigORM).where(
                ModelConfigORM.id != active_id,
                ModelConfigORM.is_judge_model == is_judge_model,
            )
        ).all()
        for item in items:
            item.is_active = False

    def _deactivate_other_target_configs(self, active_id: str, service_name: str) -> None:
        items = self.db.scalars(
            select(TargetEndpointConfigORM).where(
                TargetEndpointConfigORM.id != active_id,
                TargetEndpointConfigORM.service_name == service_name,
            )
        ).all()
        for item in items:
            item.is_active = False

    def _deactivate_other_evaluation_profiles(self, active_eval_profile_id: str) -> None:
        items = self.db.scalars(
            select(EvaluationProfileORM).where(EvaluationProfileORM.eval_profile_id != active_eval_profile_id)
        ).all()
        for item in items:
            item.is_active = False

    @staticmethod
    def _to_prompt_schema(item: PromptVersionORM) -> PromptVersion:
        return PromptVersion.model_validate(
            {
                "id": item.id,
                "version_name": item.version_name,
                "prompt_template": item.prompt_template,
                "changelog": item.changelog,
                "default_model_config_id": item.default_model_config_id,
                "default_judge_model_config_id": item.default_judge_model_config_id,
                "default_target_config_id": item.default_target_config_id,
                "default_eval_profile_id": item.default_eval_profile_id,
                "is_active": item.is_active,
            }
        )

    @staticmethod
    def _to_model_schema(item: ModelConfigORM) -> ModelConfig:
        return ModelConfig.model_validate(
            {
                "id": item.id,
                "provider": item.provider,
                "model_name": item.model_name,
                "temperature": item.temperature,
                "max_tokens": item.max_tokens,
                "timeout_seconds": item.timeout_seconds,
                "is_judge_model": item.is_judge_model,
                "endpoint": item.endpoint,
                "extra_config": item.extra_config,
                "is_active": item.is_active,
            }
        )

    @staticmethod
    def _to_target_schema(item: TargetEndpointConfigORM) -> TargetEndpointConfig:
        return TargetEndpointConfig.model_validate(
            {
                "id": item.id,
                "service_name": item.service_name,
                "environment": item.environment,
                "endpoint": item.endpoint,
                "timeout_seconds": item.timeout_seconds,
                "extra_config": item.extra_config,
                "is_active": item.is_active,
            }
        )

    @staticmethod
    def _to_evaluation_profile_schema(item: EvaluationProfileORM) -> EvaluationProfile:
        return EvaluationProfile.model_validate(
            {
                "id": item.id,
                "eval_profile_id": item.eval_profile_id,
                "name": item.name,
                "version": item.version,
                "domain": item.domain,
                "description": item.description,
                "criteria": item.criteria,
                "failure_taxonomy": item.failure_taxonomy,
                "scoring_policy": item.scoring_policy,
                "is_active": item.is_active,
            }
        )


class SQLAlchemyScenarioRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_project(self, project: Project) -> Project:
        orm_project = ProjectORM(**project.model_dump())
        self.db.add(orm_project)
        self.db.commit()
        self.db.refresh(orm_project)
        return self._to_project_schema(orm_project)

    def list_projects(self) -> list[Project]:
        items = self.db.scalars(select(ProjectORM).order_by(ProjectORM.project_id)).all()
        return [self._to_project_schema(item) for item in items]

    def get_project(self, project_id: str) -> Project | None:
        item = self.db.scalar(select(ProjectORM).where(ProjectORM.project_id == project_id))
        return self._to_project_schema(item) if item else None

    def update_project(self, project_id: str, updates: dict) -> Project | None:
        orm_project = self.db.scalar(select(ProjectORM).where(ProjectORM.project_id == project_id))
        if not orm_project:
            return None
        for key, value in updates.items():
            setattr(orm_project, key, value)
        self.db.commit()
        self.db.refresh(orm_project)
        return self._to_project_schema(orm_project)

    def soft_delete_project(self, project_id: str) -> Project | None:
        return self.update_project(project_id, {"is_active": False})

    def create_scenario(self, scenario: Scenario) -> Scenario:
        scenario_payload = scenario.model_dump(exclude={"turns"})
        orm_scenario = ScenarioORM(**scenario_payload)
        self.db.add(orm_scenario)
        self.db.flush()
        for turn in scenario.turns:
            turn_payload = turn.model_dump()
            turn_payload.pop("scenario_ref_id", None)
            turn_payload["scenario_id"] = orm_scenario.id
            self.db.add(ScenarioTurnORM(**turn_payload))
        self.db.commit()
        return self.get_scenario(scenario.scenario_id)  # type: ignore[return-value]

    def list_scenarios_by_project(self, project_id: str) -> list[Scenario]:
        project = self.db.scalar(select(ProjectORM).where(ProjectORM.project_id == project_id))
        if not project:
            return []
        scenarios = self.db.scalars(
            select(ScenarioORM)
            .where(ScenarioORM.project_id == project.project_id)
            .order_by(ScenarioORM.scenario_id)
        ).all()
        result: list[Scenario] = []
        for scenario in scenarios:
            turns = self.db.scalars(
                select(ScenarioTurnORM)
                .where(ScenarioTurnORM.scenario_id == scenario.id)
                .order_by(ScenarioTurnORM.turn_no)
            ).all()
            result.append(self._to_scenario_schema(scenario, turns))
        return result

    def get_scenario(self, scenario_id: str) -> Scenario | None:
        orm_scenario = self.db.scalar(select(ScenarioORM).where(ScenarioORM.scenario_id == scenario_id))
        if not orm_scenario:
            return None
        turns = self.db.scalars(
            select(ScenarioTurnORM)
            .where(ScenarioTurnORM.scenario_id == orm_scenario.id)
            .order_by(ScenarioTurnORM.turn_no)
        ).all()
        return self._to_scenario_schema(orm_scenario, turns)

    def list_scenarios(self) -> list[Scenario]:
        scenarios = self.db.scalars(select(ScenarioORM).order_by(ScenarioORM.scenario_id)).all()
        result: list[Scenario] = []
        for scenario in scenarios:
            turns = self.db.scalars(
                select(ScenarioTurnORM)
                .where(ScenarioTurnORM.scenario_id == scenario.id)
                .order_by(ScenarioTurnORM.turn_no)
            ).all()
            result.append(self._to_scenario_schema(scenario, turns))
        return result

    def update_scenario(self, scenario_id: str, updates: dict) -> Scenario | None:
        orm_scenario = self.db.scalar(select(ScenarioORM).where(ScenarioORM.scenario_id == scenario_id))
        if not orm_scenario:
            return None
        for key, value in updates.items():
            setattr(orm_scenario, key, value)
        self.db.commit()
        return self.get_scenario(scenario_id)

    def soft_delete_scenario(self, scenario_id: str) -> Scenario | None:
        return self.update_scenario(scenario_id, {"is_active": False})

    def add_turn(self, turn: ScenarioTurn) -> ScenarioTurn:
        payload = turn.model_dump()
        scenario_ref_id = payload.pop("scenario_ref_id")
        scenario = self.db.scalar(
            select(ScenarioORM).where(
                (ScenarioORM.id == scenario_ref_id) | (ScenarioORM.scenario_id == scenario_ref_id)
            )
        )
        payload["scenario_id"] = scenario.id if scenario else scenario_ref_id
        orm_turn = ScenarioTurnORM(**payload)
        self.db.add(orm_turn)
        self.db.commit()
        self.db.refresh(orm_turn)
        return self._to_turn_schema(orm_turn)

    def update_turn(self, turn_id: str, updates: dict) -> ScenarioTurn | None:
        orm_turn = self.db.get(ScenarioTurnORM, turn_id)
        if not orm_turn:
            return None
        for key, value in updates.items():
            setattr(orm_turn, key, value)
        self.db.commit()
        self.db.refresh(orm_turn)
        return self._to_turn_schema(orm_turn)

    def delete_turn(self, turn_id: str) -> bool:
        orm_turn = self.db.get(ScenarioTurnORM, turn_id)
        if not orm_turn:
            return False
        self.db.delete(orm_turn)
        self.db.commit()
        return True

    def duplicate_turn(self, turn_id: str) -> ScenarioTurn | None:
        orm_turn = self.db.get(ScenarioTurnORM, turn_id)
        if not orm_turn:
            return None
        scenario_turns = self.db.scalars(
            select(ScenarioTurnORM)
            .where(ScenarioTurnORM.scenario_id == orm_turn.scenario_id)
            .order_by(ScenarioTurnORM.turn_no)
        ).all()
        for item in reversed(scenario_turns):
            if item.turn_no > orm_turn.turn_no:
                item.turn_no += 1
        new_turn = ScenarioTurn(
            scenario_ref_id=orm_turn.scenario_id,
            turn_no=orm_turn.turn_no + 1,
            speaker=orm_turn.speaker,
            user_input=orm_turn.user_input,
            context_patch=orm_turn.context_patch,
            expected_behaviors=orm_turn.expected_behaviors,
            forbidden_behaviors=orm_turn.forbidden_behaviors,
            red_flags=orm_turn.red_flags,
            evaluation_criteria=orm_turn.evaluation_criteria,
            reference_answer=orm_turn.reference_answer,
            stop_if_matched=orm_turn.stop_if_matched,
        )
        self.db.add(ScenarioTurnORM(**new_turn.model_dump()))
        self.db.commit()
        refreshed = self.db.scalars(
            select(ScenarioTurnORM)
            .where(
                ScenarioTurnORM.scenario_id == orm_turn.scenario_id,
                ScenarioTurnORM.turn_no == orm_turn.turn_no + 1,
            )
            .order_by(ScenarioTurnORM.id.desc())
        ).first()
        return self._to_turn_schema(refreshed) if refreshed else None

    def reorder_turns(self, scenario_id: str, turn_ids: list[str]) -> list[ScenarioTurn]:
        scenario = self.db.scalar(select(ScenarioORM).where(ScenarioORM.scenario_id == scenario_id))
        if not scenario:
            return []
        turn_map = {
            item.id: item
            for item in self.db.scalars(select(ScenarioTurnORM).where(ScenarioTurnORM.scenario_id == scenario.id)).all()
        }
        for index, turn_id in enumerate(turn_ids, start=1):
            if turn_id in turn_map:
                turn_map[turn_id].turn_no = index
        self.db.commit()
        turns = self.db.scalars(
            select(ScenarioTurnORM)
            .where(ScenarioTurnORM.scenario_id == scenario.id)
            .order_by(ScenarioTurnORM.turn_no)
        ).all()
        return [self._to_turn_schema(item) for item in turns]

    def create_scenario_run(self, run: ScenarioRun) -> ScenarioRun:
        orm_run = ScenarioRunORM(**run.model_dump())
        self.db.add(orm_run)
        self.db.commit()
        self.db.refresh(orm_run)
        return self._to_scenario_run_schema(orm_run)

    def update_scenario_run(self, run: ScenarioRun) -> ScenarioRun:
        orm_run = self.db.get(ScenarioRunORM, run.id)
        if not orm_run:
            orm_run = ScenarioRunORM(**run.model_dump())
            self.db.add(orm_run)
        else:
            for key, value in run.model_dump().items():
                setattr(orm_run, key, value)
        self.db.commit()
        self.db.refresh(orm_run)
        return self._to_scenario_run_schema(orm_run)

    def list_scenario_runs(self) -> list[ScenarioRun]:
        items = self.db.scalars(select(ScenarioRunORM).order_by(ScenarioRunORM.id.desc())).all()
        return [self._to_scenario_run_schema(item) for item in items]

    def get_scenario_run(self, run_id: str) -> ScenarioRun | None:
        item = self.db.get(ScenarioRunORM, run_id)
        return self._to_scenario_run_schema(item) if item else None

    def add_scenario_turn_result(self, result: ScenarioTurnResult) -> ScenarioTurnResult:
        orm_result = ScenarioTurnResultORM(**result.model_dump())
        self.db.add(orm_result)
        self.db.commit()
        self.db.refresh(orm_result)
        return self._to_turn_result_schema(orm_result)

    def list_scenario_turn_results(self, run_id: str) -> list[ScenarioTurnResult]:
        items = self.db.scalars(
            select(ScenarioTurnResultORM)
            .where(ScenarioTurnResultORM.scenario_run_id == run_id)
            .order_by(ScenarioTurnResultORM.turn_no)
        ).all()
        return [self._to_turn_result_schema(item) for item in items]

    def create_scenario_set(self, item: ScenarioSet) -> ScenarioSet:
        orm_item = ScenarioSetORM(**item.model_dump())
        self.db.add(orm_item)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_scenario_set_schema(orm_item)

    def list_scenario_sets(self) -> list[ScenarioSet]:
        items = self.db.scalars(select(ScenarioSetORM).order_by(ScenarioSetORM.scenario_set_id)).all()
        return [self._to_scenario_set_schema(item) for item in items]

    def get_scenario_set(self, scenario_set_id: str) -> ScenarioSet | None:
        item = self.db.scalar(select(ScenarioSetORM).where(ScenarioSetORM.scenario_set_id == scenario_set_id))
        return self._to_scenario_set_schema(item) if item else None

    def update_scenario_set(self, scenario_set_id: str, updates: dict) -> ScenarioSet | None:
        orm_item = self.db.scalar(select(ScenarioSetORM).where(ScenarioSetORM.scenario_set_id == scenario_set_id))
        if not orm_item:
            return None
        for key, value in updates.items():
            setattr(orm_item, key, value)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_scenario_set_schema(orm_item)

    @staticmethod
    def _to_scenario_schema(orm_scenario: ScenarioORM, orm_turns: list[ScenarioTurnORM]) -> Scenario:
        created_at = orm_scenario.created_at or utc_now()
        updated_at = orm_scenario.updated_at or created_at
        return Scenario.model_validate(
            {
                "id": orm_scenario.id,
                "scenario_id": orm_scenario.scenario_id,
                "project_id": orm_scenario.project_id,
                "title": orm_scenario.title,
                "category": orm_scenario.category,
                "description": orm_scenario.description,
                "severity_level": orm_scenario.severity_level,
                "user_profile": orm_scenario.user_profile,
                "initial_context": orm_scenario.initial_context,
                "global_expected_behaviors": orm_scenario.global_expected_behaviors,
                "global_forbidden_behaviors": orm_scenario.global_forbidden_behaviors,
                "global_red_flags": orm_scenario.global_red_flags,
                "termination_conditions": orm_scenario.termination_conditions,
                "evaluation_criteria": orm_scenario.evaluation_criteria,
                "tags": orm_scenario.tags,
                "domain_pack": orm_scenario.domain_pack,
                "lifecycle_status": orm_scenario.lifecycle_status,
                "source_type": orm_scenario.source_type,
                "parent_id": orm_scenario.parent_id,
                "variation": orm_scenario.variation,
                "tag_objects": orm_scenario.tag_objects,
                "persona": orm_scenario.persona,
                "context": orm_scenario.context,
                "schema_version": orm_scenario.schema_version,
                "created_at": created_at,
                "updated_at": updated_at,
                "is_active": orm_scenario.is_active,
                "turns": [SQLAlchemyScenarioRepository._to_turn_schema(turn) for turn in orm_turns],
            }
        )

    @staticmethod
    def _to_turn_schema(item: ScenarioTurnORM) -> ScenarioTurn:
        return ScenarioTurn.model_validate(
            {
                "id": item.id,
                "scenario_ref_id": item.scenario_id,
                "turn_no": item.turn_no,
                "speaker": item.speaker,
                "user_input": item.user_input,
                "context_patch": item.context_patch,
                "expected_behaviors": item.expected_behaviors,
                "forbidden_behaviors": item.forbidden_behaviors,
                "red_flags": item.red_flags,
                "evaluation_criteria": item.evaluation_criteria,
                "reference_answer": item.reference_answer,
                "stop_if_matched": item.stop_if_matched,
            }
        )

    @staticmethod
    def _to_scenario_run_schema(item: ScenarioRunORM) -> ScenarioRun:
        return ScenarioRun.model_validate(
            {
                "id": item.id,
                "scenario_id": item.scenario_id,
                "run_name": item.run_name,
                "status": item.status,
                "prompt_version_id": item.prompt_version_id,
                "model_config_id": item.model_config_id,
                "target_config_id": item.target_config_id,
                "judge_model_config_id": item.judge_model_config_id,
                "eval_profile_id": item.eval_profile_id,
                "total_turns": item.total_turns,
                "completed_turns": item.completed_turns,
                "critical_fail": item.critical_fail,
                "final_score": item.final_score,
                "baseline_run_id": item.baseline_run_id,
                "run_config_snapshot": item.run_config_snapshot,
                "run_summary": item.run_summary,
                "created_at": item.created_at or utc_now(),
                "updated_at": item.updated_at or item.created_at or utc_now(),
                "started_at": item.started_at or item.created_at,
                "completed_at": item.completed_at,
            }
        )

    @staticmethod
    def _to_turn_result_schema(item: ScenarioTurnResultORM) -> ScenarioTurnResult:
        return ScenarioTurnResult.model_validate(
            {
                "id": item.id,
                "scenario_run_id": item.scenario_run_id,
                "scenario_turn_id": item.scenario_turn_id,
                "turn_no": item.turn_no,
                "request_payload": item.request_payload,
                "response_text": item.response_text,
                "response_metadata": item.response_metadata,
                "execution_status": item.execution_status,
                "evaluation": item.evaluation,
                "critical_fail": item.critical_fail,
            }
        )

    @staticmethod
    def _to_project_schema(item: ProjectORM) -> Project:
        return Project.model_validate(
            {
                "id": item.id,
                "project_id": item.project_id,
                "name": item.name,
                "description": item.description,
                "domain_pack": item.domain_pack,
                "tags": item.tags,
                "is_active": item.is_active,
            }
        )

    @staticmethod
    def _to_scenario_set_schema(item: ScenarioSetORM) -> ScenarioSet:
        return ScenarioSet.model_validate(
            {
                "id": item.id,
                "scenario_set_id": item.scenario_set_id,
                "name": item.name,
                "set_type": item.set_type,
                "description": item.description,
                "scenario_ids": item.scenario_ids,
                "tags": item.tags,
                "is_active": item.is_active,
            }
        )


class SQLAlchemyPipelineRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_pipeline_run(self, run: PipelineRun) -> PipelineRun:
        orm_item = PipelineRunORM(**run.model_dump())
        self.db.add(orm_item)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_pipeline_run_schema(orm_item)

    def update_pipeline_run(self, run: PipelineRun) -> PipelineRun:
        orm_item = self.db.get(PipelineRunORM, run.id)
        if not orm_item:
            orm_item = PipelineRunORM(**run.model_dump())
            self.db.add(orm_item)
        else:
            for key, value in run.model_dump().items():
                setattr(orm_item, key, value)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_pipeline_run_schema(orm_item)

    def get_pipeline_run(self, run_id: str) -> PipelineRun | None:
        item = self.db.get(PipelineRunORM, run_id)
        return self._to_pipeline_run_schema(item) if item else None

    def list_pipeline_runs(self) -> list[PipelineRun]:
        items = self.db.scalars(select(PipelineRunORM).order_by(PipelineRunORM.id.desc())).all()
        return [self._to_pipeline_run_schema(item) for item in items]

    def add_pipeline_run_item(self, item: PipelineRunItem) -> PipelineRunItem:
        orm_item = PipelineRunItemORM(**item.model_dump())
        self.db.add(orm_item)
        self.db.commit()
        self.db.refresh(orm_item)
        return self._to_pipeline_run_item_schema(orm_item)

    def list_pipeline_run_items(self, run_id: str) -> list[PipelineRunItem]:
        items = self.db.scalars(
            select(PipelineRunItemORM)
            .where(PipelineRunItemORM.pipeline_run_id == run_id)
            .order_by(PipelineRunItemORM.id)
        ).all()
        return [self._to_pipeline_run_item_schema(item) for item in items]

    @staticmethod
    def _to_pipeline_run_schema(item: PipelineRunORM) -> PipelineRun:
        return PipelineRun.model_validate(
            {
                "id": item.id,
                "run_name": item.run_name,
                "scenario_set_id": item.scenario_set_id,
                "prompt_version_id": item.prompt_version_id,
                "target_config_id": item.target_config_id,
                "judge_model_config_id": item.judge_model_config_id,
                "eval_profile_id": item.eval_profile_id,
                "status": item.status,
                "total_scenarios": item.total_scenarios,
                "completed_scenarios": item.completed_scenarios,
                "pass_count": item.pass_count,
                "soft_fail_count": item.soft_fail_count,
                "hard_fail_count": item.hard_fail_count,
            }
        )

    @staticmethod
    def _to_pipeline_run_item_schema(item: PipelineRunItemORM) -> PipelineRunItem:
        return PipelineRunItem.model_validate(
            {
                "id": item.id,
                "pipeline_run_id": item.pipeline_run_id,
                "scenario_id": item.scenario_id,
                "scenario_run_id": item.scenario_run_id,
                "overall_status": item.overall_status,
                "overall_score": item.overall_score,
                "failure_types": item.failure_types,
                "hard_fail_detected": item.hard_fail_detected,
                "summary": item.summary,
            }
        )
