"""Helpers for queuing complete local records for cloud projection."""

from typing import Any

from sqlalchemy.orm import Session

from app.services.sync_service import SyncService


def queue_model(session: Session, entity_type: str, model: Any, operation: str = "upsert") -> None:
    """Queue a model snapshot using the model's stable UUID as its key."""
    payload = model.to_dict()
    SyncService(session).enqueue(
        entity_type=entity_type,
        entity_id=model.id,
        operation=operation,
        operation_key=f"{entity_type}:{model.id}:{operation}",
        payload=payload,
    )

