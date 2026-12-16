"""
Base model with common fields for all entities.

All database models inherit from this base class.
"""

from datetime import datetime
from decimal import Decimal
from uuid import uuid4
from typing import Optional

from sqlalchemy import Column, String, DateTime, func
from sqlalchemy.orm import declarative_base, declared_attr
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.types import TypeDecorator, CHAR
import uuid

from app.core.logger import get_logger

logger = get_logger(__name__)


class GUID(TypeDecorator):
    """
    Platform-independent GUID type.
    
    Uses CHAR(32) in PostgreSQL and TEXT in SQLite.
    """
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PG_UUID())
        return dialect.type_descriptor(CHAR(32))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == 'postgresql':
            return str(value)
        else:
            if not isinstance(value, uuid.UUID):
                return "%.32x" % uuid.UUID(value).int
            else:
                return "%.32x" % value.int

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        else:
            if not isinstance(value, uuid.UUID):
                value = uuid.UUID(value)
            return value


class BaseModel:
    """
    Base class for all models.
    
    Provides common fields: id, created_at, updated_at, deleted_at,
    created_by, updated_by.
    """

    @declared_attr
    def id(cls):
        """Primary key - UUID."""
        return Column(GUID(), primary_key=True, default=uuid4)

    @declared_attr
    def created_at(cls):
        """Creation timestamp."""
        return Column(DateTime, default=datetime.utcnow, nullable=False)

    @declared_attr
    def updated_at(cls):
        """Last update timestamp."""
        return Column(
            DateTime,
            default=datetime.utcnow,
            onupdate=datetime.utcnow,
            nullable=False
        )

    @declared_attr
    def deleted_at(cls):
        """Soft delete timestamp."""
        return Column(DateTime, nullable=True)

    @declared_attr
    def created_by(cls):
        """User ID who created this record."""
        return Column(GUID(), nullable=True)

    @declared_attr
    def updated_by(cls):
        """User ID who last updated this record."""
        return Column(GUID(), nullable=True)

    def __repr__(self) -> str:
        """String representation."""
        return f"<{self.__class__.__name__} id={self.id}>"

    def is_deleted(self) -> bool:
        """Check if record is soft-deleted."""
        return self.deleted_at is not None

    def to_dict(self) -> dict:
        """
        Convert model to dictionary.
        
        Returns:
            Dictionary representation of model
        """
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            # Handle special types
            if isinstance(value, (datetime, Decimal)):
                value = str(value)
            elif isinstance(value, uuid.UUID):
                value = str(value)
            result[column.name] = value
        return result


# Create declarative base
Base = declarative_base(cls=BaseModel)


def init_base_metadata():
    """Initialize base metadata (called after all models are defined)."""
    logger.info(f"Base metadata initialized with {len(Base.metadata.tables)} tables")
