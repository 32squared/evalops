from __future__ import annotations

import json
import os
import time
from typing import Any

import httpx

from app.schemas.test_case import TargetConnectionTestResponse, TargetEndpointConfig


class TargetEndpointClient:
    """Target system adapter for generic JSON and CHEIRON/KAIRON SSE endpoints."""

    def generate_response(
        self,
        target_config: TargetEndpointConfig,
        request_payload: dict[str, Any],
    ) -> tuple[str, dict[str, Any]]:
        protocol = self._resolve_protocol(target_config)
        if protocol == "cheiron_graph_sse":
            return self._generate_cheiron_graph_response(target_config, request_payload)

        started_at = time.perf_counter()
        url = self._resolve_endpoint(target_config)
        headers = self._build_headers(target_config)
        payload = self._build_payload(target_config, request_payload)

        with httpx.Client(timeout=target_config.timeout_seconds) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

        response_text = self._extract_response_text(data)
        return response_text, {
            "service_name": target_config.service_name,
            "environment": target_config.environment,
            "endpoint": url,
            "latency_ms": round((time.perf_counter() - started_at) * 1000, 2),
            "raw_response_keys": sorted(data.keys()),
        }

    def test_connection(self, target_config: TargetEndpointConfig) -> TargetConnectionTestResponse:
        payload = {
            "message": "connection test",
            "user_input": "connection test",
            "context_data": {},
            "user_profile": {"user_id": "connection-test"},
        }
        try:
            response_text, metadata = self.generate_response(target_config, payload)
            return TargetConnectionTestResponse(
                success=True,
                service_name=target_config.service_name,
                environment=target_config.environment,
                endpoint=metadata.get("endpoint"),
                preview=response_text[:300],
                metadata=metadata,
            )
        except Exception as exc:  # noqa: BLE001
            return TargetConnectionTestResponse(
                success=False,
                service_name=target_config.service_name,
                environment=target_config.environment,
                endpoint=self._resolve_endpoint(target_config),
                error_message=str(exc),
            )

    def _generate_cheiron_graph_response(
        self,
        target_config: TargetEndpointConfig,
        request_payload: dict[str, Any],
    ) -> tuple[str, dict[str, Any]]:
        started_at = time.perf_counter()
        url = self._resolve_cheiron_endpoint(target_config)
        headers = self._build_cheiron_headers(target_config, request_payload)
        payload = self._build_cheiron_payload(target_config, request_payload)
        events: list[dict[str, Any]] = []

        with httpx.Client(timeout=target_config.timeout_seconds) as client:
            with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line:
                        continue
                    if isinstance(line, bytes):
                        line = line.decode("utf-8", errors="replace")
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if not raw:
                        continue
                    event = json.loads(raw)
                    if isinstance(event, dict):
                        events.append(event)

        response_text, stream_metadata = self._parse_cheiron_stream(events)
        latency_ms = round((time.perf_counter() - started_at) * 1000, 2)
        return response_text, {
            "service_name": target_config.service_name,
            "environment": target_config.environment,
            "endpoint": url,
            "protocol": "cheiron_graph_sse",
            "latency_ms": latency_ms,
            "request_graph_type": payload.get("_graph_type"),
            "request_source_types": payload.get("source_types", []),
            **stream_metadata,
        }

    @staticmethod
    def _resolve_protocol(target_config: TargetEndpointConfig) -> str:
        extra = target_config.extra_config or {}
        protocol = str(extra.get("protocol") or "").strip().lower()
        if protocol:
            return protocol

        service_name = (target_config.service_name or "").strip().lower()
        if service_name in {"cheiron", "kairon"}:
            return "cheiron_graph_sse"
        return "generic_json"

    @staticmethod
    def _build_payload(target_config: TargetEndpointConfig, request_payload: dict[str, Any]) -> dict[str, Any]:
        extra = target_config.extra_config or {}
        mode = str(extra.get("payload_mode") or "passthrough").strip().lower()
        if mode == "wrapped":
            input_key = str(extra.get("input_key") or "input")
            return {
                input_key: request_payload,
                **{
                    key: value
                    for key, value in extra.items()
                    if key not in {"payload_mode", "input_key", "request_path", "api_key", "api_key_env", "headers", "auth_header", "auth_scheme"}
                },
            }
        return request_payload

    @staticmethod
    def _resolve_cheiron_endpoint(target_config: TargetEndpointConfig) -> str:
        endpoint = (target_config.endpoint or "").strip().rstrip("/")
        if not endpoint:
            raise ValueError("Target endpoint is required.")

        extra = target_config.extra_config or {}
        request_path = str(extra.get("request_path") or "/api/service/conversations").strip()
        graph_type = str(extra.get("graph_type") or "SUPERVISED_HYBRID_SEARCH").strip()
        return f"{endpoint}/{request_path.strip('/').rstrip('/')}/{graph_type}"

    def _build_cheiron_headers(
        self,
        target_config: TargetEndpointConfig,
        request_payload: dict[str, Any],
    ) -> dict[str, str]:
        extra = target_config.extra_config or {}
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }

        api_key = self._resolve_api_key(target_config)
        if api_key:
            headers["X-API-Key"] = api_key

        tenant_domain = self._resolve_extra_value(extra, "tenant_domain")
        if tenant_domain:
            headers["X-tenant-Domain"] = tenant_domain

        api_uid = (
            request_payload.get("api_uid")
            or self._extract_user_id(request_payload.get("user_profile") or {})
            or self._resolve_extra_value(extra, "api_uid")
        )
        if api_uid:
            headers["X-Api-UID"] = api_uid

        custom_headers = extra.get("headers") or {}
        if isinstance(custom_headers, dict):
            headers.update({str(key): str(value) for key, value in custom_headers.items()})
        return headers

    def _build_cheiron_payload(
        self,
        target_config: TargetEndpointConfig,
        request_payload: dict[str, Any],
    ) -> dict[str, Any]:
        extra = target_config.extra_config or {}
        source_types = request_payload.get("source_types") or extra.get("source_types") or ["WEB", "PUBMED"]
        body: dict[str, Any] = {
            "_graph_type": str(extra.get("graph_type") or "SUPERVISED_HYBRID_SEARCH"),
            "query": request_payload.get("query") or request_payload.get("user_input") or request_payload.get("message"),
            "conversation_strid": request_payload.get("conversation_strid"),
            "source_types": source_types,
        }

        agent_strid = request_payload.get("agent_strid") or extra.get("agent_strid")
        if agent_strid:
            body["agent_strid"] = agent_strid

        agent_inputs = self._build_cheiron_agent_inputs(target_config, request_payload)
        if agent_inputs:
            body["agent_input_field_to_value"] = agent_inputs

        if not body["query"]:
            raise ValueError("CHEIRON conversation endpoint requires query/user_input.")
        return body

    def _build_cheiron_agent_inputs(
        self,
        target_config: TargetEndpointConfig,
        request_payload: dict[str, Any],
    ) -> dict[str, Any]:
        extra = target_config.extra_config or {}
        context_data = request_payload.get("context_data") or {}
        user_profile = request_payload.get("user_profile") or {}

        agent_inputs: dict[str, Any] = {}
        if isinstance(extra.get("agent_input_field_to_value"), dict):
            agent_inputs.update(extra["agent_input_field_to_value"])
        if isinstance(request_payload.get("agent_input_field_to_value"), dict):
            agent_inputs.update(request_payload["agent_input_field_to_value"])

        vital_signs = context_data.get("vital_signs") or context_data.get("vitals")
        if vital_signs and "Vital Signs" not in agent_inputs:
            agent_inputs["Vital Signs"] = json.dumps(vital_signs, ensure_ascii=False)

        air_quality = context_data.get("air_quality_score")
        if air_quality is not None and "Air Quality Score" not in agent_inputs:
            agent_inputs["Air Quality Score"] = str(air_quality)

        profile_json = user_profile if isinstance(user_profile, dict) else {}
        if profile_json and extra.get("include_user_profile_as_agent_input"):
            agent_inputs.setdefault("User Profile", json.dumps(profile_json, ensure_ascii=False))

        return agent_inputs

    @staticmethod
    def _parse_cheiron_stream(events: list[dict[str, Any]]) -> tuple[str, dict[str, Any]]:
        generation_parts: list[str] = []
        progress_events: list[dict[str, Any]] = []
        info_events: list[dict[str, Any]] = []
        error_messages: list[str] = []
        follow_ups: list[dict[str, Any]] = []
        conversation_strid: str | None = None
        graph_usage_strid: str | None = None
        search_results_count = 0
        stop_received = False

        for event in events:
            event_type = str(event.get("type") or "").upper()
            if event_type == "GENERATION":
                generation_parts.append(str(event.get("text") or ""))
                continue
            if event_type == "INFO":
                info_events.append(event)
                data = event.get("data") or {}
                if isinstance(data, dict):
                    conversation_strid = (
                        data.get("conversation_strid")
                        or data.get("converstation_strid")
                        or conversation_strid
                    )
                    graph_usage_strid = data.get("graph_usage_strid") or graph_usage_strid
                    search_results = data.get("search_results") or []
                    if isinstance(search_results, list):
                        search_results_count += len(search_results)
                    result_follow_ups = data.get("follow_ups") or []
                    if isinstance(result_follow_ups, list):
                        follow_ups.extend(item for item in result_follow_ups if isinstance(item, dict))
                continue
            if event_type == "PROGRESS":
                progress_events.append(
                    {
                        "strid": event.get("strid"),
                        "status": event.get("status"),
                        "level": event.get("level"),
                        "display_message": event.get("display_message"),
                        "metadata": event.get("metadata"),
                        "result_items_count": len(event.get("result_items") or []),
                    }
                )
                continue
            if event_type == "ERROR":
                error_messages.append(str(event.get("message") or "Unknown CHEIRON stream error"))
                continue
            if event_type == "STOP":
                stop_received = True

        response_text = "".join(generation_parts).strip()
        if not response_text and error_messages:
            raise ValueError("; ".join(error_messages))
        if not response_text and follow_ups:
            response_text = "\n".join(str(item.get("query") or "").strip() for item in follow_ups if item.get("query")).strip()
        if not response_text:
            raise ValueError("CHEIRON stream did not emit generation text.")

        return response_text, {
            "conversation_strid": conversation_strid,
            "graph_usage_strid": graph_usage_strid,
            "search_results_count": search_results_count,
            "follow_ups": follow_ups,
            "progress_events": progress_events,
            "stream_event_count": len(events),
            "info_event_count": len(info_events),
            "progress_event_count": len(progress_events),
            "error_messages": error_messages,
            "stop_received": stop_received,
        }

    @staticmethod
    def _resolve_endpoint(target_config: TargetEndpointConfig) -> str:
        endpoint = (target_config.endpoint or "").strip()
        if not endpoint:
            raise ValueError("Target endpoint is required.")
        if endpoint.endswith("/"):
            endpoint = endpoint[:-1]
        request_path = str(target_config.extra_config.get("request_path") or "").strip()
        if request_path:
            return f"{endpoint}/{request_path.lstrip('/')}"
        return endpoint

    @staticmethod
    def _resolve_api_key(target_config: TargetEndpointConfig) -> str | None:
        extra = target_config.extra_config or {}
        if extra.get("api_key"):
            return str(extra["api_key"])
        if extra.get("api_key_env"):
            return os.getenv(str(extra["api_key_env"]))
        return None

    def _build_headers(self, target_config: TargetEndpointConfig) -> dict[str, str]:
        extra = target_config.extra_config or {}
        headers = {"Content-Type": "application/json"}
        api_key = self._resolve_api_key(target_config)
        auth_header = str(extra.get("auth_header") or "Authorization")
        auth_scheme = str(extra.get("auth_scheme") or "Bearer").strip()
        if api_key:
            headers[auth_header] = f"{auth_scheme} {api_key}".strip()
        custom_headers = extra.get("headers") or {}
        if isinstance(custom_headers, dict):
            headers.update({str(key): str(value) for key, value in custom_headers.items()})
        return headers

    @staticmethod
    def _resolve_extra_value(extra: dict[str, Any], key: str) -> str | None:
        if extra.get(key):
            return str(extra[key])
        env_key = extra.get(f"{key}_env")
        if env_key:
            return os.getenv(str(env_key))
        return None

    @staticmethod
    def _extract_user_id(user_profile: dict[str, Any]) -> str | None:
        candidate_keys = ["user_id", "uid", "member_id", "patient_id", "account_id"]
        for key in candidate_keys:
            value = user_profile.get(key)
            if value is not None and str(value).strip():
                return str(value).strip()
        return None

    @staticmethod
    def _extract_response_text(payload: dict[str, Any]) -> str:
        candidate_keys = [
            "response_text",
            "response",
            "answer",
            "message",
            "output",
            "result",
        ]
        for key in candidate_keys:
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
            if isinstance(value, dict):
                nested_text = value.get("text") or value.get("content")
                if isinstance(nested_text, str) and nested_text.strip():
                    return nested_text.strip()
        raise ValueError("Target endpoint response did not contain a readable response field.")
