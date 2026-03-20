"""add prompt default reference columns

Revision ID: 20260317_05
Revises: 20260317_04
Create Date: 2026-03-17 22:20:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260317_05"
down_revision = "20260317_04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("prompt_versions", sa.Column("default_model_config_id", sa.String(), nullable=True))
    op.add_column("prompt_versions", sa.Column("default_judge_model_config_id", sa.String(), nullable=True))
    op.add_column("prompt_versions", sa.Column("default_target_config_id", sa.String(), nullable=True))
    op.add_column("prompt_versions", sa.Column("default_eval_profile_id", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("prompt_versions", "default_eval_profile_id")
    op.drop_column("prompt_versions", "default_target_config_id")
    op.drop_column("prompt_versions", "default_judge_model_config_id")
    op.drop_column("prompt_versions", "default_model_config_id")
