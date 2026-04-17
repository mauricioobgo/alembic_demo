"""merge alice's bio and bob's tags

Revision ID: 0004_merge_bio_tags
Revises: 0003a_add_user_bio, 0003b_add_document_tags
Create Date: 2026-04-17 14:00:00.000000

Teaching notes
--------------
This is a *merge revision*. It was produced by running:

    alembic merge -m "merge alice's bio and bob's tags" \\
        0003a_add_user_bio 0003b_add_document_tags

Two things make this file special.

First, `down_revision` is a tuple of TWO revision ids, not a single
string. That is how Alembic encodes a merge in the graph: the merge
node has two parents. After this revision exists, `alembic heads`
returns exactly one revision again — 0004 — and `alembic upgrade
head` becomes unambiguous.

Second, the `upgrade()` and `downgrade()` functions are empty. This
is intentional: both parents (0003a and 0003b) already carry their
own schema changes. The merge exists purely to rejoin the graph, not
to alter anything further. If you ever need to do additional work
specifically BECAUSE of the merge — say, create an index that spans
columns added by both parents — you would add those ops here.

Practical tip: never edit a merge revision after it has been applied
anywhere. If you need to add more changes after a merge, add a new
revision that descends from this one instead.
"""

from typing import Sequence, Union

from alembic import op


revision: str = "0004_merge_bio_tags"
# NOTE: this is a tuple, not a single string — that is what makes it a merge.
down_revision: Union[tuple, None] = (
    "0003a_add_user_bio",
    "0003b_add_document_tags",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Merge revisions typically have no schema changes of their own.
    pass


def downgrade() -> None:
    pass
