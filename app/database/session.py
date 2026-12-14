"""SQLAlchemy MySQL engine, session factory, and connectivity helpers."""

import logging
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings
from app.core.exceptions import DatabaseConnectionError

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


settings = get_settings()

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=settings.DB_POOL_RECYCLE,
    echo=settings.DB_ECHO,
    connect_args={"connect_timeout": 5},
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional database session per request."""
    current_settings = get_settings()
    if not current_settings.is_database_configured:
        raise DatabaseConnectionError(
            "Database configuration is incomplete. Set DB_HOST, DB_USER, and DB_NAME."
        )

    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_database_connection() -> None:
    """Verify MySQL database connectivity by executing a lightweight query."""
    current_settings = get_settings()
    if not current_settings.is_database_configured:
        raise DatabaseConnectionError(
            "Database configuration is incomplete. Set DB_HOST, DB_USER, and DB_NAME."
        )

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.error("MySQL connectivity check failed: %s", exc.__class__.__name__)
        raise DatabaseConnectionError(
            "Failed to connect to the MySQL database."
        ) from exc


def dispose_engine() -> None:
    """Dispose SQLAlchemy connection pool on application shutdown."""
    engine.dispose()
