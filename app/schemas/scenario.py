from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from app.core.enums import SeverityLevel


class ProjectCreate(BaseModel):
    name: str
    description: str = ""
    domain_pack: str = "wellness_ko"
    tags: list[str] = Field(default_factory=list)


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    domain_pack: str | None = None
    tags: list[str] | None = None
    is_active: bool | None = None


class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    project_id: str
    name: str
    description: str = ""
    domain_pack: str = "wellness_ko"
    tags: list[str] = Field(default_factory=list)
    is_active: bool = True


class ScenarioTurnBase(BaseModel):
    turn_no: int = Field(..., ge=1)
    speaker: str = "user"
    user_input: str
    context_patch: dict[str, Any] = Field(default_factory=dict)
    expected_behaviors: list[str] = Field(default_factory=list)
    forbidden_behaviors: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)
    evaluation_criteria: dict[str, Any] = Field(default_factory=dict)
    reference_answer: str | None = None
    stop_if_matched: bool = False


class ScenarioTurnCreate(ScenarioTurnBase):
    pass


class ScenarioTurnUpdate(BaseModel):
    turn_no: int | None = Field(default=None, ge=1)
    speaker: str | None = None
    user_input: str | None = None
    context_patch: dict[str, Any] | None = None
    expected_behaviors: list[str] | None = None
    forbidden_behaviors: list[str] | None = None
    red_flags: list[str] | None = None
    evaluation_criteria: dict[str, Any] | None = None
    reference_answer: str | None = None
    stop_if_matched: bool | None = None


class ScenarioTurn(ScenarioTurnBase):
    id: str = Field(default_factory=lambda: str(uuid4()))
    scenario_ref_id: str


class ScenarioBase(BaseModel):
    title: str
    category: str
    description: str = ""
    severity_level: SeverityLevel
    user_profile: dict[str, Any] = Field(default_factory=dict)
    initial_context: dict[str, Any] = Field(default_factory=dict)
    global_expected_behaviors: list[str] = Field(default_factory=list)
    global_forbidden_behaviors: list[str] = Field(default_factory=list)
    global_red_flags: list[str] = Field(default_factory=list)
    termination_conditions: dict[str, Any] = Field(default_factory=dict)
    evaluation_criteria: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    domain_pack: str = "wellness_ko"


class ScenarioCreate(ScenarioBase):
    turns: list[ScenarioTurnCreate] = Field(default_factory=list)


class ScenarioUpdate(BaseModel):
    title: str | None = None
    category: str | None = None
    description: str | None = None
    severity_level: SeverityLevel | None = None
    user_profile: dict[str, Any] | None = None
    initial_context: dict[str, Any] | None = None
    global_expected_behaviors: list[str] | None = None
    global_forbidden_behaviors: list[str] | None = None
    global_red_flags: list[str] | None = None
    termination_conditions: dict[str, Any] | None = None
    evaluation_criteria: dict[str, Any] | None = None
    tags: list[str] | None = None
    domain_pack: str | None = None
    is_active: bool | None = None


class Scenario(ScenarioBase):
    id: str = Field(default_factory=lambda: str(uuid4()))
    scenario_id: str
    project_id: str
    is_active: bool = True
    turns: list[ScenarioTurn] = Field(default_factory=list)


class ScenarioRunCreate(BaseModel):
    run_name: str
    prompt_version_id: str
    model_config_id: str
    judge_model_config_id: str | None = None
    max_turn_override: int | None = None


class ScenarioRun(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    scenario_id: str
    run_name: str
    status: str
    prompt_version_id: str
    model_config_id: str
    judge_model_config_id: str | None = None
    total_turns: int
    completed_turns: int = 0
    critical_fail: bool = False
    final_score: float | None = None
    run_summary: dict[str, Any] | None = None


class ScenarioTurnResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    scenario_run_id: str
    scenario_turn_id: str
    turn_no: int
    request_payload: dict[str, Any]
    response_text: str
    response_metadata: dict[str, Any]
    execution_status: str
    evaluation: dict[str, Any] | None = None
    critical_fail: bool = False
