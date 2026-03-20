from sqlalchemy import inspect, text

from app.db.base import Base
from app.db import models as _models  # noqa: F401
from app.db.session import engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    _ensure_compat_columns()


def _ensure_compat_columns() -> None:
    with engine.begin() as conn:
        inspector = inspect(conn)
        tables = set(inspector.get_table_names())

        if "scenarios" not in tables:
            scenario_columns = set()
        else:
            scenario_columns = {column["name"] for column in inspector.get_columns("scenarios")}

        if "scenarios" in tables:
            if "lifecycle_status" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN lifecycle_status VARCHAR DEFAULT 'draft'"))
            if "source_type" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN source_type VARCHAR DEFAULT 'seed'"))
            if "parent_id" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN parent_id VARCHAR"))
            if "variation" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN variation JSON"))
            if "tag_objects" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN tag_objects JSON"))
            if "persona" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN persona JSON"))
            if "context" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN context JSON"))
            if "schema_version" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN schema_version VARCHAR DEFAULT 'scenario.v2'"))
            if "created_at" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN created_at DATETIME"))
            if "updated_at" not in scenario_columns:
                conn.execute(text("ALTER TABLE scenarios ADD COLUMN updated_at DATETIME"))

        if "prompt_versions" in tables:
            prompt_columns = {column["name"] for column in inspector.get_columns("prompt_versions")}
            if "default_model_config_id" not in prompt_columns:
                conn.execute(text("ALTER TABLE prompt_versions ADD COLUMN default_model_config_id VARCHAR"))
            if "default_judge_model_config_id" not in prompt_columns:
                conn.execute(text("ALTER TABLE prompt_versions ADD COLUMN default_judge_model_config_id VARCHAR"))
            if "default_target_config_id" not in prompt_columns:
                conn.execute(text("ALTER TABLE prompt_versions ADD COLUMN default_target_config_id VARCHAR"))
            if "default_eval_profile_id" not in prompt_columns:
                conn.execute(text("ALTER TABLE prompt_versions ADD COLUMN default_eval_profile_id VARCHAR"))

        if "scenario_runs" in tables:
            scenario_run_columns = {column["name"] for column in inspector.get_columns("scenario_runs")}
            if "baseline_run_id" not in scenario_run_columns:
                conn.execute(text("ALTER TABLE scenario_runs ADD COLUMN baseline_run_id VARCHAR"))
            if "run_config_snapshot" not in scenario_run_columns:
                conn.execute(text("ALTER TABLE scenario_runs ADD COLUMN run_config_snapshot JSON"))
            if "target_config_id" not in scenario_run_columns:
                conn.execute(text("ALTER TABLE scenario_runs ADD COLUMN target_config_id VARCHAR"))
            if "eval_profile_id" not in scenario_run_columns:
                conn.execute(text("ALTER TABLE scenario_runs ADD COLUMN eval_profile_id VARCHAR"))
            if "created_at" not in scenario_run_columns:
                conn.execute(text("ALTER TABLE scenario_runs ADD COLUMN created_at DATETIME"))
            if "updated_at" not in scenario_run_columns:
                conn.execute(text("ALTER TABLE scenario_runs ADD COLUMN updated_at DATETIME"))
            if "started_at" not in scenario_run_columns:
                conn.execute(text("ALTER TABLE scenario_runs ADD COLUMN started_at DATETIME"))
            if "completed_at" not in scenario_run_columns:
                conn.execute(text("ALTER TABLE scenario_runs ADD COLUMN completed_at DATETIME"))

        if "test_runs" in tables:
            test_run_columns = {column["name"] for column in inspector.get_columns("test_runs")}
            if "target_config_id" not in test_run_columns:
                conn.execute(text("ALTER TABLE test_runs ADD COLUMN target_config_id VARCHAR"))
            if "eval_profile_id" not in test_run_columns:
                conn.execute(text("ALTER TABLE test_runs ADD COLUMN eval_profile_id VARCHAR"))
            if "created_at" not in test_run_columns:
                conn.execute(text("ALTER TABLE test_runs ADD COLUMN created_at DATETIME"))
            if "updated_at" not in test_run_columns:
                conn.execute(text("ALTER TABLE test_runs ADD COLUMN updated_at DATETIME"))
            if "started_at" not in test_run_columns:
                conn.execute(text("ALTER TABLE test_runs ADD COLUMN started_at DATETIME"))
            if "completed_at" not in test_run_columns:
                conn.execute(text("ALTER TABLE test_runs ADD COLUMN completed_at DATETIME"))
