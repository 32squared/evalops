from __future__ import annotations

import unittest

from app.schemas.pipeline import ScenarioSet
from app.schemas.scenario import Project, Scenario, ScenarioTurn
from app.services.pipeline_service import PipelineService


class FakeScenarioRepo:
    def __init__(self) -> None:
        self.projects = {
            "PRJ-001": Project(project_id="PRJ-001", name="Project"),
        }
        self.scenarios = {
            "SCN-SEED-001": Scenario(
                scenario_id="SCN-SEED-001",
                project_id="PRJ-001",
                title="Seed scenario",
                category="wellness",
                severity_level="medium",
                source_type="seed",
                tags=["seed"],
                turns=[
                    ScenarioTurn(
                        scenario_ref_id="seed-internal",
                        turn_no=1,
                        user_input="seed turn",
                    )
                ],
            )
        }
        self.scenario_sets = {
            "seed-set-default": ScenarioSet(
                scenario_set_id="seed-set-default",
                name="Seed Set",
                set_type="seed",
                scenario_ids=["SCN-SEED-001"],
                tags=["seed"],
            ),
            "expansion-set-default": ScenarioSet(
                scenario_set_id="expansion-set-default",
                name="Expansion Set",
                set_type="expansion",
                scenario_ids=[],
                tags=["expansion"],
            ),
        }

    def get_project(self, project_id):
        return self.projects.get(project_id)

    def create_project(self, project):
        self.projects[project.project_id] = project
        return project

    def list_projects(self):
        return list(self.projects.values())

    def update_project(self, project_id, updates):
        return None

    def soft_delete_project(self, project_id):
        return None

    def create_scenario(self, scenario):
        self.scenarios[scenario.scenario_id] = scenario
        return scenario

    def get_scenario(self, scenario_id):
        return self.scenarios.get(scenario_id)

    def list_scenarios(self):
        return list(self.scenarios.values())

    def list_scenarios_by_project(self, project_id):
        return [item for item in self.scenarios.values() if item.project_id == project_id]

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

    def create_scenario_set(self, item):
        self.scenario_sets[item.scenario_set_id] = item
        return item

    def list_scenario_sets(self):
        return list(self.scenario_sets.values())

    def get_scenario_set(self, scenario_set_id):
        return self.scenario_sets.get(scenario_set_id)

    def update_scenario_set(self, scenario_set_id, updates):
        current = self.scenario_sets.get(scenario_set_id)
        if not current:
            return None
        updated = current.model_copy(update=updates)
        self.scenario_sets[scenario_set_id] = updated
        return updated


class FakePipelineRepo:
    def create_pipeline_run(self, run):
        return run

    def update_pipeline_run(self, run):
        return run

    def get_pipeline_run(self, run_id):
        return None

    def list_pipeline_runs(self):
        return []

    def add_pipeline_run_item(self, item):
        return item

    def list_pipeline_run_items(self, run_id):
        return []


class FakeConfigRepo:
    pass


class PipelineExpansionTests(unittest.TestCase):
    def test_generate_expansion_set_creates_generated_scenarios_and_updates_target_set(self) -> None:
        service = PipelineService(
            scenario_repo=FakeScenarioRepo(),
            pipeline_repo=FakePipelineRepo(),
            config_repo=FakeConfigRepo(),
        )

        from src.scenario.services.scenario_generator import ScenarioGenerationRequest

        result = service.generate_expansion_set(
            source_scenario_set_id="seed-set-default",
            target_scenario_set_id="expansion-set-default",
            generation_request=ScenarioGenerationRequest(
                variation_type="context",
                generated_by="pipeline",
                tags_to_add=["generated", "expansion"],
                initial_context_patch={"coffee_cups": 4},
                variation_parameters={"coffee_cups": 4},
            ),
        )

        self.assertEqual(result["generated_count"], 1)
        self.assertEqual(result["generated_scenarios"][0]["source_type"], "generated")
        self.assertEqual(result["generated_scenarios"][0]["parent_id"], "SCN-SEED-001")
        self.assertEqual(result["target_set"]["scenario_ids"][0][:8], "SCN-GEN-")


if __name__ == "__main__":
    unittest.main()
