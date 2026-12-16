"""Sales, customer, payment, and invoice models for the POS workflow."""

from datetime import datetime
from decimal import Decimal
import enum

from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, ForeignKey, Index,
    Numeric, String, Text, Enum as SQLEnum,
)
from sqlalchemy.orm import relationship

from app.database.models.base import Base, GUID


class SalesOrderStatus(str, enum.Enum):
    DRAFT = "draft"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    TRANSFER = "transfer"
    POS = "pos"
    CREDIT = "credit"
    MIXED = "mixed"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class InvoiceStatus(str, enum.Enum):
    DRAFT = "draft"
    ISSUED = "issued"
    PAID = "paid"
    CANCELLED = "cancelled"


class ReturnStatus(str, enum.Enum):
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Customer(Base):
    """Customer account and credit profile."""

    __tablename__ = "customers"

    name = Column(String(150), nullable=False, index=True)
    email = Column(String(150), nullable=True, index=True)
    phone = Column(String(30), nullable=True, index=True)
    address = Column(Text, nullable=True)
    city = Column(String(80), nullable=True)
    state = Column(String(80), nullable=True)
    credit_limit = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    credit_used = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=True)
    updated_by = Column(GUID(), ForeignKey("users.id"), nullable=True)

    sales_orders = relationship("SalesOrder", back_populates="customer")

    __table_args__ = (
        CheckConstraint("credit_limit >= 0", name="ck_customer_credit_limit"),
        CheckConstraint("credit_used >= 0", name="ck_customer_credit_used"),
        Index("idx_customer_name_phone", "name", "phone"),
    )


class SalesOrder(Base):
    """Atomic sales transaction header."""

    __tablename__ = "sales_orders"

    order_number = Column(String(50), nullable=False, unique=True, index=True)
    customer_id = Column(GUID(), ForeignKey("customers.id"), nullable=True, index=True)
    order_date = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    completed_at = Column(DateTime, nullable=True)
    subtotal = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    discount_amount = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    tax_amount = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    total_amount = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    payment_method = Column(SQLEnum(PaymentMethod), nullable=True, index=True)
    amount_paid = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    change_amount = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    status = Column(
        SQLEnum(SalesOrderStatus), default=SalesOrderStatus.DRAFT,
        nullable=False, index=True,
    )
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False, index=True)
    notes = Column(Text, nullable=True)

    customer = relationship("Customer", back_populates="sales_orders")
    items = relationship(
        "SalesOrderItem", back_populates="sales_order", cascade="all, delete-orphan"
    )
    payments = relationship(
        "Payment", back_populates="sales_order", cascade="all, delete-orphan"
    )
    invoices = relationship(
        "Invoice", back_populates="sales_order", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("subtotal >= 0", name="ck_sales_order_subtotal"),
        CheckConstraint("discount_amount >= 0", name="ck_sales_order_discount"),
        CheckConstraint("total_amount >= 0", name="ck_sales_order_total"),
        Index("idx_sales_order_date_status", "order_date", "status"),
    )


class SalesOrderItem(Base):
    """Sale line with historical price and cost snapshots."""

    __tablename__ = "sales_order_items"

    sales_order_id = Column(
        GUID(), ForeignKey("sales_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    product_unit_id = Column(GUID(), ForeignKey("product_units.id"), nullable=True)
    unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False)
    quantity = Column(Numeric(18, 6), nullable=False)
    base_quantity = Column(Numeric(18, 6), nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    unit_cost = Column(Numeric(15, 2), nullable=True)
    discount_percent = Column(Numeric(5, 2), default=Decimal("0"), nullable=False)
    discount_amount = Column(Numeric(15, 2), default=Decimal("0"), nullable=False)
    item_total = Column(Numeric(15, 2), nullable=False)
    notes = Column(Text, nullable=True)

    sales_order = relationship("SalesOrder", back_populates="items")
    product = relationship("Product")
    unit = relationship("Unit")
    product_unit = relationship("ProductUnit")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_sale_item_quantity"),
        CheckConstraint("base_quantity > 0", name="ck_sale_item_base_quantity"),
        CheckConstraint("unit_price >= 0", name="ck_sale_item_price"),
        CheckConstraint(
            "discount_percent >= 0 AND discount_percent <= 100",
            name="ck_sale_item_discount",
        ),
    )


class Payment(Base):
    """Payment allocation attached to a sales order."""

    __tablename__ = "payments"

    sales_order_id = Column(
        GUID(), ForeignKey("sales_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    payment_method = Column(SQLEnum(PaymentMethod), nullable=False, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    reference_number = Column(String(100), nullable=True)
    status = Column(
        SQLEnum(PaymentStatus), default=PaymentStatus.COMPLETED,
        nullable=False, index=True,
    )
    processed_at = Column(DateTime, nullable=True)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)

    sales_order = relationship("SalesOrder", back_populates="payments")

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payment_amount"),
    )


class Invoice(Base):
    """Immutable invoice identity and customer snapshot."""

    __tablename__ = "invoices"

    invoice_number = Column(String(50), nullable=False, unique=True, index=True)
    sales_order_id = Column(
        GUID(), ForeignKey("sales_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_name = Column(String(150), nullable=False)
    customer_email = Column(String(150), nullable=True)
    customer_phone = Column(String(30), nullable=True)
    invoice_date = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    status = Column(
        SQLEnum(InvoiceStatus), default=InvoiceStatus.ISSUED,
        nullable=False, index=True,
    )
    pdf_path = Column(String(500), nullable=True)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)

    sales_order = relationship("SalesOrder", back_populates="invoices")


class SalesReturn(Base):
    """Full-sale return record used for auditable stock reversals."""

    __tablename__ = "sales_returns"

    sales_order_id = Column(
        GUID(), ForeignKey("sales_orders.id"), nullable=False, unique=True, index=True
    )
    return_number = Column(String(50), nullable=False, unique=True, index=True)
    total_amount = Column(Numeric(15, 2), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(
        SQLEnum(ReturnStatus), default=ReturnStatus.COMPLETED,
        nullable=False, index=True,
    )
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)

    sales_order = relationship("SalesOrder")
    items = relationship("SalesReturnItem", back_populates="sales_return", cascade="all, delete-orphan")


class SalesReturnItem(Base):
    """Snapshot of the quantities reversed by a return."""

    __tablename__ = "sales_return_items"

    sales_return_id = Column(
        GUID(), ForeignKey("sales_returns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sales_order_item_id = Column(GUID(), ForeignKey("sales_order_items.id"), nullable=False)
    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False)
    quantity = Column(Numeric(18, 6), nullable=False)
    base_quantity = Column(Numeric(18, 6), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)

    sales_return = relationship("SalesReturn", back_populates="items")
