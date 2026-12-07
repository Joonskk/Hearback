"""add resumes.extracted_text and parse_error

extracted_text keeps the text pulled out of the PDF (reused for search in
Phase 2). parse_error says why parsing failed when parse_status is "failed".

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-06 12:46:53.900596

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("resumes", sa.Column("extracted_text", sa.Text(), nullable=True))
    op.add_column("resumes", sa.Column("parse_error", sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("resumes", "parse_error")
    op.drop_column("resumes", "extracted_text")
