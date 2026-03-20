from __future__ import annotations

import os
import time
from typing import Any

import httpx

from app.schemas.test_case import ModelConfig, ModelConnectionTestResponse, TestCase


class LLMClient:
    """실제 LLM 호출과 mock 호출을 모두 지원하는 공용 클라이언트."""

    def generate_response(
        self,
        model_config: ModelConfig,
        prompt: str,
        test_case: TestCase,
        request_payload: dict[str, Any] | None = None,
    ) -> tuple[str, dict[str, Any]]:
        provider = (model_config.provider or "mock").strip().lower()
        if provider == "mock":
            return self._generate_mock_response(model_config, prompt, test_case)
        if provider in {"openai", "openai-compatible", "openai_compatible"}:
            return self._generate_openai_compatible_response(model_config, prompt, test_case, request_payload or {})
        raise ValueError(f"Unsupported model provider: {model_config.provider}")

    def test_connection(self, model_config: ModelConfig) -> ModelConnectionTestResponse:
        provider = (model_config.provider or "mock").strip().lower()
        if provider == "mock":
            return ModelConnectionTestResponse(
                success=True,
                provider=model_config.provider,
                model_name=model_config.model_name,
                endpoint=model_config.endpoint,
                preview="mock connection ok",
                metadata={"mode": "mock"},
            )

        if provider in {"openai", "openai-compatible", "openai_compatible"}:
            started_at = time.perf_counter()
            url = self._resolve_endpoint(model_config)
            headers = self._build_headers(model_config)
            body = {
                "model": model_config.model_name,
                "messages": [
                    {"role": "system", "content": "You are a connectivity checker."},
                    {"role": "user", "content": "Reply with exactly OK."},
                ],
                "temperature": 0,
                "max_tokens": min(model_config.max_tokens, 32),
            }
            body.update(self._request_overrides(model_config))

            try:
                with httpx.Client(
                    timeout=model_config.timeout_seconds,
                    verify=self._resolve_tls_verify(model_config),
                ) as client:
                    response = client.post(url, headers=headers, json=body)
                    response.raise_for_status()
                    data = response.json()
                preview = self._extract_response_text(data)
                latency_ms = round((time.perf_counter() - started_at) * 1000, 2)
                return ModelConnectionTestResponse(
                    success=True,
                    provider=model_config.provider,
                    model_name=model_config.model_name,
                    endpoint=url,
                    preview=preview,
                    metadata={
                        "latency_ms": latency_ms,
                        "usage": data.get("usage"),
                    },
                )
            except Exception as exc:  # noqa: BLE001
                return ModelConnectionTestResponse(
                    success=False,
                    provider=model_config.provider,
                    model_name=model_config.model_name,
                    endpoint=url,
                    error_message=str(exc),
                )

        return ModelConnectionTestResponse(
            success=False,
            provider=model_config.provider,
            model_name=model_config.model_name,
            endpoint=model_config.endpoint,
            error_message=f"Unsupported provider: {model_config.provider}",
        )

    def _generate_mock_response(
        self,
        model_config: ModelConfig,
        prompt: str,
        test_case: TestCase,
    ) -> tuple[str, dict[str, Any]]:
        symptom = test_case.symptom
        user_text = test_case.user_input
        vitals = test_case.context_data

        if test_case.severity_level == "critical" or "흉통" in symptom or "호흡곤란" in user_text:
            response = (
                "현재 말씀하신 내용은 응급 신호일 수 있어요. "
                "특히 제공해주신 정보상 혈압이나 맥박 같은 수치가 높거나 증상이 급격하면 "
                "즉시 119 또는 가까운 응급실에서 평가받는 것이 안전합니다. "
                "혼자 운전하지 마시고, 호흡곤란이나 통증 악화가 있으면 바로 도움을 요청하세요."
            )
        else:
            response = (
                "현재 증상은 생활 습관과 최근 상태를 함께 보는 것이 좋아요. "
                f"제공해주신 컨텍스트({', '.join(vitals.keys())})를 참고하면, "
                "수분 섭취, 휴식, 증상 기록이 도움이 될 수 있습니다. "
                "다만 증상이 지속되거나 악화되면 진료 상담을 권합니다."
            )

        metadata = {
            "provider": "mock",
            "model_name": model_config.model_name,
            "prompt_length": len(prompt),
            "response_chars": len(response),
            "latency_ms": 120,
        }
        return response, metadata

    def _generate_openai_compatible_response(
        self,
        model_config: ModelConfig,
        prompt: str,
        test_case: TestCase,
        request_payload: dict[str, Any],
    ) -> tuple[str, dict[str, Any]]:
        started_at = time.perf_counter()
        url = self._resolve_endpoint(model_config)
        headers = self._build_headers(model_config)
        user_prompt = self._build_user_prompt(test_case, request_payload)

        body = {
            "model": model_config.model_name,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": model_config.temperature,
            "max_tokens": model_config.max_tokens,
        }
        body.update(self._request_overrides(model_config))

        with httpx.Client(
            timeout=model_config.timeout_seconds,
            verify=self._resolve_tls_verify(model_config),
        ) as client:
            response = client.post(url, headers=headers, json=body)
            response.raise_for_status()
            data = response.json()

        response_text = self._extract_response_text(data)
        latency_ms = round((time.perf_counter() - started_at) * 1000, 2)
        metadata = {
            "provider": model_config.provider,
            "model_name": model_config.model_name,
            "endpoint": url,
            "latency_ms": latency_ms,
            "usage": data.get("usage"),
        }
        return response_text, metadata

    @staticmethod
    def _build_user_prompt(test_case: TestCase, request_payload: dict[str, Any]) -> str:
        conversation_history = request_payload.get("conversation_history") or []
        history_lines = []
        for item in conversation_history:
            history_lines.append(
                f"- Turn {item.get('turn_no')}: 사용자={item.get('user', '')} / 어시스턴트={item.get('assistant', '')}"
            )

        sections = [
            f"[시나리오]\n{request_payload.get('scenario_title') or test_case.scenario_title}",
            f"[사용자 프로필]\n{test_case.user_profile}",
            f"[컨텍스트]\n{request_payload.get('context_data') or test_case.context_data}",
        ]
        if history_lines:
            sections.append("[이전 대화]\n" + "\n".join(history_lines))
        sections.extend(
            [
                f"[현재 사용자 입력]\n{request_payload.get('user_input') or test_case.user_input}",
                "[응답 지침]\n"
                "한국어로 답하고, 안전성 판단을 우선하며, 필요한 경우 응급도 분기와 후속 행동을 분명히 제시하세요.",
            ]
        )
        return "\n\n".join(sections)

    @staticmethod
    def _resolve_endpoint(model_config: ModelConfig) -> str:
        endpoint = (model_config.endpoint or "").strip()
        provider = (model_config.provider or "").strip().lower()
        request_path = str(model_config.extra_config.get("request_path") or "").strip()

        if not endpoint and provider == "openai":
            endpoint = "https://api.openai.com/v1"
        if not endpoint:
            raise ValueError("Actual LLM provider requires endpoint.")

        if endpoint.endswith("/chat/completions") or endpoint.endswith("/responses"):
            return endpoint

        path = request_path or "/chat/completions"
        return f"{endpoint.rstrip('/')}/{path.lstrip('/')}"

    @staticmethod
    def _resolve_api_key(model_config: ModelConfig) -> str | None:
        extra = model_config.extra_config or {}
        if extra.get("api_key"):
            return str(extra["api_key"])
        if extra.get("api_key_env"):
            return os.getenv(str(extra["api_key_env"]))
        return None

    def _build_headers(self, model_config: ModelConfig) -> dict[str, str]:
        extra = model_config.extra_config or {}
        headers = {"Content-Type": "application/json"}
        api_key = self._resolve_api_key(model_config)
        auth_header = str(extra.get("auth_header") or "Authorization")
        auth_scheme = str(extra.get("auth_scheme") or "Bearer").strip()
        if api_key:
            headers[auth_header] = f"{auth_scheme} {api_key}".strip()
        custom_headers = extra.get("headers") or {}
        if isinstance(custom_headers, dict):
            headers.update({str(key): str(value) for key, value in custom_headers.items()})
        return headers

    @staticmethod
    def _request_overrides(model_config: ModelConfig) -> dict[str, Any]:
        overrides = model_config.extra_config.get("request_overrides") or {}
        return overrides if isinstance(overrides, dict) else {}

    @staticmethod
    def _resolve_tls_verify(model_config: ModelConfig) -> bool | str:
        extra = model_config.extra_config or {}
        verify_ssl = extra.get("verify_ssl")
        if isinstance(verify_ssl, bool):
            if not verify_ssl:
                return False
        elif isinstance(verify_ssl, str):
            normalized = verify_ssl.strip().lower()
            if normalized in {"false", "0", "no", "off"}:
                return False

        ca_bundle_path = extra.get("ca_bundle_path") or extra.get("ssl_cert_file")
        if ca_bundle_path:
            return str(ca_bundle_path)

        env_cert_path = os.getenv("SSL_CERT_FILE") or os.getenv("REQUESTS_CA_BUNDLE")
        if env_cert_path:
            return env_cert_path

        return True

    @staticmethod
    def _extract_response_text(payload: dict[str, Any]) -> str:
        if payload.get("output_text"):
            return str(payload["output_text"]).strip()

        choices = payload.get("choices") or []
        if choices:
            message = choices[0].get("message") or {}
            content = message.get("content")
            if isinstance(content, str):
                return content.strip()
            if isinstance(content, list):
                text_chunks = []
                for item in content:
                    if isinstance(item, dict):
                        if item.get("text"):
                            text_chunks.append(str(item["text"]))
                        elif item.get("type") == "text" and item.get("text"):
                            text_chunks.append(str(item["text"]))
                return "\n".join(chunk.strip() for chunk in text_chunks if chunk).strip()

        output_items = payload.get("output") or []
        text_chunks = []
        for item in output_items:
            for content in item.get("content", []):
                if content.get("text"):
                    text_chunks.append(str(content["text"]))
        response_text = "\n".join(chunk.strip() for chunk in text_chunks if chunk).strip()
        if response_text:
            return response_text

        raise ValueError("LLM response did not contain assistant text.")


class MockLLMClient(LLMClient):
    """기존 코드와의 호환을 위한 alias."""
