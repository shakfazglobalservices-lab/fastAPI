"""FastAPI sync endpoint for the Shakfaz Store desktop outbox."""

import hmac
import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import uuid5, NAMESPACE_URL

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from config import settings
from backend.models import (
    CloudInvoice,
    CloudPayment,
    CloudProductPrice,
    CloudSalesOrder,
    CloudSalesOrderItem,
    CloudStockMovement,
    ServerBase,
    SyncEvent,
)

logger = logging.getLogger("shakfaz.sync")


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


def _timestamp(value: Any, default: Optional[datetime] = None) -> datetime:
    if not value:
        return default or datetime.utcnow()
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)


def _deterministic_id(operation_key: str, suffix: str) -> str:
    """Give child rows stable IDs so retries can never duplicate them."""
    return str(uuid5(NAMESPACE_URL, f"shakfaz:{operation_key}:{suffix}"))


def _remote_row_exists(session: Session, table: str, record_id: Optional[str]) -> bool:
    """Check an existing master row without binding to its legacy ORM model."""
    if not record_id or table not in {"products", "units", "user", "customers"}:
        return False
    table_sql = 'public."user"' if table == "user" else f'public."{table}"'
    row = session.execute(
        text(f'SELECT 1 FROM {table_sql} WHERE id = :record_id LIMIT 1'),
        {"record_id": record_id},
    ).first()
    return row is not None


def _apply_sales_order(session: Session, request: PushRequest, source_device: Optional[str]) -> None:
    """Project one completed offline sale into the normalized cloud tables."""
    payload = request.payload or {}
    order_id = request.entity_id
    remote_creator = payload.get("created_by") if _remote_row_exists(session, "user", payload.get("created_by")) else None
    remote_customer = payload.get("customer_id") if _remote_row_exists(session, "customers", payload.get("customer_id")) else None
    order = session.get(CloudSalesOrder, order_id)
    if order is None:
        order = CloudSalesOrder(id=order_id)
        session.add(order)

    order.order_number = payload.get("order_number") or order.order_number or f"OFFLINE-{order_id[:8]}"
    order.customer_id = remote_customer
    order.order_date = _timestamp(payload.get("order_date"), datetime.utcnow())
    order.completed_at = _timestamp(payload.get("completed_at"), order.order_date)
    order.subtotal = payload.get("subtotal", payload.get("total_amount", 0))
    order.discount_amount = payload.get("discount_amount", 0)
    order.tax_amount = payload.get("tax_amount", 0)
    order.total_amount = payload.get("total_amount", 0)
    order.payment_method = payload.get("payment_method")
    order.amount_paid = payload.get("amount_paid", 0)
    order.change_amount = payload.get("change_amount", 0)
    order.status = payload.get("status", "completed")
    order.created_by = remote_creator
    order.notes = payload.get("notes")
    order.source_device = source_device
    order.synced_at = datetime.utcnow()
    session.flush()

    # A complete sale payload is a snapshot. Upserting by stable child ID also
    # makes the endpoint safe when the same operation is replayed.
    for index, item_data in enumerate(payload.get("items") or []):
        item_id = item_data.get("id") or _deterministic_id(request.operation_key, f"item:{index}")
        item = session.get(CloudSalesOrderItem, item_id)
        if item is None:
            item = CloudSalesOrderItem(id=item_id, sales_order_id=order_id)
            session.add(item)
        item.sales_order_id = order_id
        item.product_id = item_data["product_id"]
        item.product_unit_id = item_data.get("product_unit_id")
        item.unit_id = item_data.get("unit_id") or item_data.get("product_unit_id")
        item.quantity = item_data["quantity"]
        item.base_quantity = item_data.get("base_quantity", item_data["quantity"])
        item.unit_price = item_data["unit_price"]
        item.unit_cost = item_data.get("unit_cost")
        item.discount_percent = item_data.get("discount_percent", 0)
        item.discount_amount = item_data.get("discount_amount", 0)
        item.item_total = item_data["item_total"]
        item.notes = item_data.get("notes")

        movement_id = _deterministic_id(request.operation_key, f"movement:{index}")
        movement = session.get(CloudStockMovement, movement_id)
        # Older desktop installations can contain UUIDs generated locally.
        # Do not let a foreign-key mismatch discard the complete sale. The
        # order and its line item remain auditable; stock-out is written once
        # the referenced remote product and unit exist.
        if movement is None and _remote_row_exists(session, "products", item.product_id) and _remote_row_exists(session, "units", item.unit_id):
            session.add(CloudStockMovement(
                id=movement_id,
                product_id=item.product_id,
                movement_type="sale_out",
                quantity_base_unit=-abs(float(item.base_quantity)),
                unit_id=item.unit_id,
                quantity_in_unit=-abs(float(item.quantity)),
                reference_type="sales_order",
                reference_id=order_id,
                created_at=order.completed_at or datetime.utcnow(),
                created_by=remote_creator,
            ))

    for index, payment_data in enumerate(payload.get("payments") or []):
        payment_id = payment_data.get("id") or _deterministic_id(request.operation_key, f"payment:{index}")
        payment = session.get(CloudPayment, payment_id)
        if payment is None:
            payment = CloudPayment(id=payment_id, sales_order_id=order_id)
            session.add(payment)
        payment.sales_order_id = order_id
        payment.payment_method = payment_data["payment_method"]
        payment.amount = payment_data["amount"]
        payment.reference_number = payment_data.get("reference_number")
        payment.status = payment_data.get("status", "completed")
        payment.processed_at = _timestamp(payment_data.get("processed_at"), order.completed_at)
        payment.created_by = remote_creator

    invoice_data = payload.get("invoice") or {}
    if invoice_data or payload.get("order_number"):
        invoice_id = invoice_data.get("id") or _deterministic_id(request.operation_key, "invoice")
        invoice = session.get(CloudInvoice, invoice_id)
        if invoice is None:
            invoice = CloudInvoice(id=invoice_id)
            session.add(invoice)
        invoice.invoice_number = invoice_data.get("invoice_number") or f"INV-{order.order_number}"
        invoice.sales_order_id = order_id
        invoice.customer_name = invoice_data.get("customer_name", "Walk-in Customer")
        invoice.customer_email = invoice_data.get("customer_email")
        invoice.customer_phone = invoice_data.get("customer_phone")
        invoice.invoice_date = _timestamp(invoice_data.get("invoice_date"), order.completed_at)
        invoice.status = invoice_data.get("status", "paid")
        invoice.pdf_path = invoice_data.get("pdf_path")
        invoice.created_by = remote_creator


