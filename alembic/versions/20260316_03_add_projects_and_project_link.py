"""add projects and project link

Revision ID: 20260316_03
Revises: 20260316_02
Create Date: 2026-03-16 23:20:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260316_03"
down_revision = "20260316_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("project_id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("domain_pack", sa.String(), nullable=False),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_projects_project_id"), "projects", ["project_id"], unique=True)
    op.add_column("scenarios", sa.Column("project_id", sa.String(), nullable=True))
    op.create_index(op.f("ix_scenarios_project_id"), "scenarios", ["project_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_scenarios_project_id"), table_name="scenarios")
    op.drop_column("scenarios", "project_id")
    op.drop_index(op.f("ix_projects_project_id"), table_name="projects")
    op.drop_table("projects")
