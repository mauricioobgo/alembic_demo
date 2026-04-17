"""
Application configuration.

The key teaching point in this file is how the target database *schema* is
chosen based on a single environment variable, `DB_ENV`. This is what lets
the same codebase — and the same set of Alembic migration files — manage
three separate PostgreSQL schemas (`mdr`, `mdr_dev`, `mdr_qa`) without any
changes to the migration scripts themselves.
"""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


# Mapping from logical environment name to the actual PostgreSQL schema name.
# If you ever rename a schema (e.g. you merge `mdr_qa` into `mdr_staging`),
# this is the one place you update.
SCHEMA_BY_ENV: dict[str, str] = {
    "dev": "mdr_dev",
    "qa": "mdr_qa",
    "prod": "mdr",
}


class Settings(BaseSettings):
    """Typed settings loaded from environment variables or a `.env` file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Standard Postgres connection URL. Note we do NOT bake the schema name
    # into the URL — the schema is selected separately, below, so the same
    # URL works across environments on the same instance.
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/mdr"

    # Logical environment name. Use `dev`, `qa`, or `prod`.
    db_env: Literal["dev", "qa", "prod"] = "dev"

    @property
    def db_schema(self) -> str:
        """Resolve the logical env name to an actual PostgreSQL schema."""
        return SCHEMA_BY_ENV[self.db_env]


# Singleton instance — import this elsewhere instead of re-reading env vars.
settings = Settings()
