from __future__ import annotations

import unittest
from unittest.mock import patch

from app.schemas.test_case import ModelConfig, TestCase
from app.services.llm.client import LLMClient


class _FakeResponse:
    status_code = 200

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {
            "choices": [
                {
                    "message": {
                        "content": "OK",
                    }
                }
            ],
            "usage": {"total_tokens": 12},
        }


class _FakeClient:
    last_verify = None

    def __init__(self, *args, **kwargs):
        _FakeClient.last_verify = kwargs.get("verify")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def post(self, url, headers=None, json=None):
        return _FakeResponse()


class LLMClientSslOptionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = LLMClient()
        self.model_config = ModelConfig(
            id="model-openai",
            provider="openai",
            model_name="gpt-4o-mini",
            endpoint="https://api.openai.com/v1",
            extra_config={"api_key": "test-key"},
        )
        self.test_case = TestCase(
            case_id="WELL-001",
            category="wellness",
            symptom="fatigue",
            scenario_title="sleep issue",
            user_profile={},
            context_data={},
            user_input="I am tired.",
            expected_behaviors=[],
            forbidden_behaviors=[],
            red_flags=[],
            evaluation_criteria={},
            reference_answer="",
            severity_level="low",
        )

    @patch("app.services.llm.client.httpx.Client", _FakeClient)
    def test_test_connection_respects_verify_ssl_false(self) -> None:
        config = self.model_config.model_copy(update={"extra_config": {"api_key": "test-key", "verify_ssl": False}})
        result = self.client.test_connection(config)

        self.assertTrue(result.success)
        self.assertFalse(_FakeClient.last_verify)

    @patch("app.services.llm.client.httpx.Client", _FakeClient)
    def test_generate_response_respects_ca_bundle_path(self) -> None:
        config = self.model_config.model_copy(
            update={"extra_config": {"api_key": "test-key", "ca_bundle_path": "C:/certs/company.pem"}}
        )

        response_text, metadata = self.client.generate_response(
            config,
            "You are helpful.",
            self.test_case,
        )

        self.assertEqual(response_text, "OK")
        self.assertEqual(_FakeClient.last_verify, "C:/certs/company.pem")
        self.assertEqual(metadata["model_name"], "gpt-4o-mini")


if __name__ == "__main__":
    unittest.main()