def _apply_product_price(session: Session, request: PushRequest) -> None:
    payload = request.payload or {}
    product_id = payload["product_id"]
    product_unit_id = payload.get("product_unit_id")
    # Preserve price history while ensuring the newly synced price is the one
    # POS clients will select as active.
    query = session.query(CloudProductPrice).filter(
        CloudProductPrice.product_id == product_id,
        CloudProductPrice.is_active.is_(True),
    )
    if product_unit_id is None:
        query = query.filter(CloudProductPrice.product_unit_id.is_(None))
    else:
        query = query.filter(CloudProductPrice.product_unit_id == product_unit_id)
    for previous in query.all():
        previous.is_active = False
        previous.effective_to = _timestamp(payload.get("effective_from"))

    price = session.get(CloudProductPrice, request.entity_id)
    if price is None:
        price = CloudProductPrice(id=request.entity_id)
        session.add(price)
    price.product_id = product_id
    price.product_unit_id = product_unit_id
    price.selling_price = payload["selling_price"]
    price.minimum_price = payload.get("minimum_price")
    price.effective_from = _timestamp(payload.get("effective_from"))
    price.effective_to = None
    price.is_active = bool(payload.get("is_active", True))
    price.created_at = _timestamp(payload.get("created_at"))
    price.created_by = payload.get("created_by")


