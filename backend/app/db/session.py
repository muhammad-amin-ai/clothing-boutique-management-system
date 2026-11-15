"""Database engine and session management (synchronous SQLAlchemy 2.x + PyMySQL)."""

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings


def create_db_engine(url: URL, settings: Settings | None = None) -> Engine:
    settings = settings or get_settings()
    return create_engine(
        url,
        pool_pre_ping=True,  # drop dead connections instead of failing requests
        pool_recycle=settings.db_pool_recycle_seconds,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        echo=settings.db_echo,
        # Every connection uses UTC so timestamps are consistent regardless of server time zone.
        connect_args={"init_command": "SET time_zone = '+00:00'"},
    )


# Creating the engine does not connect; the app can start while MySQL is down.
engine = create_db_engine(get_settings().database_url)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db(request: Request) -> Iterator[Session]:
    """FastAPI dependency: one session per request.

    Services own the transaction boundary and must call ``commit()`` explicitly.
    Anything left uncommitted (including after an exception) is rolled back.
    """
    db = SessionLocal()
    db.info["request_id"] = getattr(request.state, "request_id", None)
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
