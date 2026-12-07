"""add resumes.name, drop resumes.version

Each resume is now its own resume with a name the user picks (e.g. "SWE
resume"), unique per user ignoring case, instead of a numbered version of one
resume. Existing rows are named "Resume 1", "Resume 2"... from their version
(already unique per user), then the version column is dropped.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-06 16:44:21.440846

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Existing rows have no name yet: add the column as nullable, fill it in,
    # then make it required.
    op.add_column("resumes", sa.Column("name", sa.String(length=100), nullable=True))
    op.execute("UPDATE resumes SET name = 'Resume ' || version")
    op.alter_column("resumes", "name", nullable=False)
    op.create_index(
        "uq_resumes_user_name",
        "resumes",
        ["user_id", sa.literal_column("lower(name)")],
        unique=True,
        postgresql_where=sa.text("uploaded_at IS NOT NULL"),
    )
    # The name has been filled in from version, so version can go.
    op.drop_constraint("uq_resumes_user_id_version", "resumes", type_="unique")
    op.drop_column("resumes", "version")


def downgrade() -> None:
    """Downgrade schema."""
    # Give each user's resumes back numbers 1, 2, 3... in upload order.
    op.add_column("resumes", sa.Column("version", sa.Integer(), nullable=True))
    op.execute(
        """
        UPDATE resumes SET version = numbered.n
        FROM (
            SELECT id, row_number() OVER (PARTITION BY user_id ORDER BY created_at) AS n
            FROM resumes
        ) AS numbered
        WHERE resumes.id = numbered.id
        """
    )
    op.alter_column("resumes", "version", nullable=False)
    op.create_unique_constraint("uq_resumes_user_id_version", "resumes", ["user_id", "version"])
    op.drop_index("uq_resumes_user_name", table_name="resumes")
    op.drop_column("resumes", "name")
