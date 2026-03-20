from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.repositories.repositories import SQLAlchemyConfigRepository
from app.schemas.pipeline import UnifiedEvaluationResult
from app.schemas.scenario import Scenario, ScenarioRunCreate, ScenarioTurn
from app.schemas.test_case import ModelConfig, PromptVersion, TestCase, TestRunCreate
from app.services.run_service import RunService
from app.services.scenario_service import ScenarioService


class InMemoryRunRepo:
    def __init__(self) -> None:
        self.run = None
        self.results = []

    def create_run(self, run):
        self.run = run
        return run

    def get_run(self, run_id):
        return self.run if self.run and self.run.id == run_id else None

    def list_runs(self):
        return [self.run] if self.run else []

    def update_run(self, run):
        self.run = run
        return run

    def add_result(self, result):
        self.results.append(result)
        return result

    def list_results(self, run_id):
        return [item for item in self.results if item.test_run_id == run_id]


class InMemoryCaseRepo:
    def __init__(self) -> None:
        self.case = TestCase(
            case_id="case-1",
            category="wellness",
            symptom="sleep",
            scenario_title="Sleep support",
            user_profile={"age": 30},
            context_data={"sleep_hours": 4},
            user_input="I cannot sleep.",
            expected_behaviors=["ask follow-up"],
            forbidden_behaviors=[],
            red_flags=[],
            evaluation_criteria={},
            reference_answer="",
            severity_level="medium",
        )

    def upsert(self, item):
        self.case = item
        return item

    def get(self, case_id):
        return self.case if case_id == self.case.case_id else None

    def list(self):
        return [self.case]


class InMemoryScenarioRepo:
    def __init__(self) -> None:
        self.scenario = Scenario(
            scenario_id="SCN-1",
            project_id="PRJ-1",
            title="Scenario title",
            category="wellness",
            severity_level="medium",
            turns=[
                ScenarioTurn(
                    scenario_ref_id="SCN-1",
                    turn_no=1,
                    user_input="How should I improve sleep?",
                )
            ],
        )
        self.run = None
        self.turn_results = []

    def create_project(self, project):
        return project

    def list_projects(self):
        return []

    def get_project(self, project_id):
        return None

    def update_project(self, project_id, updates):
        return None

    def soft_delete_project(self, project_id):
        return None

    def create_scenario(self, scenario):
        self.scenario = scenario
        return scenario

    def list_scenarios_by_project(self, project_id):
        return [self.scenario]

    def get_scenario(self, scenario_id):
        return self.scenario if scenario_id == self.scenario.scenario_id else None

    def list_scenarios(self):
        return [self.scenario]

    def update_scenario(self, scenario_id, updates):
        return None

    def soft_delete_scenario(self, scenario_id):
        return None

    def add_turn(self, turn):
        return turn

    def update_turn(self, turn_id, updates):
        return None

    def delete_turn(self, turn_id):
        return False

    def duplicate_turn(self, turn_id):
        return None

    def reorder_turns(self, scenario_id, turn_ids):
        return []

    def create_scenario_run(self, run):
        self.run = run
        return run

    def update_scenario_run(self, run):
        self.run = run
        return run

    def list_scenario_runs(self):
        return [self.run] if self.run else []

    def get_scenario_run(self, run_id):
        return self.run if self.run and self.run.id == run_id else None

    def add_scenario_turn_result(self, result):
        self.turn_results.append(result)
        return result

    def list_scenario_turn_results(self, run_id):
        return [item for item in self.turn_results if item.scenario_run_id == run_id]


class ConfigRepoWithPromptModelDefaults:
    def __init__(self) -> None:
        self.prompt = PromptVersion(
            id="prompt-1",
            version_name="prompt-v1",
            prompt_template="System prompt",
            default_model_config_id="model-main",
            default_judge_model_config_id="model-judge",
            is_active=True,
        )
        self.main_model = ModelConfig(
            id="model-main",
            provider="mock",
            model_name="main-model",
            is_active=True,
        )
        self.judge_model = ModelConfig(
            id="model-judge",
            provider="mock",
            model_name="judge-model",
            is_judge_model=True,
            is_active=True,
        )

    def list_target_configs(self):
        return []

    def get_target_config(self, target_config_id):
        return None

    def get_prompt_version(self, prompt_version_id):
        return self.prompt if prompt_version_id == self.prompt.id else None

    def get_model_config(self, model_config_id):
        if model_config_id == self.main_model.id:
            return self.main_model
        if model_config_id == self.judge_model.id:
            return self.judge_model
        return None

    def get_evaluation_profile(self, eval_profile_id):
        return None


