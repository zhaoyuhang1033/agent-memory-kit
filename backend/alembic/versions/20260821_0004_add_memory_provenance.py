"""add memory extraction provenance

Revision ID: 20260821_0004
Revises: 20260820_0003
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260821_0004"
down_revision: str | None = "20260820_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Nullable fields keep memories created before provenance tracking readable.
    op.add_column("memories", sa.Column("extraction_job_id", sa.Uuid(), nullable=True))
    op.add_column("memories", sa.Column("source_message_ids", sa.JSON(), nullable=True))
    op.add_column("memories", sa.Column("reason", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("memories", "reason")
    op.drop_column("memories", "source_message_ids")
    op.drop_column("memories", "extraction_job_id")
