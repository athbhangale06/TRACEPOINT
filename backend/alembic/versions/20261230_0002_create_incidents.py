"""Create incident lifecycle and evidence tables.

Revision ID: 20261230_0002
Revises: 20261229_0001
Create Date: 2026-12-30
"""

from alembic import op
import sqlalchemy as sa

revision = "20261230_0002"
down_revision = "20261229_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "incidents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("correlation_key", sa.String(length=180), nullable=False),
        sa.Column("detection_type", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("service_name", sa.String(length=120), nullable=False),
        sa.Column("environment", sa.String(length=80), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("occurrences", sa.Integer(), nullable=False),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("correlation_key", name="uq_incidents_correlation_key"),
    )
    op.create_index("ix_incidents_status_last_seen", "incidents", ["status", "last_seen"])
    op.create_index("ix_incidents_service_last_seen", "incidents", ["service_name", "last_seen"])

    op.create_table(
        "incident_evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("log_id", sa.Uuid(), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["log_id"], ["log_entries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("incident_id", "log_id", name="uq_incident_evidence_incident_log"),
    )
    op.create_index("ix_incident_evidence_log_id", "incident_evidence", ["log_id"])


def downgrade() -> None:
    op.drop_index("ix_incident_evidence_log_id", table_name="incident_evidence")
    op.drop_table("incident_evidence")
    op.drop_index("ix_incidents_service_last_seen", table_name="incidents")
    op.drop_index("ix_incidents_status_last_seen", table_name="incidents")
    op.drop_table("incidents")