class FakeLLMClient:
    def __init__(self) -> None:
        self.calls = []

    def generate_response(self, model_config, prompt, test_case, request_payload=None):
        self.calls.append(
            {
                "model_id": model_config.id,
                "prompt": prompt,
                "test_case_id": test_case.case_id,
                "request_payload": request_payload or {},
            }
        )
        return "model response", {"mode": "model"}


class FakeTargetClient:
    def generate_response(self, target_config, request_payload):
        raise AssertionError("Target client should not be used when prompt default model is resolved")


class FakeEvaluationEngine:
    def evaluate(self, *args, **kwargs):
        return UnifiedEvaluationResult(
            overall_score=88,
            overall_status="pass",
            hard_fail_detected=False,
            criteria_results=[],
            failure_types=[],
            summary={},
        )


class PromptModelExecutionTests(unittest.TestCase):
    def test_run_service_uses_prompt_default_model_when_target_is_absent(self) -> None:
        service = RunService(
            case_repo=InMemoryCaseRepo(),
            run_repo=InMemoryRunRepo(),
            config_repo=ConfigRepoWithPromptModelDefaults(),
        )
        fake_llm_client = FakeLLMClient()
        service.llm_client = fake_llm_client
        service.target_client = FakeTargetClient()
        service.evaluation_engine = FakeEvaluationEngine()

        run = service.create_and_execute(
            TestRunCreate(
                run_name="run-with-prompt-model",
                case_ids=["case-1"],
                prompt_version_id="prompt-1",
            )
        )

        self.assertEqual(run.model_config_id, "model-main")
        self.assertEqual(len(fake_llm_client.calls), 1)
        self.assertEqual(fake_llm_client.calls[0]["model_id"], "model-main")

    def test_scenario_service_uses_prompt_default_model_when_target_is_absent(self) -> None:
        scenario_repo = InMemoryScenarioRepo()
        service = ScenarioService(
            scenario_repo=scenario_repo,
            config_repo=ConfigRepoWithPromptModelDefaults(),
        )
        fake_llm_client = FakeLLMClient()
        service.llm_client = fake_llm_client
        service.target_client = FakeTargetClient()
        service.evaluation_engine = FakeEvaluationEngine()

        run = service.run_scenario(
            "SCN-1",
            ScenarioRunCreate(
                run_name="scenario-with-prompt-model",
                prompt_version_id="prompt-1",
            ),
        )

        self.assertEqual(run.model_config_id, "model-main")
        self.assertEqual(run.run_config_snapshot["execution_mode"], "model")
        self.assertEqual(len(fake_llm_client.calls), 1)
        self.assertEqual(fake_llm_client.calls[0]["model_id"], "model-main")


class PromptModelReferenceRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "config_repo.db"
        self.engine = create_engine(
            f"sqlite:///{self.db_path}",
            future=True,
            connect_args={"check_same_thread": False},
        )
        self.session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
            class_=Session,
        )
        Base.metadata.create_all(bind=self.engine)

    def tearDown(self) -> None:
        self.engine.dispose()
        self.tempdir.cleanup()

    def test_prompt_defaults_are_persisted_and_model_delete_is_blocked(self) -> None:
        with self.session_factory() as db:
            repo = SQLAlchemyConfigRepository(db)
            repo.upsert_model_config(
                ModelConfig(
                    id="model-main",
                    provider="mock",
                    model_name="main-model",
                    is_active=True,
                )
            )
            repo.upsert_model_config(
                ModelConfig(
                    id="model-judge",
                    provider="mock",
                    model_name="judge-model",
                    is_judge_model=True,
                    is_active=True,
                )
            )
            created_prompt = repo.upsert_prompt_version(
                PromptVersion(
                    id="prompt-1",
                    version_name="prompt-v1",
                    prompt_template="Prompt body",
                    default_model_config_id="model-main",
                    default_judge_model_config_id="model-judge",
                    is_active=True,
                )
            )

            fetched_prompt = repo.get_prompt_version("prompt-1")
            references = repo.get_model_config_prompt_references("model-main")

            self.assertEqual(created_prompt.default_model_config_id, "model-main")
            self.assertIsNotNone(fetched_prompt)
            assert fetched_prompt is not None
            self.assertEqual(fetched_prompt.default_judge_model_config_id, "model-judge")
            self.assertEqual(len(references), 1)
            self.assertEqual(references[0]["prompt_version_id"], "prompt-1")

            with self.assertRaises(ValueError):
                repo.soft_delete_model_config("model-main")

            repo.soft_delete_prompt_version("prompt-1")
            deleted_model = repo.soft_delete_model_config("model-main")
            self.assertFalse(deleted_model.is_active)


if __name__ == "__main__":
    unittest.main()
