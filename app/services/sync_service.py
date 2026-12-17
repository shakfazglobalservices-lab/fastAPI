"""Offline-first synchronization outbox and HTTP transport for Phase 7."""

from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Protocol
from uuid import UUID, uuid4

import httpx
from sqlalchemy.orm import Session

from config import settings
from app.core.exceptions import ConflictError, SyncAuthError, SyncError
from app.database.models.sync import SyncCheckpoint, SyncConflict, SyncOperation


class SyncTransport(Protocol):
    """Transport contract used by the sync service and test doubles."""

    def push(self, operation: Dict[str, Any]) -> Dict[str, Any]: ...

    def pull(self, cursor: Optional[str], limit: int = 100) -> Dict[str, Any]: ...


class HttpSyncTransport:
    """Small authenticated HTTP transport for the Phase 7 backend contract."""

    def __init__(self, base_url: str, api_key: Optional[str] = None, timeout: int = 45):
        self.base_url = base_url.strip().rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.device_id = settings.get_device_id()

    def push(self, operation: Dict[str, Any]) -> Dict[str, Any]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        headers["X-Device-Id"] = self.device_id
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            response = httpx.post(
                f"{self.base_url}/api/v1/sync/push",
                json=operation,
                headers=headers,
                timeout=self.timeout,
                # Desktop installations may inherit stale HTTP(S)_PROXY
                # variables. Render is directly reachable over HTTPS, so do
                # not route synchronization through an unrelated proxy.
                trust_env=False,
            )
        except httpx.HTTPError as error:
            raise SyncError(f"Cloud sync transport unavailable at {self.base_url}: {error}") from error
        if response.status_code in (401, 403):
            raise SyncAuthError("Cloud sync authentication failed")
        if response.status_code == 409:
            raise ConflictError(response.text or "Cloud sync conflict detected")
        if response.status_code >= 400:
            detail = response.text[:500].replace("\n", " ") if response.text else "no response body"
            raise SyncError(f"Cloud sync rejected operation ({response.status_code}): {detail}")
        return response.json() if response.content else {}

    def pull(self, cursor: Optional[str], limit: int = 100) -> Dict[str, Any]:
        headers = {"Accept": "application/json"}
        headers["X-Device-Id"] = self.device_id
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            response = httpx.get(
                f"{self.base_url}/api/v1/sync/pull",
                params={"cursor": cursor, "limit": limit} if cursor else {"limit": limit},
                headers=headers,
                timeout=self.timeout,
                trust_env=False,
            )
        except httpx.HTTPError as error:
            raise SyncError(f"Cloud sync transport unavailable at {self.base_url}: {error}") from error
        if response.status_code in (401, 403):
            raise SyncAuthError("Cloud sync authentication failed")
        if response.status_code >= 400:
            detail = response.text[:500].replace("\n", " ") if response.text else "no response body"
            raise SyncError(f"Cloud sync pull rejected ({response.status_code}): {detail}")
        return response.json() if response.content else {"events": [], "next_cursor": cursor}