# Master/operational rows use a deliberately small whitelist. This prevents a
# client from turning the sync API into arbitrary SQL while allowing the same
# endpoint to carry all offline-created records.
_SYNC_TABLES = {
    "category": ("categories", {"id", "name", "description", "is_active"}),
    "unit": ("units", {"id", "name", "code", "unit_type", "description", "is_active"}),
    "product": ("products", {"id", "name", "description", "sku", "barcode", "category_id", "base_unit_id", "supplier_id", "reorder_level", "reorder_quantity", "is_active", "created_at", "updated_at", "created_by", "updated_by"}),
    "product_unit": ("product_units", {"id", "product_id", "unit_id", "conversion_ratio", "is_enabled", "display_order", "created_at"}),
    "opening_stock": ("opening_stock", {"id", "product_id", "quantity_base_unit", "cost_per_base_unit", "total_value", "notes", "created_at", "created_by"}),
    "supplier": ("suppliers", {"id", "name", "contact_person", "email", "phone", "address", "city", "state", "country", "postal_code", "payment_terms", "tax_id", "website", "notes", "is_active", "created_at", "updated_at", "created_by", "updated_by"}),
    "customer": ("customers", {"id", "name", "email", "phone", "address", "city", "state", "credit_limit", "credit_used", "is_active", "created_by", "updated_by"}),
    "stock_movement": ("stock_movements", {"id", "product_id", "movement_type", "quantity_base_unit", "unit_id", "quantity_in_unit", "reference_type", "reference_id", "notes", "created_at", "created_by"}),
    "stock_adjustment": ("stock_adjustments", {"id", "product_id", "adjustment_type", "quantity_before", "quantity_adjusted", "quantity_after", "reason", "notes", "created_at", "created_by", "approved_at", "approved_by"}),
    "expense_category": ("expense_categories", {"id", "name", "description", "is_active", "created_at"}),
    "expense": ("expenses", {"id", "category_id", "amount", "description", "vendor", "payment_method", "expense_date", "status", "created_by", "approved_by", "approved_at"}),
    "liability": ("other_liabilities", {"id", "liability_type", "description", "amount", "amount_paid", "due_date", "status", "created_by", "approved_by", "approved_at"}),
    "role": ("role", {"id", "name", "description", "is_active"}),
    "user": ("user", {"id", "username", "email", "password_hash", "passcode_hash", "passcode", "first_name", "last_name", "phone", "role_id", "is_active", "created_at", "updated_at"}),
}


def _lookup_master_id(session: Session, table: str, column: str, value: Any) -> Optional[str]:
    """Resolve a master row by a stable natural key."""
    if not value:
        return None
    allowed = {
        "categories": {"name"},
        "units": {"name", "code"},
        "suppliers": {"name"},
        "user": {"username", "email"},
    }
    if table not in allowed or column not in allowed[table]:
        return None
    quoted_table = '"user"' if table == "user" else f'public."{table}"'
    row = session.execute(
        text(f'SELECT id FROM {quoted_table} WHERE "{column}" = :value LIMIT 1'),
        {"value": value},
    ).first()
    return str(row[0]) if row else None


