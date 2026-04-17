"""add bio to users (alice's branch)

Revision ID: 0003a_add_user_bio
Revises: 0002_add_role
Create Date: 2026-04-17 09:00:00.000000

Teaching notes
--------------
This migration is one half of a branch point. Both this file and
`0003b_add_document_tags` declare `down_revision = "0002_add_role"`,
meaning they share the same parent in the revision graph. That is how
branches form in Alembic: two revisions, same parent.

In a real project this happens when two developers are working on
parallel feature branches. Alice adds a `bio` column to `users`; Bob,
on a separate branch, adds `tags` to `documents`. Neither of them
knows about the other migration until the feature branches merge into
main. At that moment `alembic heads` returns TWO revisions and
`alembic upgrade head` becomes ambiguous.

The fix is a merge revision — see `0004_merge_bio_tags.py`.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003a_add_user_bio"
down_revision: Union[str, None] = "0002_add_role"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add a freeform `bio` column. Nullable — no backfill needed."""
    op.add_column(
        "users",
        sa.Column("bio", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "bio")
