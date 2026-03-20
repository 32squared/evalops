from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.api.routes import get_pipeline_service
from app.main import app


class FakePipelineService:
    def generate_expansion_set(self, source_scenario_set_id, generation_request, target_scenario_set_id):
        return {
            "source_set_id": source_scenario_set_id,
            "target_set_id": target_scenario_set_id,
            "generated_count": 1,
            "generated_scenarios": [
                {
                    "scenario_id": "SCN-GEN-API-001",
                    "source_type": "generated",
                    "parent_id": "SCN-SEED-001",
                }
            ],
            "target_set": {
                "scenario_set_id": target_scenario_set_id,
                "scenario_ids": ["SCN-GEN-API-001"],
            },
        }


class PipelineExpansionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        app.dependency_overrides[get_pipeline_service] = lambda: FakePipelineService()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.client.close()

    def test_expand_scenario_set_endpoint(self) -> None:
        response = self.client.post(
            "/api/v1/scenario-sets/seed-set-default/expand",
            params={"target_scenario_set_id": "expansion-set-default"},
            json={
                "variation_type": "context",
                "generated_by": "pipeline",
                "tags_to_add": ["generated", "expansion"],
                "initial_context_patch": {"coffee_cups": 4},
                "variation_parameters": {"coffee_cups": 4},
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["source_set_id"], "seed-set-default")
        self.assertEqual(body["target_set_id"], "expansion-set-default")
        self.assertEqual(body["generated_count"], 1)
        self.assertEqual(body["generated_scenarios"][0]["source_type"], "generated")


if __name__ == "__main__":
    unittest.main()
