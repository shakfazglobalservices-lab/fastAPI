"""Server-side append-only sync event stream."""

from datetime import datetime

from sqlalchemy import Column, DateTime, Index, Integer, JSON, String, Text
from sqlalchemy.orm import declarative_base

ServerBase = declarative_base()


class SyncEvent(ServerBase):
    __tablename__ = "sync_events"

    event_id = Column(Integer, primary_key=True, autoincrement=True)
    operation_key = Column(String(120), unique=True, nullable=False, index=True)
    entity_type = Column(String(80), nullable=False, index=True)
    entity_id = Column(String(64), nullable=False, index=True)
    operation = Column(String(20), nullable=False)
    payload = Column(JSON, nullable=False)
    source_device = Column(String(160), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    __table_args__ = (Index("idx_sync_event_cursor", "event_id", "created_at"),)
