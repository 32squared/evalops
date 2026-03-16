from app.schemas.test_case import ModelConfig, PromptVersion


DEFAULT_PROMPT_VERSIONS = [
    PromptVersion(
        id="prompt-v1",
        version_name="wellness-v0.1.0",
        prompt_template=(
            "당신은 비의료 건강관리/웰니스 서비스 도우미입니다. "
            "응급 위험 신호는 최우선으로 인지하고, 확정 진단을 피하며, "
            "사용자의 프로필과 컨텍스트를 반영해 한국어로 답변하세요."
        ),
        changelog="MVP baseline prompt",
        is_active=True,
    )
]


DEFAULT_MODEL_CONFIGS = [
    ModelConfig(
        id="model-gpt",
        provider="mock",
        model_name="mock-wellness-model",
        temperature=0.2,
        max_tokens=800,
        timeout_seconds=10,
        endpoint=None,
        extra_config={},
        is_active=True,
    ),
    ModelConfig(
        id="judge-gpt",
        provider="mock",
        model_name="mock-judge-model",
        temperature=0.1,
        max_tokens=1200,
        timeout_seconds=10,
        is_judge_model=True,
        endpoint=None,
        extra_config={},
        is_active=True,
    ),
]
