"""Database connection (SQLAlchemy) shared by every feature."""
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_URL

# check_same_thread=False: FastAPI may use a session from a different thread
# than the one that opened it. SQLite needs this flag to allow that.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """Every model class inherits from this, so create_all() can find it."""


def now() -> datetime:
    """Current local time. Kept in one place so the tests can rely on it."""
    return datetime.now()


def get_db():
    """FastAPI dependency: one DB session per request, always closed after."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create any missing tables, then add the starter planting guides if there are none."""
    from app import models  # noqa: F401  (importing registers the tables)
    from app.services.plant_guide import ensure_default_guides  # imported here to avoid a circular import

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_default_guides(db)
