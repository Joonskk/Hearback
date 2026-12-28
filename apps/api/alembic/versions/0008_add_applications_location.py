"""add applications.location

Where the job is, as the user wrote it, such as "San Jose, CA". It's on the
application and not on the posting because postings are shared between users:
one user's correction must not change what another user sees.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-28 12:54:24.482586

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("applications", sa.Column("location", sa.String(length=200), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("applications", "location")
