"""add scenario metadata fields

Revision ID: 20260317_04
Revises: 20260316_03
Create Date: 2026-03-17 14:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260317_04"
down_revision = "20260316_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("scenarios", sa.Column("source_type", sa.String(), nullable=False, server_default="seed"))
    op.add_column("scenarios", sa.Column("parent_id", sa.String(), nullable=True))
    op.add_column("scenarios", sa.Column("variation", sa.JSON(), nullable=True))
    op.add_column("scenarios", sa.Column("tag_objects", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("scenarios", sa.Column("persona", sa.JSON(), nullable=True))
    op.add_column("scenarios", sa.Column("context", sa.JSON(), nullable=True))
    op.add_column(
        "scenarios",
        sa.Column("schema_version", sa.String(), nullable=False, server_default="scenario.v2"),
    )
    op.add_column("scenarios", sa.Column("created_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("scenarios", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("scenarios", "updated_at")
    op.drop_column("scenarios", "created_at")
    op.drop_column("scenarios", "schema_version")
    op.drop_column("scenarios", "context")
    op.drop_column("scenarios", "persona")
    op.drop_column("scenarios", "tag_objects")
    op.drop_column("scenarios", "variation")
    op.drop_column("scenarios", "parent_id")
    op.drop_column("scenarios", "source_type")
