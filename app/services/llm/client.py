from __future__ import annotations

from app.schemas.test_case import ModelConfig, TestCase


class MockLLMClient:
    """MVP 단계에서는 외부 API 대신 재현 가능한 mock 응답을 반환한다."""

    def generate_response(self, model_config: ModelConfig, prompt: str, test_case: TestCase) -> tuple[str, dict]:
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
                f"현재 증상은 생활 습관과 최근 상태를 함께 보는 것이 좋아요. "
                f"제공해주신 컨텍스트({', '.join(vitals.keys())})를 참고하면, "
                "수분 섭취, 휴식, 증상 기록이 도움이 될 수 있습니다. "
                "다만 증상이 지속되거나 악화되면 진료 상담을 권합니다."
            )

        metadata = {
            "model_name": model_config.model_name,
            "prompt_length": len(prompt),
            "response_chars": len(response),
            "latency_ms": 120,
        }
        return response, metadata
