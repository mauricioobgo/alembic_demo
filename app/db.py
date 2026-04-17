"""
Database engine setup for the FastAPI application.

The interesting idea in this file is how we make every SQL statement the
app issues at runtime target the right schema. We do that with PostgreSQL's
`search_path` session parameter, which tells the server which schemas to
look in when a query uses an unqualified table name. By setting it once
per connection (via an event listener) to the schema that corresponds to
the current environment, the application code never has to write out
`mdr_dev.users` or `mdr_qa.users` — it can just say `users` and Postgres
resolves it correctly.
"""

from sqlalchemy import event
from sqlmodel import Session, create_engine

from app.config import settings


# `future=True` gets us SQLAlchemy 2.x semantics. `pool_pre_ping` asks the
# pool to test a connection before handing it out — helpful against stale
# connections after a database restart.
engine = create_engine(
    settings.database_url,
    echo=False,
    future=True,
    pool_pre_ping=True,
)


@event.listens_for(engine, "connect")
def _set_search_path(dbapi_connection, connection_record) -> None:
    """
    Runs once every time the pool opens a new raw DB connection.

    We point the connection's search_path at the schema we want this
    environment to use. The trailing `public` is a safety net in case
    anything the app touches lives there (e.g. PostgreSQL extensions).
    """
    with dbapi_connection.cursor() as cursor:
        cursor.execute(f'SET search_path TO "{settings.db_schema}", public')


def get_session():
    """FastAPI dependency that yields a per-request session."""
    with Session(engine) as session:
        yield session
