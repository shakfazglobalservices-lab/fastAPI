"""
Database connection and session management.

Handles SQLAlchemy engine, session factory, and database lifecycle.
"""

from sqlalchemy import create_engine, event, text, inspect
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from typing import Optional

from config import settings
from app.core.logger import get_logger
from app.core.exceptions import DatabaseConnectionError

logger = get_logger(__name__)

# Global engine and session factory
_engine = None
_SessionLocal = None


def get_engine():
    """Get or create SQLAlchemy engine."""
    global _engine
    
    if _engine is not None:
        return _engine
    
    try:
        db_url = settings.get_sqlalchemy_url()
        logger.info(f"Creating database engine for: {db_url}")
        
        if settings.is_sqlite:
            # SQLite-specific options
            _engine = create_engine(
                db_url,
                connect_args={"check_same_thread": False, "timeout": 30},
                poolclass=StaticPool,
                echo=settings.debug,
            )
            
            # Enable WAL mode for better concurrency
            with _engine.connect() as conn:
                conn.execute(text("PRAGMA journal_mode=WAL"))
                conn.execute(text("PRAGMA synchronous=NORMAL"))
                conn.execute(text("PRAGMA cache_size=10000"))
                conn.commit()
            
            logger.info("SQLite WAL mode enabled")
        else:
            # PostgreSQL options
            _engine = create_engine(
                db_url,
                pool_size=settings.db_pool_size,
                max_overflow=10,
                echo=settings.debug,
            )
        
        logger.info("Database engine created successfully")
        return _engine
        
    except Exception as e:
        logger.error(f"Failed to create database engine: {e}")
        raise DatabaseConnectionError(f"Cannot connect to database: {e}")


def get_session_factory():
    """Get or create session factory."""
    global _SessionLocal
    
    if _SessionLocal is not None:
        return _SessionLocal
    
    engine = get_engine()
    _SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    return _SessionLocal


def get_session() -> Session:
    """
    Get a new database session.
    
    Returns:
        SQLAlchemy session instance
    """
    SessionLocal = get_session_factory()
    return SessionLocal()


def close_session(session: Session) -> None:
    """
    Close a database session.
    
    Args:
        session: Session to close
    """
    if session:
        session.close()


def dispose_engine() -> None:
    """Dispose of the engine and close all connections."""
    global _engine, _SessionLocal
    
    if _engine:
        _engine.dispose()
        _engine = None
        _SessionLocal = None
        logger.info("Database engine disposed")


def init_database() -> None:
    """
    Initialize database (create tables).
    
    Should be called after all models are defined.
    """
    from app.database.models.base import Base
    
    try:
        engine = get_engine()
        
        logger.info("Creating database tables...")
        Base.metadata.create_all(bind=engine)
        _apply_sqlite_additive_migrations(engine)
        logger.info("Database tables created successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise DatabaseConnectionError(f"Cannot initialize database: {e}")


def _apply_sqlite_additive_migrations(engine) -> None:
    """Apply safe additive changes to an existing local SQLite database."""
    if not settings.is_sqlite:
        return

    additive_columns = {
        "products": {
            "barcode": "VARCHAR(100)",
            "supplier_id": "CHAR(32)",
            "reorder_level": "NUMERIC(18, 6)",
            "reorder_quantity": "NUMERIC(18, 6)",
        },
    }
    inspector = inspect(engine)
    with engine.begin() as connection:
        for table_name, columns in additive_columns.items():
            existing = {column["name"] for column in inspector.get_columns(table_name)}
            for column_name, column_type in columns.items():
                if column_name not in existing:
                    connection.execute(text(
                        f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
                    ))
                    logger.info(
                        "Applied local schema upgrade: %s.%s",
                        table_name,
                        column_name,
                    )


def reset_database() -> None:
    """
    Reset database (drop all tables).
    
    WARNING: This will delete all data!
    """
    from app.database.models.base import Base
    
    try:
        engine = get_engine()
        
        logger.warning("RESETTING DATABASE - ALL DATA WILL BE DELETED")
        Base.metadata.drop_all(bind=engine)
        logger.warning("Database tables dropped")
        
        # Recreate tables
        init_database()
        
    except Exception as e:
        logger.error(f"Failed to reset database: {e}")
        raise DatabaseConnectionError(f"Cannot reset database: {e}")


class SessionContextManager:
    """Context manager for database sessions."""
    
    def __init__(self, session: Optional[Session] = None):
        """
        Initialize context manager.
        
        Args:
            session: Optional existing session (if None, creates new one)
        """
        self.session = session or get_session()
        self._created = session is None
    
    def __enter__(self) -> Session:
        """Enter context."""
        return self.session
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context."""
        if self._created:
            self.session.close()
    
    def commit(self):
        """Commit transaction."""
        self.session.commit()
    
    def rollback(self):
        """Rollback transaction."""
        self.session.rollback()


def get_session_context(session: Optional[Session] = None) -> SessionContextManager:
    """
    Get a session context manager.
    
    Args:
        session: Optional existing session
        
    Returns:
        SessionContextManager instance
    """
    return SessionContextManager(session)
