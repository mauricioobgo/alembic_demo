"""
SQLModel definitions — the single source of truth for the database schema.

Two teaching points are worth lingering on here.

First: the `MetaData` is configured with an explicit naming convention. If
you skip this, PostgreSQL and SQLAlchemy will assign random-looking names
to indexes and constraints, and Alembic's autogenerate will produce diffs
that look "real" but are actually just the same constraint with a different
auto-generated name. A naming convention makes migrations deterministic and
code-review-friendly.

Second: notice we never mention a schema name anywhere in this file. The
schema is injected at runtime by `env.py` when migrations run, and by the
engine setup in `db.py` when the app runs. Keeping schema-agnostic models
is what lets this codebase manage three schemas from one set of migrations.
"""

from datetime import datetime

from sqlalchemy import MetaData
from sqlmodel import Field, SQLModel


# A PostgreSQL-friendly naming convention. Each key is a constraint type
# and the value is a template SQLAlchemy uses to name it.
#   ix = index
#   uq = unique
#   ck = check
#   fk = foreign key
#   pk = primary key
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Replace SQLModel's default MetaData with one that uses our naming
# convention. SQLModel stores all registered tables on this object, and
# Alembic will later read from it to know what tables should exist.
SQLModel.metadata = MetaData(naming_convention=NAMING_CONVENTION)


class User(SQLModel, table=True):
    """A user of the platform."""

    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True, max_length=255)
    full_name: str = Field(max_length=255)
    # Added by migration 0002_add_role
    role: str = Field(default="member", max_length=32)
    # Added by migration 0003a_add_user_bio (alice's branch)
    bio: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Document(SQLModel, table=True):
    """A document owned by a user."""

    __tablename__ = "documents"

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(max_length=500)
    owner_id: int = Field(foreign_key="users.id", index=True)
    # Added by migration 0003b_add_document_tags (bob's branch)
    tags: str | None = Field(default=None, index=True, max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)
