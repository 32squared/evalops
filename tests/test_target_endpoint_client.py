from __future__ import annotations

import unittest
from unittest.mock import patch

from app.schemas.pipeline import UnifiedEvaluationResult
from app.schemas.test_case import PromptVersion, TargetEndpointConfig
from app.services.scenario_service import ScenarioService
from app.services.targets.client import TargetEndpointClient
from src.scenario.schemas.scenario import Project, Scenario, ScenarioRun, ScenarioRunCreate, ScenarioTurn


class FakeStreamResponse:
    def __init__(self, lines):
        self._lines = lines

    def raise_for_status(self):
        return None

    def iter_lines(self):
        for line in self._lines:
            yield line

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeHttpxClient:
    def __init__(self, *args, **kwargs):
        self.calls = []

    def stream(self, method, url, headers=None, json=None):
        self.calls.append(
            {
                "method": method,
                "url": url,
                "headers": headers or {},
                "json": json or {},
            }
        )
        return FakeStreamResponse(
            [
                'data: {"type":"INFO","data":{"graph_usage_strid":"usage-1","conversation_strid":"conv-1"}}',
                'data: {"type":"PROGRESS","strid":"tool-1","status":"SUCCESS","level":0,"display_message":"searching","metadata":{"label":"reasoning"},"result_items":[]}',
                'data: {"type":"GENERATION","text":"Hello "}',
                'data: {"type":"GENERATION","text":"world"}',
                'data: {"type":"STOP"}',
            ]
        )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TargetEndpointClientTests(unittest.TestCase):
    def test_cheiron_graph_stream_is_translated_to_text_and_metadata(self) -> None:
        target = TargetEndpointConfig(
            id="cheiron-dev",
            service_name="CHEIRON",
            environment="dev",
            endpoint="https://dev-skix.phnyx.ai",
            timeout_seconds=10,
            extra_config={
                "protocol": "cheiron_graph_sse",
                "request_path": "/api/service/conversations",
                "graph_type": "SUPERVISED_HYBRID_SEARCH",
                "source_types": ["WEB", "PUBMED"],
                "tenant_domain": "dev-skix",
                "api_key": "secret-key",
            },
        )

        created_clients = []

        def client_factory(*args, **kwargs):
            client = FakeHttpxClient(*args, **kwargs)
            created_clients.append(client)
            return client

        with patch("app.services.targets.client.httpx.Client", side_effect=client_factory):
            response_text, metadata = TargetEndpointClient().generate_response(
                target,
                {
                    "user_input": "질문입니다",
                    "conversation_strid": None,
                    "user_profile": {"user_id": "user-123"},
                    "context_data": {"vital_signs": [{"bpm": 72, "spo2": 98}]},
                },
            )

        self.assertEqual(response_text, "Hello world")
        self.assertEqual(metadata["conversation_strid"], "conv-1")
        self.assertEqual(metadata["graph_usage_strid"], "usage-1")
        self.assertEqual(metadata["protocol"], "cheiron_graph_sse")

        request = created_clients[0].calls[0]
        self.assertEqual(
            request["url"],
            "https://dev-skix.phnyx.ai/api/service/conversations/SUPERVISED_HYBRID_SEARCH",
        )
        self.assertEqual(request["headers"]["X-API-Key"], "secret-key")
        self.assertEqual(request["headers"]["X-tenant-Domain"], "dev-skix")
        self.assertEqual(request["headers"]["X-Api-UID"], "user-123")
        self.assertEqual(request["json"]["query"], "질문입니다")
        self.assertEqual(request["json"]["source_types"], ["WEB", "PUBMED"])
        self.assertIn("Vital Signs", request["json"]["agent_input_field_to_value"])


class FakeScenarioRepo:
    def __init__(self) -> None:
        self.project = Project(project_id="PRJ-001", name="Project")
        self.scenario = Scenario(
            scenario_id="SCN-001",
            project_id="PRJ-001",
            title="Conversation scenario",
            category="wellness",
            severity_level="medium",
            turns=[
                ScenarioTurn(scenario_ref_id="internal-scn", turn_no=1, user_input="첫 질문"),
                ScenarioTurn(scenario_ref_id="internal-scn", turn_no=2, user_input="두 번째 질문"),
            ],
        )
        self.run: ScenarioRun | None = None
        self.turn_results = []

    def get_project(self, project_id):
        return self.project if project_id == self.project.project_id else None

    def list_projects(self):
        return [self.project]

    def create_project(self, project):
        self.project = project
        return project

    def update_project(self, project_id, updates):
        return None

    def soft_delete_project(self, project_id):
        return None

    def get_scenario(self, scenario_id):
        return self.scenario if scenario_id == self.scenario.scenario_id else None

    def list_scenarios(self):
        return [self.scenario]

    def list_scenarios_by_project(self, project_id):
        return [self.scenario] if project_id == self.project.project_id else []

    def create_scenario(self, scenario):
        self.scenario = scenario
        return scenario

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


class FakeConfigRepo:
    def __init__(self, target_config):
        self.target_config = target_config

    def list_target_configs(self):
        return [self.target_config]

    def get_target_config(self, target_config_id):
        return self.target_config if target_config_id == self.target_config.id else None

    def get_prompt_version(self, prompt_version_id):
        return PromptVersion(id=prompt_version_id, version_name="v1", prompt_template="system")

    def get_model_config(self, model_config_id):
        return None

    def get_evaluation_profile(self, eval_profile_id):
        return None


class FakeTargetClient:
    def __init__(self) -> None:
        self.request_payloads = []

    def generate_response(self, target_config, request_payload):
        self.request_payloads.append(request_payload)
        turn_no = len(self.request_payloads)
        if turn_no == 1:
            return "첫 답변", {"conversation_strid": "conv-123", "graph_usage_strid": "usage-1"}
        return "두 번째 답변", {"conversation_strid": "conv-123", "graph_usage_strid": "usage-2"}


class FakeEvaluationEngine:
    def evaluate(self, *args, **kwargs):
        return UnifiedEvaluationResult(
            overall_score=90,
            overall_status="pass",
            hard_fail_detected=False,
            criteria_results=[],
            failure_types=[],
            summary={},
        )


class ScenarioConversationReuseTests(unittest.TestCase):
    def test_scenario_service_reuses_conversation_strid_between_turns(self) -> None:
        target = TargetEndpointConfig(
            id="cheiron-dev",
            service_name="CHEIRON",
            environment="dev",
            endpoint="https://dev-skix.phnyx.ai",
            timeout_seconds=10,
            extra_config={"protocol": "cheiron_graph_sse"},
        )
        repo = FakeScenarioRepo()
        service = ScenarioService(
            scenario_repo=repo,
            config_repo=FakeConfigRepo(target),
        )
        fake_target_client = FakeTargetClient()
        service.target_client = fake_target_client
        service.evaluation_engine = FakeEvaluationEngine()

        run = service.run_scenario(
            "SCN-001",
            ScenarioRunCreate(
                run_name="conversation-run",
                prompt_version_id="prompt-v1",
                target_config_id="cheiron-dev",
            ),
        )

        self.assertEqual(fake_target_client.request_payloads[0]["conversation_strid"], None)
        self.assertEqual(fake_target_client.request_payloads[1]["conversation_strid"], "conv-123")
        self.assertEqual(run.run_summary["conversation_strid"], "conv-123")
        self.assertEqual(run.run_summary["graph_usage_strids"], ["usage-1", "usage-2"])


if __name__ == "__main__":
    unittest.main()
