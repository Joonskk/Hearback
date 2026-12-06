"""add resumes.uploaded_at

Adds a nullable uploaded_at column to resumes. It stays NULL until
POST /resumes/{id}/complete confirms the file is in S3.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-05 21:12:48.937244

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("resumes", sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("resumes", "uploaded_at")
