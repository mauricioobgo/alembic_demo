"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-16 09:00:00.000000

Notes for readers
-----------------
This migration creates the initial `users` and `documents` tables. Two
things are worth pointing out.

First, there is no schema name anywhere in this file. We do not say
`mdr_dev.users` or `mdr_qa.users`; we just say `users`. The schema is
selected at runtime by `env.py`, which issues a `SET search_path` against
the connection before this code runs. That is what lets us run the very
same migration file against three different PostgreSQL schemas.

Second, constraint and index names use the naming convention we defined
on `SQLModel.metadata` in `app/models.py`. If you diff this file against
what autogenerate produces later, the constraint names will stay stable
as long as you keep the naming convention in sync.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers, read by Alembic.
revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the baseline schema."""

    # Users table. Notice that `id` is a straightforward INTEGER primary
    # key; in a real project you might prefer a UUID or BIGINT — the
    # important thing is that the choice lives in one place (your models)
    # and Alembic faithfully reflects it here.
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_index(
        op.f("ix_users_email"),
        "users",
        ["email"],
        unique=True,
    )

    # Documents table. The `owner_id` foreign key is named via the same
    # naming convention, which keeps the SQL output identical across
    # schemas and makes rollbacks predictable.
    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_documents")),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name=op.f("fk_documents_owner_id_users"),
        ),
    )
    op.create_index(
        op.f("ix_documents_owner_id"),
        "documents",
        ["owner_id"],
    )


def downgrade() -> None:
    """Tear down the baseline schema.

    Order matters: drop the dependent (documents) before the referent
    (users), otherwise PostgreSQL will refuse because of the FK.
    """
    op.drop_index(op.f("ix_documents_owner_id"), table_name="documents")
    op.drop_table("documents")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
