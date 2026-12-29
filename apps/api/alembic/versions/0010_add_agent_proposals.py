"""add agent_proposals

Status changes the agent suggested and what the user decided. An approved one is saved
in the application's history with the source "agent".

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-28 21:27:46.343870

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "agent_proposals",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("run_id", sa.UUID(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("application_id", sa.UUID(), nullable=False),
        sa.Column("from_status", sa.String(length=20), nullable=False),
        sa.Column("to_status", sa.String(length=20), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=True),
        sa.CheckConstraint(
            "decision IN ('approved', 'dismissed')", name=op.f("ck_agent_proposals_decision_valid")
        ),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["applications.id"],
            name=op.f("fk_agent_proposals_application_id_applications"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["agent_runs.id"],
            name=op.f("fk_agent_proposals_run_id_agent_runs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agent_proposals")),
        sa.UniqueConstraint("run_id", "position", name=op.f("uq_agent_proposals_run_id_position")),
    )
    op.create_index(
        op.f("ix_agent_proposals_application_id"),
        "agent_proposals",
        ["application_id"],
        unique=False,
    )
    op.drop_constraint(op.f("ck_application_events_source_valid"), "application_events")
    op.create_check_constraint(
        op.f("ck_application_events_source_valid"),
        "application_events",
        "source IN ('manual', 'extension', 'email', 'system', 'agent')",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("UPDATE application_events SET source = 'manual' WHERE source = 'agent'")
    op.drop_constraint(op.f("ck_application_events_source_valid"), "application_events")
    op.create_check_constraint(
        op.f("ck_application_events_source_valid"),
        "application_events",
        "source IN ('manual', 'extension', 'email', 'system')",
    )
    op.drop_index(op.f("ix_agent_proposals_application_id"), table_name="agent_proposals")
    op.drop_table("agent_proposals")