def _apply_generic_record(session: Session, request: PushRequest) -> None:
    table, allowed = _SYNC_TABLES[request.entity_type]
    payload = dict(request.payload or {})

    # Seeded reference data can have different UUIDs on different offline
    # installations. Treat an existing category/unit with the same natural
    # key as the canonical cloud row instead of raising a unique-key error.
    if request.entity_type == "unit":
        if _lookup_master_id(session, "units", "name", payload.get("name")) or _lookup_master_id(session, "units", "code", payload.get("code")):
            return
    if request.entity_type == "category" and _lookup_master_id(session, "categories", "name", payload.get("name")):
        return

    if request.entity_type == "product":
        payload["base_unit_id"] = (
            _lookup_master_id(session, "units", "code", payload.get("_base_unit_code"))
            or _lookup_master_id(session, "units", "name", payload.get("_base_unit_code"))
            or payload.get("base_unit_id")
        )
        payload["category_id"] = (
            _lookup_master_id(session, "categories", "name", payload.get("_category_name"))
            or payload.get("category_id")
        )
        payload["supplier_id"] = (
            _lookup_master_id(session, "suppliers", "name", payload.get("_supplier_name"))
            or payload.get("supplier_id")
        )

    if request.entity_type == "product_unit":
        payload["unit_id"] = (
            _lookup_master_id(session, "units", "code", payload.get("_unit_code"))
            or _lookup_master_id(session, "units", "name", payload.get("_unit_code"))
            or payload.get("unit_id")
        )

    # User identities are installation-specific. Do not reject a valid
    # product/master row merely because its audit-user UUID is not present in
    # the cloud database.
    if request.entity_type in {"product", "supplier", "customer", "opening_stock", "stock_movement", "stock_adjustment"}:
        for field in ("created_by", "updated_by", "approved_by"):
            if payload.get(field) and not _remote_row_exists(session, "user", payload[field]):
                payload.pop(field, None)

    values = {key: value for key, value in payload.items() if key in allowed and value is not None}
    values["id"] = request.entity_id
    if not values:
        return
    columns = list(values)
    quoted_table = '"user"' if table == "user" else f'public."{table}"'
    names = ", ".join(f'"{column}"' for column in columns)
    binds = ", ".join(f':{column}' for column in columns)
    updates = ", ".join(f'"{column}" = EXCLUDED."{column}"' for column in columns if column != "id")
    sql = f'INSERT INTO {quoted_table} ({names}) VALUES ({binds}) ON CONFLICT ("id") DO UPDATE SET {updates or "id = EXCLUDED.id"}'
    session.execute(text(sql), values)


@app.on_event("startup")
def backfill_existing_sync_events() -> None:
    """Project events recorded by the first sync implementation.

    This makes deployment upgrade-safe: events already present in Supabase
    are not lost merely because the normalized tables were added later.
    """
    session: Session = SessionLocal()
    try:
        events = session.query(SyncEvent).order_by(SyncEvent.event_id.asc()).all()
        for event in events:
            try:
                request = PushRequest(
                    operation_key=event.operation_key,
                    entity_type=event.entity_type,
                    entity_id=event.entity_id,
                    operation=event.operation,
                    payload=event.payload or {},
                )
                if event.entity_type == "sales_order" and event.operation in {"upsert", "create"}:
                    _apply_sales_order(session, request, event.source_device)
                elif event.entity_type == "product_price" and event.operation in {"upsert", "create"}:
                    _apply_product_price(session, request)
                elif event.entity_type in _SYNC_TABLES and event.operation in {"upsert", "create"}:
                    _apply_generic_record(session, request)
                session.commit()
            except Exception:
                # One malformed legacy event must not prevent the API from
                # starting or block valid events from being projected.
                session.rollback()
    finally:
        session.close()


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
            # A previous server version may have stored the event before the
            # business projection was deployed. Replaying the same idempotent
            # request safely backfills the missing domain rows.
            if request.entity_type == "sales_order" and request.operation in {"upsert", "create"}:
                _apply_sales_order(session, request, x_device_id or existing.source_device)
            elif request.entity_type == "product_price" and request.operation in {"upsert", "create"}:
                _apply_product_price(session, request)
            elif request.entity_type in _SYNC_TABLES and request.operation in {"upsert", "create"}:
                _apply_generic_record(session, request)
            session.commit()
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
        if request.entity_type == "sales_order" and request.operation in {"upsert", "create"}:
            _apply_sales_order(session, request, x_device_id)
        elif request.entity_type == "product_price" and request.operation in {"upsert", "create"}:
            _apply_product_price(session, request)
        elif request.entity_type in _SYNC_TABLES and request.operation in {"upsert", "create"}:
            _apply_generic_record(session, request)
        session.commit()
        session.refresh(event)
        return PushResponse(acknowledged=True, operation_key=event.operation_key, version=str(event.event_id), cursor=str(event.event_id))
    except HTTPException:
        session.rollback()
        raise
    except Exception as error:
        session.rollback()
        logger.exception("Sync projection failed for operation %s", request.operation_key)
        raise HTTPException(
            status_code=422,
            detail=f"Sync projection failed: {type(error).__name__}: {error}",
        ) from error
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
