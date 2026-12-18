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
- The backend now projects completed sales into `sales_orders`, `sales_order_items`,
  `payments`, `invoices`, and `stock_movements` in the same transaction as the
  `sync_events` audit row.
- The backend now projects `product_price` operations into `product_prices`,
  preserving history and deactivating the previous active price for that unit.
- Offline master-data and operational mutations now enter the outbox for
  categories, units, products, product units, opening stock, suppliers,
  customers, users, expenses, liabilities, stock movements, and stock
  adjustments. The backend applies these through a strict table/column
  whitelist with UUID-based upserts.
- Stable child IDs and operation-key idempotency prevent duplicate rows on retry.
- Regression tests for enqueue idempotency, acknowledgement, conflicts, and resolution.
- In-app synchronization monitor showing durable operation status, retry attempts,
  timestamps, errors, and open conflict counts.
- Recoverable failed/conflict operations can be returned to the pending queue from
  the monitor without deleting the underlying audit record.

## Local database changes

The normal application initializer creates these tables automatically:

- `sync_operations`
- `sync_conflicts`

No destructive migration or data reset is required.

For Supabase, run `sql/phase7_sales_sync_projection.sql` once. It creates the
cloud sales projection tables and indexes without touching existing product,
category, unit, supplier, or user data.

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

## Remaining Phase 7 milestone

- Add remote-change application adapters for products, sales, inventory, customers, and finance.
- Enqueue mutations from sales, products, inventory, customers, and finance workflows.