class SyncService:
    """Manages durable outbox operations without coupling business services to HTTP."""

    def __init__(self, session: Session, transport: Optional[SyncTransport] = None):
        self.session = session
        if transport is not None:
            self.transport = transport
        elif settings.enable_cloud_sync and settings.cloud_api_url and settings.cloud_api_key:
            self.transport = HttpSyncTransport(settings.cloud_api_url, settings.cloud_api_key)
        else:
            self.transport = None

    def enqueue(
        self,
        entity_type: str,
        entity_id: UUID | str,
        operation: str,
        payload: Dict[str, Any],
        operation_key: Optional[str] = None,
    ) -> SyncOperation:
        """Add or return an idempotent pending mutation."""
        key = operation_key or f"{entity_type}:{entity_id}:{operation}:{uuid4()}"
        existing = self.session.query(SyncOperation).filter(
            SyncOperation.operation_key == key
        ).first()
        if existing:
            return existing
        item = SyncOperation(
            operation_key=key,
            entity_type=entity_type,
            entity_id=str(entity_id),
            operation=operation,
            payload=payload,
            status="pending",
        )
        self.session.add(item)
        self.session.flush()
        return item

    def pending_count(self) -> int:
        return self.session.query(SyncOperation).filter(
            SyncOperation.status.in_(("pending", "failed")),
        ).count()

    def reconcile_local_outbox(self) -> int:
        """Queue local master data created before outbox hooks were installed.

        This is intentionally run immediately before every sync. It makes the
        sync button a reliable recovery point for existing installations where
        products, categories, or units were created by an older application
        build that did not enqueue mutations yet.
        """
        from app.database.models.product import (
            Category, Unit, Product, ProductUnit, ProductPrice, OpeningStock,
        )
        from app.database.models.inventory import Supplier
        from app.database.models.sales import Customer

        sources = (
            ("category", Category),
            ("unit", Unit),
            ("product", Product),
            ("product_unit", ProductUnit),
            ("product_price", ProductPrice),
            ("opening_stock", OpeningStock),
            ("supplier", Supplier),
            ("customer", Customer),
        )
        queued = 0
        for entity_type, model in sources:
            query = self.session.query(model)
            if hasattr(model, "is_active"):
                query = query.filter(model.is_active.is_(True))
            if entity_type == "product_price":
                query = query.filter(model.is_active.is_(True))
            for record in query.all():
                snapshot = record.to_dict()
                # A stable revision key gives an updated local row a new
                # operation while avoiding a new operation on every click.
                revision = (
                    snapshot.get("updated_at")
                    or snapshot.get("last_updated_at")
                    or snapshot.get("effective_from")
                    or snapshot.get("created_at")
                    or str(record.id)
                )
                key = f"reconcile:{entity_type}:{record.id}:{revision}"
                if self.session.query(SyncOperation.id).filter(
                    SyncOperation.operation_key == key
                ).first():
                    continue
                self.enqueue(
                    entity_type=entity_type,
                    entity_id=record.id,
                    operation="upsert",
                    payload=snapshot,
                    operation_key=key,
                )
                queued += 1
        if queued:
            self.session.commit()
        return queued

    def open_conflict_count(self) -> int:
        return self.session.query(SyncConflict).filter(SyncConflict.resolution == "open").count()

    def push_pending(self, limit: int = 50) -> Dict[str, int | str]:
        """Push retryable operations and retain failures/conflicts locally."""
        if self.transport is None:
            return {"status": "disabled", "sent": 0, "failed": 0, "conflicts": 0}

        now = datetime.utcnow()
        operations = self.session.query(SyncOperation).filter(
            SyncOperation.status.in_(("pending", "failed")),
            (SyncOperation.next_attempt_at.is_(None) | (SyncOperation.next_attempt_at <= now)),
        ).order_by(SyncOperation.queued_at.asc()).limit(limit).all()
        sent = failed = conflicts = 0
        errors = []
        for item in operations:
            item.status = "sent"
            item.attempts += 1
            item.sent_at = now
            self.session.flush()
            request = {
                "operation_key": item.operation_key,
                "entity_type": item.entity_type,
                "entity_id": item.entity_id,
                "operation": item.operation,
                "payload": item.payload,
                "attempt": item.attempts,
            }
            try:
                response = self.transport.push(request)
                item.status = "acknowledged"
                item.remote_version = str(response.get("version")) if response.get("version") is not None else None
                item.acknowledged_at = datetime.utcnow()
                item.last_error = None
                sent += 1
            except ConflictError as error:
                item.status = "conflict"
                item.last_error = str(error)
                self.session.add(SyncConflict(
                    operation_id=item.id,
                    entity_type=item.entity_type,
                    entity_id=item.entity_id,
                    local_payload=item.payload or {},
                    remote_payload={"error": str(error)},
                ))
                conflicts += 1
                errors.append(f"{item.entity_type}:{item.entity_id} — conflict: {error}")
            except SyncAuthError:
                item.status = "failed"
                item.last_error = "Cloud authentication failed"
                item.next_attempt_at = now + timedelta(minutes=15)
                failed += 1
                errors.append(f"{item.entity_type}:{item.entity_id} — authentication failed")
                self.session.commit()
                raise
            except SyncError as error:
                item.status = "failed"
                item.last_error = str(error)
                item.next_attempt_at = now + timedelta(seconds=min(3600, 2 ** min(item.attempts, 10)))
                failed += 1
                errors.append(f"{item.entity_type}:{item.entity_id} — {error}")
        self.session.commit()
        return {"status": "complete", "sent": sent, "failed": failed, "conflicts": conflicts, "errors": errors}

    def resolve_conflict(self, conflict_id: UUID, resolution: str, resolved_by: Optional[UUID] = None) -> None:
        """Resolve a conflict explicitly and make the operation retryable if requested."""
        if resolution not in {"local", "remote", "dismissed"}:
            raise ValueError("Resolution must be local, remote, or dismissed")
        conflict = self.session.query(SyncConflict).filter(SyncConflict.id == conflict_id).first()
        if conflict is None:
            raise ValueError("Sync conflict not found")
        conflict.resolution = resolution
        conflict.resolved_by = resolved_by
        conflict.resolved_at = datetime.utcnow()
        operation = self.session.query(SyncOperation).filter(SyncOperation.id == conflict.operation_id).first()
        if operation and resolution == "local":
            operation.status = "pending"
            operation.next_attempt_at = None
        self.session.commit()

    def pull_changes(self, stream: str = "default", limit: int = 100) -> Dict[str, int | str]:
        """Pull remote events after the durable cursor and retain them locally."""
        if self.transport is None:
            return {"status": "disabled", "received": 0, "duplicates": 0}
        checkpoint = self.session.query(SyncCheckpoint).filter(SyncCheckpoint.stream == stream).first()
        cursor = checkpoint.cursor if checkpoint else None
        response = self.transport.pull(cursor, limit)
        received = duplicates = 0
        for event in response.get("events", []):
            key = event.get("operation_key")
            if not key:
                continue
            existing = self.session.query(SyncOperation).filter(SyncOperation.operation_key == key).first()
            if existing:
                if existing.status in {"pending", "sent"}:
                    existing.status = "acknowledged"
                    existing.remote_version = str(event.get("version")) if event.get("version") is not None else existing.remote_version
                    existing.acknowledged_at = datetime.utcnow()
                duplicates += 1
                continue
            self.session.add(SyncOperation(
                operation_key=key,
                entity_type=event.get("entity_type", "unknown"),
                entity_id=str(event.get("entity_id", "")),
                operation=event.get("operation", "upsert"),
                payload=event.get("payload") or {},
                status="received",
                remote_version=str(event.get("version")) if event.get("version") is not None else None,
                acknowledged_at=datetime.utcnow(),
            ))
            received += 1
        next_cursor = response.get("next_cursor", cursor)
        if checkpoint is None:
            checkpoint = SyncCheckpoint(stream=stream)
            self.session.add(checkpoint)
        checkpoint.cursor = next_cursor
        self.session.commit()
        return {"status": "complete", "received": received, "duplicates": duplicates}

    def sync(self, stream: str = "default") -> Dict[str, int | str]:
        """Push local changes, then pull remote changes using the saved cursor."""
        reconciled = self.reconcile_local_outbox()
        pushed = self.push_pending()
        pulled = self.pull_changes(stream=stream)
        return {
            **pushed,
            "reconciled": reconciled,
            **{f"pull_{key}": value for key, value in pulled.items() if key != "status"},
        }
