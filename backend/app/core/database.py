"""PostgreSQL connection: engine, session factory, declarative Base and the FastAPI dependency."""
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

# pool_pre_ping drops dead connections (e.g. after a database restart) instead of failing a request.
engine = create_engine(get_settings().database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """One session per request. Transactions are committed/rolled back by the service layer."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
