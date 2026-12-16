"""
Base repository with generic CRUD operations.

Provides a template for all repository implementations.
"""

from typing import TypeVar, Generic, List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.logger import get_logger
from app.core.exceptions import (
    RecordNotFound,
    DuplicateRecord,
    DatabaseError,
)

logger = get_logger(__name__)

T = TypeVar('T')


class BaseRepository(Generic[T]):
    """
    Generic base repository for CRUD operations.
    
    Subclasses should specify the model type and session.
    """

    model: type = None  # Must be set in subclass

    def __init__(self, session: Session):
        """
        Initialize repository with session.
        
        Args:
            session: SQLAlchemy session
        """
        if self.model is None:
            raise ValueError("Repository model must be set")
        self.session = session
        self.logger = get_logger(self.__class__.__name__)

    def create(self, **kwargs) -> T:
        """
        Create a new record.
        
        Args:
            **kwargs: Model fields and values
            
        Returns:
            Created model instance
            
        Raises:
            DuplicateRecord: If unique constraint violated
            DatabaseError: If database error occurs
        """
        try:
            instance = self.model(**kwargs)
            self.session.add(instance)
            self.session.flush()
            self.logger.debug(f"Created {self.model.__name__} with id {instance.id}")
            return instance
        except IntegrityError as e:
            self.session.rollback()
            if "UNIQUE constraint failed" in str(e) or "duplicate key" in str(e):
                raise DuplicateRecord(f"Duplicate record: {str(e)}")
            raise DatabaseError(f"Database integrity error: {str(e)}")
        except Exception as e:
            self.session.rollback()
            raise DatabaseError(f"Failed to create {self.model.__name__}: {str(e)}")

    def read(self, record_id: UUID) -> Optional[T]:
        """
        Read a record by ID.
        
        Args:
            record_id: Record ID
            
        Returns:
            Model instance or None if not found
        """
        try:
            return self.session.query(self.model).filter(
                self.model.id == record_id
            ).first()
        except Exception as e:
            self.logger.error(f"Failed to read {self.model.__name__}: {e}")
            raise DatabaseError(f"Failed to read record: {str(e)}")

    def read_or_404(self, record_id: UUID) -> T:
        """
        Read a record by ID, raise if not found.
        
        Args:
            record_id: Record ID
            
        Returns:
            Model instance
            
        Raises:
            RecordNotFound: If record doesn't exist
        """
        record = self.read(record_id)
        if record is None:
            raise RecordNotFound(f"{self.model.__name__} with id {record_id} not found")
        return record

    def update(self, record_id: UUID, **kwargs) -> T:
        """
        Update a record.
        
        Args:
            record_id: Record ID
            **kwargs: Fields to update
            
        Returns:
            Updated model instance
            
        Raises:
            RecordNotFound: If record doesn't exist
            DatabaseError: If update fails
        """
        try:
            record = self.read_or_404(record_id)
            for key, value in kwargs.items():
                if hasattr(record, key):
                    setattr(record, key, value)
            self.session.flush()
            self.logger.debug(f"Updated {self.model.__name__} {record_id}")
            return record
        except RecordNotFound:
            raise
        except Exception as e:
            self.session.rollback()
            raise DatabaseError(f"Failed to update {self.model.__name__}: {str(e)}")

    def delete(self, record_id: UUID) -> bool:
        """
        Soft delete a record (mark deleted_at).
        
        Args:
            record_id: Record ID
            
        Returns:
            True if deleted, False if not found
        """
        try:
            record = self.read(record_id)
            if record is None:
                return False
            
            from datetime import datetime
            record.deleted_at = datetime.utcnow()
            self.session.flush()
            self.logger.debug(f"Soft deleted {self.model.__name__} {record_id}")
            return True
        except Exception as e:
            self.session.rollback()
            raise DatabaseError(f"Failed to delete {self.model.__name__}: {str(e)}")

    def hard_delete(self, record_id: UUID) -> bool:
        """
        Hard delete a record (actually remove from database).
        
        WARNING: This permanently removes the record!
        
        Args:
            record_id: Record ID
            
        Returns:
            True if deleted, False if not found
        """
        try:
            record = self.read(record_id)
            if record is None:
                return False
            
            self.session.delete(record)
            self.session.flush()
            self.logger.warning(f"Hard deleted {self.model.__name__} {record_id}")
            return True
        except Exception as e:
            self.session.rollback()
            raise DatabaseError(f"Failed to hard delete {self.model.__name__}: {str(e)}")

    def list(
        self,
        filters: Optional[Dict[str, Any]] = None,
        skip: int = 0,
        limit: int = 50,
        order_by: Optional[str] = None,
        include_deleted: bool = False
    ) -> List[T]:
        """
        List records with optional filtering and pagination.
        
        Args:
            filters: Dictionary of field:value filters
            skip: Number of records to skip
            limit: Maximum records to return
            order_by: Field to order by
            include_deleted: Include soft-deleted records
            
        Returns:
            List of model instances
        """
        try:
            query = self.session.query(self.model)
            
            # Exclude soft-deleted records by default
            if not include_deleted and hasattr(self.model, 'deleted_at'):
                query = query.filter(self.model.deleted_at.is_(None))
            
            # Apply filters
            if filters:
                for key, value in filters.items():
                    if hasattr(self.model, key):
                        query = query.filter(getattr(self.model, key) == value)
            
            # Apply ordering
            if order_by and hasattr(self.model, order_by):
                query = query.order_by(getattr(self.model, order_by))
            
            # Apply pagination
            query = query.offset(skip).limit(limit)
            
            return query.all()
        except Exception as e:
            self.logger.error(f"Failed to list {self.model.__name__}: {e}")
            raise DatabaseError(f"Failed to list records: {str(e)}")

    def count(
        self,
        filters: Optional[Dict[str, Any]] = None,
        include_deleted: bool = False
    ) -> int:
        """
        Count records with optional filtering.
        
        Args:
            filters: Dictionary of field:value filters
            include_deleted: Include soft-deleted records
            
        Returns:
            Count of matching records
        """
        try:
            query = self.session.query(self.model)
            
            # Exclude soft-deleted records by default
            if not include_deleted and hasattr(self.model, 'deleted_at'):
                query = query.filter(self.model.deleted_at.is_(None))
            
            # Apply filters
            if filters:
                for key, value in filters.items():
                    if hasattr(self.model, key):
                        query = query.filter(getattr(self.model, key) == value)
            
            return query.count()
        except Exception as e:
            self.logger.error(f"Failed to count {self.model.__name__}: {e}")
            raise DatabaseError(f"Failed to count records: {str(e)}")

    def exists(self, record_id: UUID) -> bool:
        """
        Check if a record exists.
        
        Args:
            record_id: Record ID
            
        Returns:
            True if record exists, False otherwise
        """
        try:
            return self.session.query(self.model).filter(
                self.model.id == record_id,
                self.model.deleted_at.is_(None) if hasattr(self.model, 'deleted_at') else True
            ).first() is not None
        except Exception as e:
            self.logger.error(f"Failed to check existence: {e}")
            return False

    def commit(self) -> None:
        """Commit current transaction."""
        try:
            self.session.commit()
            self.logger.debug("Transaction committed")
        except Exception as e:
            self.session.rollback()
            self.logger.error(f"Failed to commit transaction: {e}")
            raise DatabaseError(f"Failed to commit: {str(e)}")

    def rollback(self) -> None:
        """Rollback current transaction."""
        try:
            self.session.rollback()
            self.logger.debug("Transaction rolled back")
        except Exception as e:
            self.logger.error(f"Failed to rollback: {e}")
