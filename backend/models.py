"""Server-side append-only sync event stream."""

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Index, Integer, JSON, Numeric, String, Text
from sqlalchemy.types import Uuid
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


class CloudSalesOrder(ServerBase):
    """Cloud projection of a completed POS order.

    These tables deliberately do not declare foreign keys to the existing
    company tables. The Supabase project already contains those tables and
    versions of the schema use both ``user`` and ``users`` for account names.
    The IDs are still UUIDs and are validated by the desktop client before
    they enter the outbox.
    """

    __tablename__ = "sales_orders"

    id = Column(Uuid(as_uuid=False), primary_key=True)
    order_number = Column(String(50), unique=True, nullable=False, index=True)
    customer_id = Column(Uuid(as_uuid=False), nullable=True, index=True)
    order_date = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    subtotal = Column(Numeric(18, 2), nullable=False, default=0)
    discount_amount = Column(Numeric(18, 2), nullable=False, default=0)
    tax_amount = Column(Numeric(18, 2), nullable=False, default=0)
    total_amount = Column(Numeric(18, 2), nullable=False, default=0)
    payment_method = Column(String(20), nullable=True)
    amount_paid = Column(Numeric(18, 2), nullable=False, default=0)
    change_amount = Column(Numeric(18, 2), nullable=False, default=0)
    status = Column(String(20), nullable=False, default="completed", index=True)
    created_by = Column(Uuid(as_uuid=False), nullable=True, index=True)
    notes = Column(Text, nullable=True)
    source_device = Column(String(160), nullable=True)
    synced_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class CloudSalesOrderItem(ServerBase):
    __tablename__ = "sales_order_items"

    id = Column(Uuid(as_uuid=False), primary_key=True)
    sales_order_id = Column(Uuid(as_uuid=False), nullable=False, index=True)
    product_id = Column(Uuid(as_uuid=False), nullable=False, index=True)
    product_unit_id = Column(Uuid(as_uuid=False), nullable=True)
    unit_id = Column(Uuid(as_uuid=False), nullable=False)
    quantity = Column(Numeric(18, 6), nullable=False)
    base_quantity = Column(Numeric(18, 6), nullable=False)
    unit_price = Column(Numeric(18, 2), nullable=False)
    unit_cost = Column(Numeric(18, 2), nullable=True)
    discount_percent = Column(Numeric(8, 2), nullable=False, default=0)
    discount_amount = Column(Numeric(18, 2), nullable=False, default=0)
    item_total = Column(Numeric(18, 2), nullable=False)
    notes = Column(Text, nullable=True)


class CloudPayment(ServerBase):
    __tablename__ = "payments"

    id = Column(Uuid(as_uuid=False), primary_key=True)
    sales_order_id = Column(Uuid(as_uuid=False), nullable=False, index=True)
    payment_method = Column(String(20), nullable=False, index=True)
    amount = Column(Numeric(18, 2), nullable=False)
    reference_number = Column(String(100), nullable=True)
    status = Column(String(20), nullable=False, default="completed")
    processed_at = Column(DateTime, nullable=True)
    created_by = Column(Uuid(as_uuid=False), nullable=True)


class CloudInvoice(ServerBase):
    __tablename__ = "invoices"

    id = Column(Uuid(as_uuid=False), primary_key=True)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    sales_order_id = Column(Uuid(as_uuid=False), nullable=False, index=True)
    customer_name = Column(String(150), nullable=False)
    customer_email = Column(String(150), nullable=True)
    customer_phone = Column(String(30), nullable=True)
    invoice_date = Column(DateTime, nullable=False)
    status = Column(String(20), nullable=False, default="paid")
    pdf_path = Column(String(500), nullable=True)
    created_by = Column(Uuid(as_uuid=False), nullable=True)


class CloudStockMovement(ServerBase):
    __tablename__ = "stock_movements"

    id = Column(Uuid(as_uuid=False), primary_key=True)
    product_id = Column(Uuid(as_uuid=False), nullable=False, index=True)
    movement_type = Column(String(50), nullable=False, index=True)
    quantity_base_unit = Column(Numeric(18, 6), nullable=False)
    unit_id = Column(Uuid(as_uuid=False), nullable=False)
    quantity_in_unit = Column(Numeric(18, 6), nullable=False)
    reference_type = Column(String(50), nullable=True)
    reference_id = Column(Uuid(as_uuid=False), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    created_by = Column(Uuid(as_uuid=False), nullable=True)


class CloudProductPrice(ServerBase):
    """Price history projected from an offline admin price change."""

    __tablename__ = "product_prices"

    id = Column(Uuid(as_uuid=False), primary_key=True)
    product_id = Column(Uuid(as_uuid=False), nullable=False, index=True)
    product_unit_id = Column(Uuid(as_uuid=False), nullable=True)
    selling_price = Column(Numeric(18, 6), nullable=False)
    minimum_price = Column(Numeric(18, 6), nullable=True)
    effective_from = Column(DateTime, nullable=False, default=datetime.utcnow)
    effective_to = Column(DateTime, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    created_by = Column(Uuid(as_uuid=False), nullable=True)
