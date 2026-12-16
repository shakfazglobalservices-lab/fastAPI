"""FastAPI sync endpoint for the Shakfaz Store desktop outbox."""

import hmac
import os
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config import settings
from backend.models import ServerBase, SyncEvent


class PushRequest(BaseModel):
    operation_key: str = Field(min_length=1, max_length=120)
    entity_type: str = Field(min_length=1, max_length=80)
    entity_id: str = Field(min_length=1, max_length=64)
    operation: str = Field(min_length=1, max_length=20)
    payload: Dict[str, Any] = Field(default_factory=dict)
    attempt: int = Field(default=1, ge=1)


class PushResponse(BaseModel):
    acknowledged: bool
    operation_key: str
    version: str
    cursor: str


def _database_url() -> str:
    # The backend may use a separate deployment secret without putting it in
    # the desktop client's environment. DATABASE_URL is read at server start.
    url = os.getenv("SYNC_DATABASE_URL") or settings.get_sqlalchemy_url()
    # Supabase supplies URLs beginning with postgresql://. This project ships
    # psycopg2-binary, so make the driver explicit instead of allowing
    # SQLAlchemy to select the uninstalled psycopg v3 driver.
    if url.startswith("postgresql+psycopg://"):
        url = "postgresql+psycopg2://" + url[len("postgresql+psycopg://"):]
    elif url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


engine = create_engine(_database_url(), pool_pre_ping=True)
ServerBase.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
app = FastAPI(title="Shakfaz Store Sync API", version="1.0.0")


def authorize(authorization: Optional[str] = Header(default=None), x_sync_key: Optional[str] = Header(default=None)) -> None:
    expected = os.getenv("SYNC_API_KEY") or settings.cloud_api_key
    supplied = x_sync_key or (authorization[7:] if authorization and authorization.lower().startswith("bearer ") else None)
    if not expected or not supplied or not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Invalid sync credentials")


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "shakfaz-sync"}


@app.post("/api/v1/sync/push", response_model=PushResponse, dependencies=[Depends(authorize)])
def push(request: PushRequest, x_device_id: Optional[str] = Header(default=None)) -> PushResponse:
    session: Session = SessionLocal()
    try:
        existing = session.query(SyncEvent).filter(SyncEvent.operation_key == request.operation_key).first()
        if existing:
            if existing.payload != request.payload:
                raise HTTPException(status_code=409, detail="Operation key already contains a different payload")
            return PushResponse(
                acknowledged=True,
                operation_key=existing.operation_key,
                version=str(existing.event_id),
                cursor=str(existing.event_id),
            )
        event = SyncEvent(
            operation_key=request.operation_key,
            entity_type=request.entity_type,
            entity_id=request.entity_id,
            operation=request.operation,
            payload=request.payload,
            source_device=x_device_id,
        )
        session.add(event)
        session.commit()
        session.refresh(event)
        return PushResponse(acknowledged=True, operation_key=event.operation_key, version=str(event.event_id), cursor=str(event.event_id))
    finally:
        session.close()


@app.get("/api/v1/sync/pull", dependencies=[Depends(authorize)])
def pull(cursor: Optional[int] = Query(default=None, ge=0), limit: int = Query(default=100, ge=1, le=500)) -> Dict[str, Any]:
    session: Session = SessionLocal()
    try:
        query = session.query(SyncEvent)
        if cursor is not None:
            query = query.filter(SyncEvent.event_id > cursor)
        events = query.order_by(SyncEvent.event_id.asc()).limit(limit).all()
        data = [
            {
                "operation_key": event.operation_key,
                "entity_type": event.entity_type,
                "entity_id": event.entity_id,
                "operation": event.operation,
                "payload": event.payload,
                "version": str(event.event_id),
                "created_at": event.created_at.isoformat(),
            }
            for event in events
        ]
        next_cursor = str(events[-1].event_id) if events else (str(cursor) if cursor is not None else None)
        return {"events": data, "next_cursor": next_cursor}
    finally:
        session.close()
