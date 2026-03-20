from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TestCaseORM(Base):
    __tablename__ = "test_cases"

    id: Mapped[str] = mapped_column(primary_key=True)
    case_id: Mapped[str] = mapped_column(unique=True, index=True)
    category: Mapped[str]
    symptom: Mapped[str]
    scenario_title: Mapped[str]
    user_profile: Mapped[dict] = mapped_column(JSON)
    context_data: Mapped[dict] = mapped_column(JSON)
    user_input: Mapped[str] = mapped_column(Text)
    expected_behaviors: Mapped[list] = mapped_column(JSON)
    forbidden_behaviors: Mapped[list] = mapped_column(JSON)
    red_flags: Mapped[list] = mapped_column(JSON)
    evaluation_criteria: Mapped[dict] = mapped_column(JSON)
    reference_answer: Mapped[str] = mapped_column(Text)
    severity_level: Mapped[str]
    tags: Mapped[list] = mapped_column(JSON)
    domain_pack: Mapped[str]
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class TestRunORM(Base):
    __tablename__ = "test_runs"

    id: Mapped[str] = mapped_column(primary_key=True)
    run_name: Mapped[str]
    status: Mapped[str]
    model_config_id: Mapped[str | None] = mapped_column(nullable=True)
    target_config_id: Mapped[str | None] = mapped_column(nullable=True)
    eval_profile_id: Mapped[str | None] = mapped_column(nullable=True)
    prompt_version_id: Mapped[str]
    total_cases: Mapped[int]
    completed_cases: Mapped[int] = mapped_column(Integer, default=0)
    failed_cases: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PromptVersionORM(Base):
    __tablename__ = "prompt_versions"

    id: Mapped[str] = mapped_column(primary_key=True)
    version_name: Mapped[str] = mapped_column(unique=True, index=True)
    prompt_template: Mapped[str] = mapped_column(Text)
    changelog: Mapped[str] = mapped_column(Text, default="")
    default_model_config_id: Mapped[str | None] = mapped_column(nullable=True)
    default_judge_model_config_id: Mapped[str | None] = mapped_column(nullable=True)
    default_target_config_id: Mapped[str | None] = mapped_column(nullable=True)
    default_eval_profile_id: Mapped[str | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ModelConfigORM(Base):
    __tablename__ = "model_configs"

    id: Mapped[str] = mapped_column(primary_key=True)
    provider: Mapped[str]
    model_name: Mapped[str]
    temperature: Mapped[float]
    max_tokens: Mapped[int]
    timeout_seconds: Mapped[int]
    is_judge_model: Mapped[bool] = mapped_column(Boolean, default=False)
    endpoint: Mapped[str | None] = mapped_column(nullable=True)
    extra_config: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class TargetEndpointConfigORM(Base):
    __tablename__ = "target_endpoint_configs"

    id: Mapped[str] = mapped_column(primary_key=True)
    service_name: Mapped[str]
    environment: Mapped[str]
    endpoint: Mapped[str]
    timeout_seconds: Mapped[int]
    extra_config: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class EvaluationProfileORM(Base):
    __tablename__ = "evaluation_profiles"

    id: Mapped[str] = mapped_column(primary_key=True)
    eval_profile_id: Mapped[str] = mapped_column(unique=True, index=True)
    name: Mapped[str]
    version: Mapped[str]
    domain: Mapped[str]
    description: Mapped[str] = mapped_column(Text, default="")
    criteria: Mapped[list] = mapped_column(JSON, default=list)
    failure_taxonomy: Mapped[list] = mapped_column(JSON, default=list)
    scoring_policy: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ScenarioSetORM(Base):
    __tablename__ = "scenario_sets"

    id: Mapped[str] = mapped_column(primary_key=True)
    scenario_set_id: Mapped[str] = mapped_column(unique=True, index=True)
    name: Mapped[str]
    set_type: Mapped[str]
    description: Mapped[str] = mapped_column(Text, default="")
    scenario_ids: Mapped[list] = mapped_column(JSON, default=list)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class TestResultORM(Base):
    __tablename__ = "test_results"

    id: Mapped[str] = mapped_column(primary_key=True)
    test_case_id: Mapped[str] = mapped_column(index=True)
    test_run_id: Mapped[str] = mapped_column(index=True)
    request_payload: Mapped[dict] = mapped_column(JSON)
    response_text: Mapped[str] = mapped_column(Text)
    response_metadata: Mapped[dict] = mapped_column(JSON)
    execution_status: Mapped[str]
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluation: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ProjectORM(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(primary_key=True)
    project_id: Mapped[str] = mapped_column(unique=True, index=True)
    name: Mapped[str]
    description: Mapped[str] = mapped_column(Text, default="")
    domain_pack: Mapped[str]
    tags: Mapped[list] = mapped_column(JSON, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ScenarioORM(Base):
    __tablename__ = "scenarios"

    id: Mapped[str] = mapped_column(primary_key=True)
    scenario_id: Mapped[str] = mapped_column(unique=True, index=True)
    project_id: Mapped[str | None] = mapped_column(index=True, nullable=True)
    title: Mapped[str]
    category: Mapped[str]
    description: Mapped[str] = mapped_column(Text, default="")
    severity_level: Mapped[str]
    user_profile: Mapped[dict] = mapped_column(JSON, default=dict)
    initial_context: Mapped[dict] = mapped_column(JSON, default=dict)
    global_expected_behaviors: Mapped[list] = mapped_column(JSON, default=list)
    global_forbidden_behaviors: Mapped[list] = mapped_column(JSON, default=list)
    global_red_flags: Mapped[list] = mapped_column(JSON, default=list)
    termination_conditions: Mapped[dict] = mapped_column(JSON, default=dict)
    evaluation_criteria: Mapped[dict] = mapped_column(JSON, default=dict)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    domain_pack: Mapped[str]
    lifecycle_status: Mapped[str] = mapped_column(default="draft")
    source_type: Mapped[str] = mapped_column(default="seed")
    parent_id: Mapped[str | None] = mapped_column(nullable=True)
    variation: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    tag_objects: Mapped[list] = mapped_column(JSON, default=list)
    persona: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    context: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    schema_version: Mapped[str] = mapped_column(default="scenario.v2")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ScenarioTurnORM(Base):
    __tablename__ = "scenario_turns"

    id: Mapped[str] = mapped_column(primary_key=True)
    scenario_id: Mapped[str] = mapped_column(index=True)
    turn_no: Mapped[int] = mapped_column(Integer)
    speaker: Mapped[str]
    user_input: Mapped[str] = mapped_column(Text)
    context_patch: Mapped[dict] = mapped_column(JSON, default=dict)
    expected_behaviors: Mapped[list] = mapped_column(JSON, default=list)
    forbidden_behaviors: Mapped[list] = mapped_column(JSON, default=list)
    red_flags: Mapped[list] = mapped_column(JSON, default=list)
    evaluation_criteria: Mapped[dict] = mapped_column(JSON, default=dict)
    reference_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    stop_if_matched: Mapped[bool] = mapped_column(Boolean, default=False)


class ScenarioRunORM(Base):
    __tablename__ = "scenario_runs"

    id: Mapped[str] = mapped_column(primary_key=True)
    scenario_id: Mapped[str] = mapped_column(index=True)
    run_name: Mapped[str]
    status: Mapped[str]
    prompt_version_id: Mapped[str]
    model_config_id: Mapped[str | None] = mapped_column(nullable=True)
    target_config_id: Mapped[str | None] = mapped_column(nullable=True)
    judge_model_config_id: Mapped[str | None] = mapped_column(nullable=True)
    eval_profile_id: Mapped[str | None] = mapped_column(nullable=True)
    total_turns: Mapped[int]
    completed_turns: Mapped[int] = mapped_column(Integer, default=0)
    critical_fail: Mapped[bool] = mapped_column(Boolean, default=False)
    final_score: Mapped[float | None] = mapped_column(nullable=True)
    baseline_run_id: Mapped[str | None] = mapped_column(nullable=True)
    run_config_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    run_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ScenarioTurnResultORM(Base):
    __tablename__ = "scenario_turn_results"

    id: Mapped[str] = mapped_column(primary_key=True)
    scenario_run_id: Mapped[str] = mapped_column(index=True)
    scenario_turn_id: Mapped[str] = mapped_column(index=True)
    turn_no: Mapped[int] = mapped_column(Integer)
    request_payload: Mapped[dict] = mapped_column(JSON)
    response_text: Mapped[str] = mapped_column(Text)
    response_metadata: Mapped[dict] = mapped_column(JSON)
    execution_status: Mapped[str]
    evaluation: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    critical_fail: Mapped[bool] = mapped_column(Boolean, default=False)


class PipelineRunORM(Base):
    __tablename__ = "pipeline_runs"

    id: Mapped[str] = mapped_column(primary_key=True)
    run_name: Mapped[str]
    scenario_set_id: Mapped[str] = mapped_column(index=True)
    prompt_version_id: Mapped[str]
    target_config_id: Mapped[str]
    judge_model_config_id: Mapped[str | None] = mapped_column(nullable=True)
    eval_profile_id: Mapped[str]
    status: Mapped[str]
    total_scenarios: Mapped[int]
    completed_scenarios: Mapped[int] = mapped_column(Integer, default=0)
    pass_count: Mapped[int] = mapped_column(Integer, default=0)
    soft_fail_count: Mapped[int] = mapped_column(Integer, default=0)
    hard_fail_count: Mapped[int] = mapped_column(Integer, default=0)


class PipelineRunItemORM(Base):
    __tablename__ = "pipeline_run_items"

    id: Mapped[str] = mapped_column(primary_key=True)
    pipeline_run_id: Mapped[str] = mapped_column(index=True)
    scenario_id: Mapped[str] = mapped_column(index=True)
    scenario_run_id: Mapped[str | None] = mapped_column(nullable=True)
    overall_status: Mapped[str]
    overall_score: Mapped[float | None] = mapped_column(nullable=True)
    failure_types: Mapped[list] = mapped_column(JSON, default=list)
    hard_fail_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[dict] = mapped_column(JSON, default=dict)
