"""Database connection (SQLAlchemy) shared by every feature."""
from datetime import datetime

from sqlalchemy import create_engine, inspect, text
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
    add_missing_columns()
    with SessionLocal() as db:
        ensure_default_guides(db)


def add_missing_columns() -> None:
    """create_all() adds new tables but never new columns to old tables.

    When a later version adds a nullable column (v3.0: chat_messages.edited_at),
    this adds it to an existing database so nobody has to delete their .db file.
    A tiny stand-in for a migration tool such as Alembic.
    """
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            if not inspector.has_table(table.name):
                continue
            existing = {c["name"] for c in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name not in existing and column.nullable:
                    kind = column.type.compile(dialect=engine.dialect)
                    conn.execute(text(f'ALTER TABLE {table.name} ADD COLUMN "{column.name}" {kind}'))
