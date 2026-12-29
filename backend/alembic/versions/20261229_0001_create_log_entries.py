"""Create the structured log entries table.

Revision ID: 20261229_0001
Revises:
Create Date: 2026-12-29
"""

from alembic import op
import sqlalchemy as sa

revision = "20261229_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "log_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("service_name", sa.String(length=120), nullable=False),
        sa.Column("environment", sa.String(length=80), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("trace_id", sa.String(length=128), nullable=True),
        sa.Column("span_id", sa.String(length=128), nullable=True),
        sa.Column("attributes", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_log_entries_severity", "log_entries", ["severity"])
    op.create_index("ix_log_entries_service_timestamp", "log_entries", ["service_name", "occurred_at"])
    op.create_index("ix_log_entries_severity_timestamp", "log_entries", ["severity", "occurred_at"])
    op.create_index("ix_log_entries_trace_id", "log_entries", ["trace_id"])


def downgrade() -> None:
    op.drop_index("ix_log_entries_trace_id", table_name="log_entries")
    op.drop_index("ix_log_entries_severity_timestamp", table_name="log_entries")
    op.drop_index("ix_log_entries_service_timestamp", table_name="log_entries")
    op.drop_index("ix_log_entries_severity", table_name="log_entries")
    op.drop_table("log_entries")
