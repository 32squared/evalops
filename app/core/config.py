import os

from pydantic import BaseModel, Field


class Settings(BaseModel):
    app_name: str = "Wellness LLM Test Automation"
    app_version: str = "0.1.0"
    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./wellness_llm_test.db",
    )
    judge_temperature: float = Field(default=0.1, ge=0.0, le=0.2)
    rule_weight: float = Field(default=0.6, ge=0.0, le=1.0)
    judge_weight: float = Field(default=0.4, ge=0.0, le=1.0)


settings = Settings()
