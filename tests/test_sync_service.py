"""Phase 7 tests for the offline sync outbox."""

from uuid import uuid4

from app.core.exceptions import ConflictError, SyncError
from app.database.models.sync import SyncConflict, SyncOperation
from app.services.sync_service import SyncService


class FakeTransport:
    def __init__(self, mode="ack"):
        self.mode = mode
        self.requests = []

    def push(self, operation):
        self.requests.append(operation)
        if self.mode == "conflict":
            raise ConflictError("remote version is newer")
        if self.mode == "error":
            raise SyncError("offline")
        return {"version": "remote-3"}


def test_enqueue_is_idempotent(test_db):
    service = SyncService(test_db)
    key = "sale:123:create:v1"
    first = service.enqueue("sale", "123", "create", {"total": "10.00"}, operation_key=key)
    second = service.enqueue("sale", "123", "create", {"total": "11.00"}, operation_key=key)

    assert first.id == second.id
    assert service.pending_count() == 1


def test_push_acknowledges_operation_and_records_remote_version(test_db):
    transport = FakeTransport()
    service = SyncService(test_db, transport=transport)
    service.enqueue("product", uuid4(), "update", {"name": "Updated"})

    result = service.push_pending()
    operation = test_db.query(SyncOperation).one()

    assert result == {"status": "complete", "sent": 1, "failed": 0, "conflicts": 0, "errors": []}
    assert operation.status == "acknowledged"
    assert operation.remote_version == "remote-3"
    assert len(transport.requests) == 1


def test_push_retains_conflict_for_explicit_resolution(test_db):
    service = SyncService(test_db, transport=FakeTransport("conflict"))
    service.enqueue("product", uuid4(), "update", {"name": "Local"})

    result = service.push_pending()
    conflict = test_db.query(SyncConflict).one()

    assert result["conflicts"] == 1
    assert conflict.resolution == "open"
    assert service.open_conflict_count() == 1

    service.resolve_conflict(conflict.id, "dismissed")
    assert service.open_conflict_count() == 0
