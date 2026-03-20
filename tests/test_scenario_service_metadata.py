from __future__ import annotations

import unittest

from app.schemas.scenario import (
    Project,
    Scenario,
    ScenarioCreate,
    ScenarioTurn,
    ScenarioVariation,
)
from app.services.scenario_service import ScenarioService


class FakeScenarioRepo:
    def __init__(self) -> None:
        self.projects = {
            "PRJ-001": Project(project_id="PRJ-001", name="Test Project")
        }
        self.scenarios: dict[str, Scenario] = {}

    def create_project(self, project):
        self.projects[project.project_id] = project
        return project

    def list_projects(self):
        return list(self.projects.values())

    def get_project(self, project_id):
        return self.projects.get(project_id)

    def update_project(self, project_id, updates):
        project = self.projects.get(project_id)
        if not project:
            return None
        project = project.model_copy(update=updates)
        self.projects[project_id] = project
        return project

    def soft_delete_project(self, project_id):
        return self.update_project(project_id, {"is_active": False})

    def create_scenario(self, scenario):
        self.scenarios[scenario.scenario_id] = scenario
        return scenario

    def list_scenarios_by_project(self, project_id):
        return [item for item in self.scenarios.values() if item.project_id == project_id]

    def get_scenario(self, scenario_id):
        return self.scenarios.get(scenario_id)

    def list_scenarios(self):
        return list(self.scenarios.values())

    def update_scenario(self, scenario_id, updates):
        scenario = self.scenarios.get(scenario_id)
        if not scenario:
            return None
        scenario = scenario.model_copy(update=updates)
        self.scenarios[scenario_id] = scenario
        return scenario

    def soft_delete_scenario(self, scenario_id):
        return self.update_scenario(scenario_id, {"is_active": False})

    def add_turn(self, turn):
        for scenario_id, scenario in self.scenarios.items():
            if scenario.id == turn.scenario_ref_id:
                updated = scenario.model_copy(update={"turns": [*scenario.turns, turn]})
                self.scenarios[scenario_id] = updated
                return turn
        return turn

    def update_turn(self, turn_id, updates):
        for scenario_id, scenario in self.scenarios.items():
            turns = []
            updated_turn = None
            for turn in scenario.turns:
                if turn.id == turn_id:
                    updated_turn = turn.model_copy(update=updates)
                    turns.append(updated_turn)
                else:
                    turns.append(turn)
            if updated_turn:
                self.scenarios[scenario_id] = scenario.model_copy(update={"turns": turns})
                return updated_turn
        return None

    def delete_turn(self, turn_id):
        return True

    def duplicate_turn(self, turn_id):
        return None

    def reorder_turns(self, scenario_id, turn_ids):
        return []

    def create_scenario_run(self, run):
        return run

    def update_scenario_run(self, run):
        return run

    def list_scenario_runs(self):
        return []

    def get_scenario_run(self, run_id):
        return None

    def add_scenario_turn_result(self, result):
        return result

    def list_scenario_turn_results(self, run_id):
        return []


class FakeConfigRepo:
    def list_target_configs(self):
        return []

    def get_target_config(self, target_config_id):
        return None

    def get_prompt_version(self, prompt_version_id):
        return None

    def get_model_config(self, model_config_id):
        return None

    def get_evaluation_profile(self, eval_profile_id):
        return None


class ScenarioServiceMetadataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = FakeScenarioRepo()
        self.service = ScenarioService(
            scenario_repo=self.repo,
            config_repo=FakeConfigRepo(),
        )

    def test_create_generated_scenario_preserves_lineage_metadata(self) -> None:
        created = self.service.create_scenario(
            "PRJ-001",
            ScenarioCreate(
                title="파생 시나리오",
                category="wellness",
                severity_level="medium",
                source_type="generated",
                tags=["generated"],
                variation=ScenarioVariation(
                    variation_type="context",
                    parent_id="SCN-SEED-001",
                    generated_by="pipeline",
                ),
                turns=[
                    {
                        "turn_no": 1,
                        "speaker": "user",
                        "user_input": "변형 시나리오 질문",
                    }
                ],
            ),
        )

        self.assertEqual(created.source_type, "generated")
        self.assertEqual(created.parent_id, "SCN-SEED-001")
        self.assertIsNotNone(created.variation)
        self.assertEqual(created.turns[0].turn_no, 1)

    def test_update_scenario_persists_variation_metadata(self) -> None:
        existing = Scenario(
            scenario_id="SCN-001",
            project_id="PRJ-001",
            title="기본 시나리오",
            category="wellness",
            severity_level="medium",
            turns=[
                ScenarioTurn(
                    scenario_ref_id="internal-scn-001",
                    turn_no=1,
                    user_input="기본 질문",
                )
            ],
        )
        self.repo.scenarios[existing.scenario_id] = existing

        updated = self.service.update_scenario(
            "SCN-001",
            {
                "source_type": "generated",
                "variation": {
                    "variation_type": "context",
                    "parent_id": "SCN-SEED-009",
                    "generated_by": "pipeline",
                },
                "tags": ["generated", "regression"],
            },
        )

        self.assertIsNotNone(updated)
        assert updated is not None
        self.assertEqual(updated.source_type, "generated")
        self.assertEqual(updated.parent_id, "SCN-SEED-009")
        self.assertEqual(updated.tags, ["generated", "regression"])
        self.assertIsNotNone(updated.updated_at)


if __name__ == "__main__":
    unittest.main()
