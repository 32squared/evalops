"""add run timestamp fields

Revision ID: 20260318_06
Revises: 20260317_05
Create Date: 2026-03-18 11:20:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260318_06"
down_revision = "20260317_05"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table_name in ("test_runs", "scenario_runs"):
        op.add_column(table_name, sa.Column("created_at", sa.DateTime(timezone=True), nullable=True))
        op.add_column(table_name, sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))
        op.add_column(table_name, sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))
        op.add_column(table_name, sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    for table_name in ("scenario_runs", "test_runs"):
        op.drop_column(table_name, "completed_at")
        op.drop_column(table_name, "started_at")
        op.drop_column(table_name, "updated_at")
        op.drop_column(table_name, "created_at")
