# Phase 7 Progress — Cloud Backend & Synchronization

## Implemented in the desktop client

- Durable local outbox table: `sync_operations`.
- Durable conflict table: `sync_conflicts`.
- Idempotent operation keys to prevent duplicate remote mutations.
- Retry scheduling with exponential backoff for temporary transport failures.
- Explicit acknowledgement and remote-version tracking.
- Conflict retention instead of silent data loss.
- Explicit `local`, `remote`, and `dismissed` conflict resolution states.
- Offline-safe behavior: when cloud sync is disabled or not configured, local work continues normally.
- Authenticated HTTP transport contract targeting `/api/v1/sync/push`.
- Cursor-based HTTP pull targeting `/api/v1/sync/pull`.
- Durable local pull checkpoint in `sync_checkpoints`.
- Active `Sync now` actions on Dashboard and Sales History for every role.
- Completed sales and product-price updates are queued atomically with local commits.
- Regression tests for enqueue idempotency, acknowledgement, conflicts, and resolution.

## Local database changes

The normal application initializer creates these tables automatically:

- `sync_operations`
- `sync_conflicts`

No destructive migration or data reset is required.

## Cloud backend implemented

The FastAPI backend is available under `backend/app.py` and exposes:

```text
GET  /health
POST /api/v1/sync/push
GET  /api/v1/sync/pull?cursor={cursor}&limit={limit}
```

The backend stores an append-only `sync_events` stream and makes push idempotent by `operation_key`.

The desktop client expects:

```text
POST {CLOUD_API_URL}/api/v1/sync/push
Authorization: Bearer {CLOUD_API_KEY}
```

The endpoint should accept `operation_key`, `entity_type`, `entity_id`, `operation`, `payload`, and `attempt`, then return JSON containing an optional `version` field. A `409` response is treated as a conflict; `401` and `403` are treated as authentication failures.

The cloud connection string is not embedded in the desktop app. Set `SYNC_DATABASE_URL` and `SYNC_API_KEY` only in the backend host's secure runtime environment.

## Next Phase 7 milestone

- Add remote-change application adapters for products, sales, inventory, customers, and finance.
- Enqueue mutations from sales, products, inventory, customers, and finance workflows.
- Add an in-app sync status/conflict review screen.
