"""add role to users

Revision ID: 0002_add_role
Revises: 0001_initial
Create Date: 2026-04-16 11:30:00.000000

Notes for readers
-----------------
This migration demonstrates the single most common kind of day-two change:
adding a column to an existing table. It also illustrates the expand /
contract pattern in its simplest form — we add the column with a safe
default so existing rows get a value, and we make it NOT NULL only after
the default has populated everything.

If the `users` table were huge and this were production, you would want
to split this into three steps across separate deploys: add as nullable,
backfill in the application, then tighten to NOT NULL in a later
migration. For teaching purposes, the single-step version below is clear
and correct.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_add_role"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add `role` to `users`, defaulting existing rows to 'member'."""
    # Step 1: add the column as NULLABLE with a server_default. The
    # server_default causes PostgreSQL to populate existing rows for us.
    op.add_column(
        "users",
        sa.Column(
            "role",
            sa.String(length=32),
            nullable=False,
            server_default="member",
        ),
    )
    # Step 2: now that every row has a value, we could drop the server
    # default if we want the application layer to own the default going
    # forward. This is optional but it is a common pattern — it forces
    # every future insert to go through the app's validation.
    op.alter_column("users", "role", server_default=None)


def downgrade() -> None:
    """Remove the `role` column."""
    op.drop_column("users", "role")
