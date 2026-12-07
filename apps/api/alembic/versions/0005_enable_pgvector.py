"""enable the pgvector extension

Phase 2 stores embeddings in vector columns. Enabling the extension in a
migration (instead of by hand) means every database, local, CI and Neon,
gets it the same way. No tables use it yet.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-07 10:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS vector")
