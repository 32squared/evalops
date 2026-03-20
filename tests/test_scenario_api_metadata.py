from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.api.routes import get_scenario_service
from app.main import app
from app.schemas.scenario import (
    Project,
    Scenario,
    ScenarioTurn,
)


class FakeScenarioService:
    def __init__(self) -> None:
        self.projects = {
            "PRJ-001": Project(project_id="PRJ-001", name="API Test Project")
        }
        self.scenarios: dict[str, Scenario] = {}

    def list_scenarios(self):
        return list(self.scenarios.values())

    def list_projects(self):
        return list(self.projects.values())

    def create_project(self, payload):
        project = Project(project_id="PRJ-NEW", **payload.model_dump())
        self.projects[project.project_id] = project
        return project

    def get_project(self, project_id):
        return self.projects.get(project_id)

    def update_project(self, project_id, updates):
        project = self.projects.get(project_id)
        if not project:
            return None
        updated = project.model_copy(update=updates)
        self.projects[project_id] = updated
        return updated

    def delete_project(self, project_id):
        return self.update_project(project_id, {"is_active": False})

    def list_scenarios_by_project(self, project_id):
        return [item for item in self.scenarios.values() if item.project_id == project_id]

    def create_scenario(self, project_id, payload):
        variation = payload.variation
        parent_id = payload.parent_id or (variation.parent_id if variation else None)
        scenario = Scenario(
            scenario_id="SCN-API-001",
            project_id=project_id,
            title=payload.title,
            category=payload.category,
            description=payload.description,
            severity_level=payload.severity_level,
            user_profile=payload.user_profile,
            initial_context=payload.initial_context,
            global_expected_behaviors=payload.global_expected_behaviors,
            global_forbidden_behaviors=payload.global_forbidden_behaviors,
            global_red_flags=payload.global_red_flags,
            termination_conditions=payload.termination_conditions,
            evaluation_criteria=payload.evaluation_criteria,
            tags=payload.tags,
            domain_pack=payload.domain_pack,
            lifecycle_status=payload.lifecycle_status,
            source_type=payload.source_type,
            parent_id=parent_id,
            variation=variation,
            tag_objects=payload.tag_objects,
            persona=payload.persona,
            context=payload.context,
            turns=[
                ScenarioTurn(
                    scenario_ref_id="internal-scn-api-001",
                    **turn.model_dump(),
                )
                for turn in payload.turns
            ],
        )
        self.scenarios[scenario.scenario_id] = scenario
        return scenario

    def get_scenario(self, scenario_id):
        return self.scenarios.get(scenario_id)

    def generate_scenario_from_seed(self, scenario_id, request):
        seed = self.scenarios.get(scenario_id)
        if not seed:
            raise ValueError(f"Scenario not found: {scenario_id}")
        generated = Scenario(
            scenario_id="SCN-GEN-API-001",
            project_id=seed.project_id,
            title=f"{seed.title} - {request.title_suffix}",
            category=seed.category,
            description=seed.description,
            severity_level=seed.severity_level,
            user_profile={**seed.user_profile, **request.user_profile_patch},
            initial_context={**seed.initial_context, **request.initial_context_patch},
            global_expected_behaviors=seed.global_expected_behaviors,
            global_forbidden_behaviors=seed.global_forbidden_behaviors,
            global_red_flags=seed.global_red_flags,
            termination_conditions=seed.termination_conditions,
            evaluation_criteria=seed.evaluation_criteria,
            tags=[*seed.tags, *request.tags_to_add],
            domain_pack=seed.domain_pack,
            lifecycle_status=request.lifecycle_status,
            source_type="generated",
            parent_id=seed.scenario_id,
            variation={
                "variation_type": request.variation_type,
                "parent_id": seed.scenario_id,
                "generated_by": request.generated_by,
            },
            tag_objects=seed.tag_objects,
            persona=seed.persona,
            context=seed.context,
            turns=[
                ScenarioTurn(
                    scenario_ref_id="internal-generated-api-001",
                    **turn.model_dump(exclude={"id", "scenario_ref_id"}),
                )
                for turn in seed.turns
            ],
        )
        self.scenarios[generated.scenario_id] = generated
        return generated

    def update_scenario(self, scenario_id, updates):
        scenario = self.scenarios.get(scenario_id)
        if not scenario:
            return None
        candidate = Scenario.model_validate(
            {
                **scenario.model_dump(),
                **updates,
            }
        )
        if candidate.source_type == "generated" and not candidate.parent_id and candidate.variation:
            candidate.parent_id = candidate.variation.parent_id
        self.scenarios[scenario_id] = candidate
        return candidate


class ScenarioApiMetadataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fake_service = FakeScenarioService()
        app.dependency_overrides[get_scenario_service] = lambda: self.fake_service
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.client.close()

    def test_create_scenario_endpoint_accepts_generated_metadata(self) -> None:
        response = self.client.post(
            "/api/v1/projects/PRJ-001/scenarios",
            json={
                "title": "API generated scenario",
                "category": "wellness",
                "severity_level": "medium",
                "source_type": "generated",
                "tags": ["generated", "api"],
                "variation": {
                    "variation_type": "context",
                    "parent_id": "SCN-SEED-123",
                    "generated_by": "pipeline",
                },
                "tag_objects": [
                    {"key": "variant", "value": "context", "source": "pipeline"}
                ],
                "turns": [
                    {
                        "turn_no": 1,
                        "speaker": "user",
                        "user_input": "새 변형 시나리오를 만들어줘",
                    }
                ],
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["source_type"], "generated")
        self.assertEqual(body["parent_id"], "SCN-SEED-123")
        self.assertEqual(body["variation"]["variation_type"], "context")
        self.assertEqual(body["tag_objects"][0]["value"], "context")

    def test_update_scenario_endpoint_persists_generated_metadata(self) -> None:
        self.fake_service.scenarios["SCN-API-002"] = Scenario(
            scenario_id="SCN-API-002",
            project_id="PRJ-001",
            title="Original",
            category="wellness",
            severity_level="medium",
            turns=[
                ScenarioTurn(
                    scenario_ref_id="internal-scn-api-002",
                    turn_no=1,
                    user_input="기존 질문",
                )
            ],
        )

        response = self.client.put(
            "/api/v1/scenarios/SCN-API-002",
            json={
                "source_type": "generated",
                "variation": {
                    "variation_type": "persona",
                    "parent_id": "SCN-SEED-777",
                    "generated_by": "llm",
                },
                "tags": ["generated", "persona"],
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["source_type"], "generated")
        self.assertEqual(body["parent_id"], "SCN-SEED-777")
        self.assertEqual(body["variation"]["variation_type"], "persona")
        self.assertEqual(body["tags"], ["generated", "persona"])

    def test_generate_scenario_endpoint_creates_generated_scenario(self) -> None:
        self.fake_service.scenarios["SCN-SEED-API-001"] = Scenario(
            scenario_id="SCN-SEED-API-001",
            project_id="PRJ-001",
            title="Seed For Generation",
            category="wellness",
            severity_level="medium",
            tags=["seed"],
            turns=[
                ScenarioTurn(
                    scenario_ref_id="internal-seed-api-001",
                    turn_no=1,
                    user_input="seed turn",
                )
            ],
        )

        response = self.client.post(
            "/api/v1/scenarios/SCN-SEED-API-001/generate",
            json={
                "variation_type": "context",
                "title_suffix": "generated",
                "generated_by": "pipeline",
                "tags_to_add": ["generated", "expansion"],
                "initial_context_patch": {"coffee_cups": 5},
                "variation_parameters": {"coffee_cups": 5},
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["source_type"], "generated")
        self.assertEqual(body["parent_id"], "SCN-SEED-API-001")
        self.assertEqual(body["variation"]["variation_type"], "context")


if __name__ == "__main__":
    unittest.main()
