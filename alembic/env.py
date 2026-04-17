"""
Alembic migration environment.

This file is the bridge between Alembic's generic machinery and our
specific project. Alembic calls it every time you run a command, and it
is responsible for four things:

    1. Discovering the *target metadata* — the Python-side picture of what
       the schema should look like. This is what powers --autogenerate.
    2. Choosing the *database URL* to connect to.
    3. Choosing the *schema* that this run of migrations should operate on.
    4. Setting up the migration context and running the migrations.

The interesting design decision here is (3). Because we want one set of
migration files to be reusable against three different PostgreSQL schemas,
we never hardcode a schema name inside any migration file. Instead, we
expose the schema as a module-level variable that migrations can read.
"""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool, text

# Make sure the project root is importable when Alembic runs.
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402
from app.models import SQLModel  # noqa: E402  — triggers model registration


# -------------------------------------------------------------------------
# Alembic config object, logging, and target metadata
# -------------------------------------------------------------------------

config = context.config

# Inject the database URL from our settings instead of reading it from
# alembic.ini. This keeps secrets and env-specific values out of the repo.
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# The MetaData object that holds every table your models declare. Alembic
# compares this against what exists in the database when you run
# `alembic revision --autogenerate`.
target_metadata = SQLModel.metadata


# -------------------------------------------------------------------------
# Schema routing — the core pattern
# -------------------------------------------------------------------------
#
# Resolve the target schema up-front so every place below can use it.
# `settings.db_schema` reads DB_ENV and maps it to the correct schema
# name (`mdr` / `mdr_dev` / `mdr_qa`).

TARGET_SCHEMA = settings.db_schema


def include_object(obj, name, type_, reflected, compare_to):
    """
    Filter what Alembic considers when autogenerating.

    Because all three schemas live on the same database server, we want
    autogenerate to only look at the schema we're currently targeting —
    otherwise it would see tables in the other two schemas and try to
    "reconcile" them. We filter everything that does not belong to the
    target schema.
    """
    if type_ == "table" and obj.schema is not None and obj.schema != TARGET_SCHEMA:
        return False
    return True


def run_migrations_offline() -> None:
    """
    Run migrations in "offline" mode.

    Offline mode does not open a connection — it just emits SQL statements
    to stdout (or a file). Useful when you want a DBA to review the exact
    SQL before it runs in production.
    """
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema=TARGET_SCHEMA,
        include_schemas=True,
        include_object=include_object,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations in "online" mode against a real database connection.

    Two subtle bits worth noting:

    * `version_table_schema=TARGET_SCHEMA` tells Alembic to put its
      bookkeeping table (`alembic_version`) *inside* the environment's
      schema, not in `public`. That way each schema has its own independent
      migration pointer.

    * We `SET search_path` on the connection before Alembic starts running
      migrations. Any unqualified table reference in a migration file
      will then resolve to our target schema, so the migration files
      themselves stay schema-agnostic.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        # Make sure the schema exists — creating it is idempotent.
        connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{TARGET_SCHEMA}"'))
        # Route unqualified names in migrations to the target schema.
        connection.execute(text(f'SET search_path TO "{TARGET_SCHEMA}", public'))
        connection.commit()

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=TARGET_SCHEMA,
            include_schemas=True,
            include_object=include_object,
            compare_type=True,
            compare_server_default=True,
            # One transaction per migration lets a single failing migration
            # roll back cleanly without affecting ones that already ran.
            transaction_per_migration=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
