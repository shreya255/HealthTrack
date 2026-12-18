import os
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Anchor the default database file to the backend folder so the app and the
# seed script use the same file no matter which directory they are run from.
DEFAULT_DATABASE_PATH = Path(__file__).resolve().parent.parent / "healthtrack.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DATABASE_PATH}")

# FastAPI may handle a request on a different thread than the one that opened
# the SQLite connection, so SQLite's same-thread check has to be disabled.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
