"""
Minimal FastAPI application.

There is very little FastAPI-specific code here on purpose — the focus of
this demo is the migration story, not the web layer. What matters is that
the app reads and writes to whatever schema `DB_ENV` selected, and it
does so without ever hardcoding the schema name in the app code.
"""

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, select

from app.config import settings
from app.db import get_session
from app.models import User

app = FastAPI(title="Alembic Demo API")


@app.get("/health")
def health() -> dict[str, str]:
    """Expose the active environment and schema so the caller can verify
    which slice of data they are talking to."""
    return {"status": "ok", "env": settings.db_env, "schema": settings.db_schema}


@app.post("/users")
def create_user(
    email: str,
    full_name: str,
    session: Session = Depends(get_session),
) -> User:
    user = User(email=email, full_name=full_name)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@app.get("/users/{user_id}")
def get_user(user_id: int, session: Session = Depends(get_session)) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.get("/users")
def list_users(session: Session = Depends(get_session)) -> list[User]:
    return list(session.exec(select(User)).all())
