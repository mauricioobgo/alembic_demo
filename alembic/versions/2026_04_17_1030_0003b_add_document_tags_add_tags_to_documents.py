"""add tags to documents (bob's branch)

Revision ID: 0003b_add_document_tags
Revises: 0002_add_role
Create Date: 2026-04-17 10:30:00.000000

Teaching notes
--------------
The other half of the branch point. This revision also lists
`down_revision = "0002_add_role"`. Running `alembic heads` with both
this file and `0003a_add_user_bio.py` present will show two heads —
the telltale sign that a merge is needed.

On a real project, the two developers would discover this when their
feature branches both land in main. The resolution is not to change
either of these files (they are already committed history) but to add
a new merge revision whose `down_revision` is a tuple of both.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003b_add_document_tags"
down_revision: Union[str, None] = "0002_add_role"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add a `tags` column to documents, plus an index for lookups."""
    op.add_column(
        "documents",
        sa.Column("tags", sa.String(length=500), nullable=True),
    )
    op.create_index(
        op.f("ix_documents_tags"),
        "documents",
        ["tags"],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_documents_tags"), table_name="documents")
    op.drop_column("documents", "tags")
