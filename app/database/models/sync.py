"""Local synchronization metadata for Phase 7 offline-first operation."""

from datetime import datetime

from sqlalchemy import Column, DateTime, Index, Integer, JSON, String, Text, ForeignKey

from app.database.models.base import Base, GUID


class SyncOperation(Base):
    """Durable local outbox entry for an idempotent cloud mutation."""

    __tablename__ = "sync_operations"

    operation_key = Column(String(80), unique=True, nullable=False, index=True)
    entity_type = Column(String(80), nullable=False, index=True)
    entity_id = Column(String(64), nullable=False, index=True)
    operation = Column(String(20), nullable=False)
    payload = Column(JSON, nullable=False, default=dict)
    status = Column(String(20), nullable=False, default="pending", index=True)
    attempts = Column(Integer, nullable=False, default=0)
    next_attempt_at = Column(DateTime, nullable=True)
    last_error = Column(Text, nullable=True)
    remote_version = Column(String(120), nullable=True)
    queued_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    sent_at = Column(DateTime, nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("idx_sync_pending_retry", "status", "next_attempt_at"),
        Index("idx_sync_entity", "entity_type", "entity_id"),
    )


class SyncConflict(Base):
    """Conflict record retained until an explicit resolution is made."""

    __tablename__ = "sync_conflicts"

    operation_id = Column(GUID(), ForeignKey("sync_operations.id"), nullable=False, index=True)
    entity_type = Column(String(80), nullable=False)
    entity_id = Column(String(64), nullable=False)
    local_payload = Column(JSON, nullable=False, default=dict)
    remote_payload = Column(JSON, nullable=False, default=dict)
    resolution = Column(String(20), nullable=False, default="open", index=True)
    resolved_by = Column(GUID(), nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("idx_sync_open_conflicts", "resolution", "entity_type"),
    )


class SyncCheckpoint(Base):
    """Durable cursor for a remote event stream."""

    __tablename__ = "sync_checkpoints"

    stream = Column(String(80), unique=True, nullable=False, index=True)
    cursor = Column(String(160), nullable=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
