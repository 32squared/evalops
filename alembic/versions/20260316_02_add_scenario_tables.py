"""add scenario tables

Revision ID: 20260316_02
Revises: 20260316_01
Create Date: 2026-03-16 22:15:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260316_02"
down_revision = "20260316_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scenarios",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("scenario_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity_level", sa.String(), nullable=False),
        sa.Column("user_profile", sa.JSON(), nullable=False),
        sa.Column("initial_context", sa.JSON(), nullable=False),
        sa.Column("global_expected_behaviors", sa.JSON(), nullable=False),
        sa.Column("global_forbidden_behaviors", sa.JSON(), nullable=False),
        sa.Column("global_red_flags", sa.JSON(), nullable=False),
        sa.Column("termination_conditions", sa.JSON(), nullable=False),
        sa.Column("evaluation_criteria", sa.JSON(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("domain_pack", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_scenarios_scenario_id"), "scenarios", ["scenario_id"], unique=True)

    op.create_table(
        "scenario_turns",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("scenario_id", sa.String(), nullable=False),
        sa.Column("turn_no", sa.Integer(), nullable=False),
        sa.Column("speaker", sa.String(), nullable=False),
        sa.Column("user_input", sa.Text(), nullable=False),
        sa.Column("context_patch", sa.JSON(), nullable=False),
        sa.Column("expected_behaviors", sa.JSON(), nullable=False),
        sa.Column("forbidden_behaviors", sa.JSON(), nullable=False),
        sa.Column("red_flags", sa.JSON(), nullable=False),
        sa.Column("evaluation_criteria", sa.JSON(), nullable=False),
        sa.Column("reference_answer", sa.Text(), nullable=True),
        sa.Column("stop_if_matched", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_scenario_turns_scenario_id"), "scenario_turns", ["scenario_id"], unique=False)

    op.create_table(
        "scenario_runs",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("scenario_id", sa.String(), nullable=False),
        sa.Column("run_name", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("prompt_version_id", sa.String(), nullable=False),
        sa.Column("model_config_id", sa.String(), nullable=False),
        sa.Column("judge_model_config_id", sa.String(), nullable=True),
        sa.Column("total_turns", sa.Integer(), nullable=False),
        sa.Column("completed_turns", sa.Integer(), nullable=False),
        sa.Column("critical_fail", sa.Boolean(), nullable=False),
        sa.Column("final_score", sa.Float(), nullable=True),
        sa.Column("run_summary", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_scenario_runs_scenario_id"), "scenario_runs", ["scenario_id"], unique=False)

    op.create_table(
        "scenario_turn_results",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("scenario_run_id", sa.String(), nullable=False),
        sa.Column("scenario_turn_id", sa.String(), nullable=False),
        sa.Column("turn_no", sa.Integer(), nullable=False),
        sa.Column("request_payload", sa.JSON(), nullable=False),
        sa.Column("response_text", sa.Text(), nullable=False),
        sa.Column("response_metadata", sa.JSON(), nullable=False),
        sa.Column("execution_status", sa.String(), nullable=False),
        sa.Column("evaluation", sa.JSON(), nullable=True),
        sa.Column("critical_fail", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_scenario_turn_results_scenario_run_id"),
        "scenario_turn_results",
        ["scenario_run_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_scenario_turn_results_scenario_turn_id"),
        "scenario_turn_results",
        ["scenario_turn_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_scenario_turn_results_scenario_turn_id"), table_name="scenario_turn_results")
    op.drop_index(op.f("ix_scenario_turn_results_scenario_run_id"), table_name="scenario_turn_results")
    op.drop_table("scenario_turn_results")
    op.drop_index(op.f("ix_scenario_runs_scenario_id"), table_name="scenario_runs")
    op.drop_table("scenario_runs")
    op.drop_index(op.f("ix_scenario_turns_scenario_id"), table_name="scenario_turns")
    op.drop_table("scenario_turns")
    op.drop_index(op.f("ix_scenarios_scenario_id"), table_name="scenarios")
    op.drop_table("scenarios")
