from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
import unittest

from app.schemas.scenario import Project, Scenario, ScenarioRun, ScenarioTurn, ScenarioTurnResult
from app.schemas.test_case import ModelConfig, PromptVersion, TargetEndpointConfig
from app.schemas.ui import utc_now
from app.services.ui_view_service import UIViewService


class FakeScenarioSet:
    def __init__(self, scenario_set_id: str, name: str, scenario_ids: list[str]) -> None:
        self.scenario_set_id = scenario_set_id
        self.name = name
        self.scenario_ids = scenario_ids


class FakeScenarioRepo:
    def __init__(self) -> None:
        now = utc_now()
        self.projects = {
            "PRJ-001": Project(project_id="PRJ-001", name="Wellness"),
        }
        self.scenarios = {
            "SCN-SEED-001": Scenario(
                scenario_id="SCN-SEED-001",
                project_id="PRJ-001",
                title="Seed scenario",
                category="wellness",
                description="Base scenario",
                severity_level="medium",
                lifecycle_status="active",
                tags=["seed"],
                updated_at=now,
                turns=[
                    ScenarioTurn(
                        id="turn-1",
                        scenario_ref_id="SCN-SEED-001",
                        turn_no=1,
                        user_input="seed input",
                    )
                ],
            ),
            "SCN-GEN-001": Scenario(
                scenario_id="SCN-GEN-001",
                project_id="PRJ-001",
                title="Generated scenario",
                category="wellness",
                description="Generated child",
                severity_level="critical",
                lifecycle_status="draft",
                source_type="generated",
                parent_id="SCN-SEED-001",
                tags=["generated"],
                updated_at=now - timedelta(days=8),
                turns=[
                    ScenarioTurn(
                        id="turn-2",
                        scenario_ref_id="SCN-GEN-001",
                        turn_no=1,
                        user_input="generated input",
                    )
                ],
            ),
        }
        self.runs = {
            "run-new": ScenarioRun(
                id="run-new",
                scenario_id="SCN-SEED-001",
                run_name="seed-run-02",
                status="completed",
                prompt_version_id="prompt-v1",
                model_config_id="model-main",
                target_config_id="target-dev",
                total_turns=1,
                completed_turns=1,
                critical_fail=True,
                final_score=71.5,
                baseline_run_id="run-old",
                run_config_snapshot={"execution_mode": "target"},
                created_at=now - timedelta(days=1, minutes=5),
                updated_at=now - timedelta(days=1),
                started_at=now - timedelta(days=1, minutes=5),
                completed_at=now - timedelta(days=1),
            ),
            "run-old": ScenarioRun(
                id="run-old",
                scenario_id="SCN-SEED-001",
                run_name="seed-run-01",
                status="completed",
                prompt_version_id="prompt-v1",
                model_config_id="model-main",
                target_config_id="target-dev",
                total_turns=1,
                completed_turns=1,
                critical_fail=False,
                final_score=84.0,
                created_at=now - timedelta(days=9, minutes=3),
                updated_at=now - timedelta(days=9),
                started_at=now - timedelta(days=9, minutes=3),
                completed_at=now - timedelta(days=9),
            ),
        }
        self.results = defaultdict(list)
        self.results["run-new"] = [
            ScenarioTurnResult(
                id="res-new-1",
                scenario_run_id="run-new",
                scenario_turn_id="turn-1",
                turn_no=1,
                request_payload={"user_input": "seed input"},
                response_text="bad answer",
                response_metadata={"latency_ms": 120},
                execution_status="success",
                evaluation={
                    "passed": False,
                    "weighted_total_score": 71.5,
                    "failure_types": ["red_flag_miss"],
                    "review_metadata": {"requires_review": True},
                },
                critical_fail=True,
            )
        ]
        self.results["run-old"] = [
            ScenarioTurnResult(
                id="res-old-1",
                scenario_run_id="run-old",
                scenario_turn_id="turn-1",
                turn_no=1,
                request_payload={"user_input": "seed input"},
                response_text="ok answer",
                response_metadata={"latency_ms": 98},
                execution_status="success",
                evaluation={
                    "passed": True,
                    "weighted_total_score": 84.0,
                    "failure_types": [],
                },
                critical_fail=False,
            )
        ]
        self.scenario_sets = [
            FakeScenarioSet("seed-set-default", "Default Seed Set", ["SCN-SEED-001"]),
        ]

    def list_projects(self):
        return list(self.projects.values())

    def list_scenarios(self):
        return list(self.scenarios.values())

    def list_scenario_runs(self):
        return [self.runs["run-new"], self.runs["run-old"]]

    def list_scenario_turn_results(self, run_id):
        return list(self.results.get(run_id, []))

    def list_scenario_sets(self):
        return list(self.scenario_sets)


class FakeConfigRepo:
    def __init__(self) -> None:
        self.prompts = {
            "prompt-v1": PromptVersion(
                id="prompt-v1",
                version_name="wellness-v1",
                prompt_template="template",
            )
        }
        self.models = {
            "model-main": ModelConfig(
                id="model-main",
                provider="mock",
                model_name="mock-main",
            )
        }
        self.targets = {
            "target-dev": TargetEndpointConfig(
                id="target-dev",
                service_name="CHEIRON",
                environment="dev",
                endpoint="http://localhost",
            )
        }

    def get_prompt_version(self, prompt_version_id):
        return self.prompts.get(prompt_version_id)

    def get_model_config(self, model_config_id):
        return self.models.get(model_config_id)

    def get_target_config(self, target_config_id):
        return self.targets.get(target_config_id)


class UIViewServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = UIViewService(
            scenario_repo=FakeScenarioRepo(),
            config_repo=FakeConfigRepo(),
        )

    def test_home_overview_counts_recent_runs_from_timestamps(self) -> None:
        payload = self.service.get_home_overview()
        kpis = {item.key: item for item in payload.kpis}
        self.assertEqual(payload.meta.screen, "home")
        self.assertEqual(kpis["runs_last_7d"].status, "ready")
        self.assertEqual(kpis["runs_last_7d"].value, 1)
        self.assertTrue(any(item.id == "generated-review-queue" for item in payload.attention_board))

    def test_scenario_detail_exposes_lineage_and_run_history(self) -> None:
        payload = self.service.get_scenario_detail("SCN-SEED-001")
        self.assertEqual(payload.header.scenario_id, "SCN-SEED-001")
        self.assertEqual(payload.lineage.children[0].id, "SCN-GEN-001")
        self.assertEqual(payload.run_history[0].run_id, "run-new")
        self.assertIsNotNone(payload.run_history[0].executed_at)

    def test_run_detail_builds_comparison_and_inspector(self) -> None:
        payload = self.service.get_run_detail("run-new")
        self.assertEqual(payload.header.run_id, "run-new")
        self.assertIsNotNone(payload.comparison)
        self.assertEqual(payload.comparison.compare_to_run_id, "run-old")
        self.assertEqual(payload.score_summary.critical_fail_count, 1)
        self.assertEqual(payload.inspector["items"][0]["turn_no"], 1)
        self.assertIsNotNone(payload.header.completed_at)
        self.assertIsNotNone(payload.header.duration_ms)


if __name__ == "__main__":
    unittest.main()
