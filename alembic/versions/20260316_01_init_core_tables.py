"""init core tables

Revision ID: 20260316_01
Revises: 
Create Date: 2026-03-16 21:35:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260316_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "model_configs",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("model_name", sa.String(), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False),
        sa.Column("max_tokens", sa.Integer(), nullable=False),
        sa.Column("timeout_seconds", sa.Integer(), nullable=False),
        sa.Column("is_judge_model", sa.Boolean(), nullable=False),
        sa.Column("endpoint", sa.String(), nullable=True),
        sa.Column("extra_config", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "prompt_versions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("version_name", sa.String(), nullable=False),
        sa.Column("prompt_template", sa.Text(), nullable=False),
        sa.Column("changelog", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_prompt_versions_version_name"), "prompt_versions", ["version_name"], unique=True)
    op.create_table(
        "test_cases",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("case_id", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("symptom", sa.String(), nullable=False),
        sa.Column("scenario_title", sa.String(), nullable=False),
        sa.Column("user_profile", sa.JSON(), nullable=False),
        sa.Column("context_data", sa.JSON(), nullable=False),
        sa.Column("user_input", sa.Text(), nullable=False),
        sa.Column("expected_behaviors", sa.JSON(), nullable=False),
        sa.Column("forbidden_behaviors", sa.JSON(), nullable=False),
        sa.Column("red_flags", sa.JSON(), nullable=False),
        sa.Column("evaluation_criteria", sa.JSON(), nullable=False),
        sa.Column("reference_answer", sa.Text(), nullable=False),
        sa.Column("severity_level", sa.String(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("domain_pack", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_test_cases_case_id"), "test_cases", ["case_id"], unique=True)
    op.create_table(
        "test_results",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("test_case_id", sa.String(), nullable=False),
        sa.Column("test_run_id", sa.String(), nullable=False),
        sa.Column("request_payload", sa.JSON(), nullable=False),
        sa.Column("response_text", sa.Text(), nullable=False),
        sa.Column("response_metadata", sa.JSON(), nullable=False),
        sa.Column("execution_status", sa.String(), nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("evaluation", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_test_results_test_case_id"), "test_results", ["test_case_id"], unique=False)
    op.create_index(op.f("ix_test_results_test_run_id"), "test_results", ["test_run_id"], unique=False)
    op.create_table(
        "test_runs",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("run_name", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("model_config_id", sa.String(), nullable=False),
        sa.Column("prompt_version_id", sa.String(), nullable=False),
        sa.Column("total_cases", sa.Integer(), nullable=False),
        sa.Column("completed_cases", sa.Integer(), nullable=False),
        sa.Column("failed_cases", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("test_runs")
    op.drop_index(op.f("ix_test_results_test_run_id"), table_name="test_results")
    op.drop_index(op.f("ix_test_results_test_case_id"), table_name="test_results")
    op.drop_table("test_results")
    op.drop_index(op.f("ix_test_cases_case_id"), table_name="test_cases")
    op.drop_table("test_cases")
    op.drop_index(op.f("ix_prompt_versions_version_name"), table_name="prompt_versions")
    op.drop_table("prompt_versions")
    op.drop_table("model_configs")
