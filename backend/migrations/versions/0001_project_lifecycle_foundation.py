"""project lifecycle foundation

Revision ID: 0001_project_lifecycle_foundation
Revises:
Create Date: 2026-05-06
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "0001_project_lifecycle_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("studio_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=256), nullable=False),
        sa.Column("studio_label", sa.String(length=256), nullable=True),
        sa.Column("icon", sa.String(length=128), nullable=True),
        sa.Column("start_month", sa.String(length=7), nullable=True),
        sa.Column("month_count", sa.Integer(), nullable=True),
        sa.Column("target_release_date", sa.String(length=7), nullable=True),
        sa.Column("platforms", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("point_people", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("multi_currency", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("alt_currency", sa.String(length=8), nullable=True),
        sa.Column("creation_path", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_by", sa.String(length=64), nullable=True),
        sa.Column("deletion_reason", sa.String(length=512), nullable=True),
        sa.Column("purge_eligible_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_by", sa.String(length=64), nullable=False),
    )

    op.create_table(
        "contracted_budget_summaries",
        sa.Column("project_id", sa.String(length=64), sa.ForeignKey("projects.id"), primary_key=True),
        sa.Column("development_costs", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("porting_costs", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("external_costs", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("reserve", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("contingency", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("marketing", sa.Numeric(14, 2), nullable=False, server_default="0"),
    )

    op.create_table(
        "budget_import_rows",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("project_id", sa.String(length=64), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("section_id", sa.String(length=128), nullable=False),
        sa.Column("subsection_id", sa.String(length=128), nullable=False),
        sa.Column("role_or_item_label", sa.String(length=256), nullable=False),
        sa.Column("department_or_category", sa.String(length=128), nullable=True),
        sa.Column("person_name", sa.String(length=128), nullable=True),
        sa.Column("period_values", sa.JSON(), nullable=False),
        sa.Column("target_mode", sa.String(length=16), nullable=False),
    )

    op.create_table(
        "project_retirement_audits",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("project_id", sa.String(length=64), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("actor_id", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=512), nullable=False),
        sa.Column("snapshot_ref", sa.String(length=256), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("project_retirement_audits")
    op.drop_table("budget_import_rows")
    op.drop_table("contracted_budget_summaries")
    op.drop_table("projects")
