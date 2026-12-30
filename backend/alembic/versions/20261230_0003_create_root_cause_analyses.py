"""Create persisted root-cause analysis history.

Revision ID: 20261230_0003
Revises: 20261230_0002
Create Date: 2026-12-30
"""

from alembic import op
import sqlalchemy as sa

revision = "20261230_0003"
down_revision = "20261230_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "root_cause_analyses",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=40), nullable=False),
        sa.Column("model", sa.String(length=120), nullable=False),
        sa.Column("summary", sa.String(length=2000), nullable=False),
        sa.Column("observed_facts", sa.JSON(), nullable=False),
        sa.Column("hypotheses", sa.JSON(), nullable=False),
        sa.Column("recommended_actions", sa.JSON(), nullable=False),
        sa.Column("limitations", sa.JSON(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_root_cause_analyses_incident_id",
        "root_cause_analyses",
        ["incident_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_root_cause_analyses_incident_id", table_name="root_cause_analyses")
    op.drop_table("root_cause_analyses")
