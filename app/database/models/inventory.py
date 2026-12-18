"""
Inventory and stock management models.

Models for suppliers, stock movements, adjustments, purchase orders, and stock take.
Implements complete inventory tracking with Decimal precision.
"""

from decimal import Decimal
from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    Column, String, Text, Numeric, Boolean, DateTime, ForeignKey,
    Integer, Enum as SQLEnum, UniqueConstraint, Index, CheckConstraint
)
from sqlalchemy.orm import relationship
import enum

from app.database.models.base import Base, GUID
from app.core.logger import get_logger

logger = get_logger(__name__)


# ============================================================
# ENUMS
# ============================================================

class StockMovementType(str, enum.Enum):
    """Stock movement types."""
    OPENING = "opening"
    PURCHASE_IN = "purchase_in"
    SALE_OUT = "sale_out"
    RETURN_IN = "return_in"
    ADJUSTMENT = "adjustment"
    LOSS = "loss"
    DAMAGE = "damage"
    TRANSFER = "transfer"


class AdjustmentType(str, enum.Enum):
    """Stock adjustment types."""
    PHYSICAL_COUNT = "physical_count"
    DAMAGE = "damage"
    LOSS = "loss"
    MANUAL_CORRECTION = "manual_correction"
    RECONCILIATION = "reconciliation"
    SAMPLE = "sample"


class PurchaseOrderStatus(str, enum.Enum):
    """Purchase order statuses."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    CONFIRMED = "confirmed"
    PARTIALLY_RECEIVED = "partially_received"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class StockTakeStatus(str, enum.Enum):
    """Stock take statuses."""
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CLOSED = "closed"
    DISCARDED = "discarded"


# ============================================================
# TABLE: Suppliers
# ============================================================

class Supplier(Base):
    """
    Supplier/vendor information.
    
    Maintains supplier details for purchase order management.
    """
    __tablename__ = "suppliers"

    name = Column(String(150), nullable=False, index=True)
    contact_person = Column(String(100), nullable=True)
    email = Column(String(100), nullable=True, index=True)
    phone = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(50), nullable=True)
    state = Column(String(50), nullable=True)
    country = Column(String(50), nullable=True)
    postal_code = Column(String(20), nullable=True)
    
    payment_terms = Column(String(100), nullable=True)  # "Net 30", "COD", etc.
    tax_id = Column(String(50), nullable=True)
    website = Column(String(255), nullable=True)
    
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=True)
    updated_by = Column(GUID(), ForeignKey("users.id"), nullable=True)

    # Relationships
    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")
    products = relationship("Product", back_populates="supplier")

    __table_args__ = (
        Index("idx_suppliers_name", "name"),
        Index("idx_suppliers_email", "email"),
        Index("idx_suppliers_is_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Supplier {self.name}>"


# ============================================================
# TABLE: Stock Movements
# ============================================================

class StockMovement(Base):
    """
    Stock movement record.
    
    Tracks all inventory movements (in/out) with complete audit trail.
    Types: opening, purchase_in, sale_out, return_in, adjustment, loss, damage, transfer
    """
    __tablename__ = "stock_movements"

    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    movement_type = Column(SQLEnum(StockMovementType), nullable=False, index=True)
    
    # Quantity in base unit (positive for in, negative for out)
    quantity_base_unit = Column(Numeric(18, 6), nullable=False)
    
    # Unit used for this movement
    unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False)
    # Quantity in that specific unit
    quantity_in_unit = Column(Numeric(18, 6), nullable=False)
    
    # Reference to source transaction
    reference_type = Column(String(50), nullable=True)  # sales_order, purchase_order, etc.
    reference_id = Column(GUID(), nullable=True)
    
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=True)

    # Relationships
    product = relationship("Product", back_populates="stock_movements")
    unit = relationship("Unit")

    __table_args__ = (
        Index("idx_stock_movements_product", "product_id"),
        Index("idx_stock_movements_type", "movement_type"),
        Index("idx_stock_movements_created", "created_at"),
        Index("idx_stock_movements_reference", "reference_type", "reference_id"),
    )

    def __repr__(self) -> str:
        return f"<StockMovement {self.movement_type}: {self.quantity_base_unit}>"


# ============================================================
# TABLE: Stock Adjustments
# ============================================================

class StockAdjustment(Base):
    """
    Stock adjustment record.
    
    Detailed adjustment records for inventory corrections.
    Types: physical_count, damage, loss, manual_correction, reconciliation, sample
    """
    __tablename__ = "stock_adjustments"

    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    adjustment_type = Column(SQLEnum(AdjustmentType), nullable=False, index=True)
    
    # Stock levels
    quantity_before = Column(Numeric(18, 6), nullable=False)
    quantity_adjusted = Column(Numeric(18, 6), nullable=False)
    quantity_after = Column(Numeric(18, 6), nullable=False)
    
    reason = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    
    # Approval tracking
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approved_by = Column(GUID(), ForeignKey("users.id"), nullable=True)

    # Relationships
    product = relationship("Product", back_populates="stock_adjustments")

    __table_args__ = (
        Index("idx_stock_adjustments_product", "product_id"),
        Index("idx_stock_adjustments_type", "adjustment_type"),
        Index("idx_stock_adjustments_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<StockAdjustment {self.adjustment_type}: {self.quantity_adjusted}>"


# ============================================================
# TABLE: Purchase Orders
# ============================================================

class PurchaseOrder(Base):
    """
    Purchase order from supplier.
    
    Tracks purchase orders with status workflow and financial data.
    """
    __tablename__ = "purchase_orders"

    po_number = Column(String(50), nullable=False, unique=True, index=True)
    supplier_id = Column(GUID(), ForeignKey("suppliers.id"), nullable=False, index=True)
    
    order_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    expected_delivery_date = Column(DateTime, nullable=True)
    actual_delivery_date = Column(DateTime, nullable=True)
    
    # Financial tracking
    total_amount = Column(Numeric(18, 2), nullable=True)
    tax_amount = Column(Numeric(18, 2), nullable=True)
    shipping_cost = Column(Numeric(18, 2), nullable=True)
    
    # Status workflow: draft → submitted → confirmed → partially_received → received
    status = Column(SQLEnum(PurchaseOrderStatus), default=PurchaseOrderStatus.DRAFT, 
                    nullable=False, index=True)
    
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = Column(GUID(), ForeignKey("users.id"), nullable=True)

    # Relationships
    supplier = relationship("Supplier", back_populates="purchase_orders")
    items = relationship("PurchaseOrderItem", back_populates="purchase_order", 
                        cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_purchase_orders_po_number", "po_number"),
        Index("idx_purchase_orders_supplier", "supplier_id"),
        Index("idx_purchase_orders_status", "status"),
        Index("idx_purchase_orders_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<PurchaseOrder {self.po_number}>"


# ============================================================
# TABLE: Purchase Order Items
# ============================================================

class PurchaseOrderItem(Base):
    """
    Purchase order line item.
    
    Tracks ordered and received quantities for each product.
    """
    __tablename__ = "purchase_order_items"

    purchase_order_id = Column(GUID(), ForeignKey("purchase_orders.id", ondelete="CASCADE"),
                               nullable=False, index=True)
    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False)
    
    quantity_ordered = Column(Numeric(18, 6), nullable=False)
    quantity_received = Column(Numeric(18, 6), default=0)
    
    unit_price = Column(Numeric(18, 6), nullable=False)
    total_price = Column(Numeric(18, 6), nullable=False)
    
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    purchase_order = relationship("PurchaseOrder", back_populates="items")
    product = relationship("Product")
    unit = relationship("Unit")

    __table_args__ = (
        Index("idx_po_items_purchase_order", "purchase_order_id"),
        Index("idx_po_items_product", "product_id"),
        CheckConstraint("quantity_ordered > 0", name="ck_po_item_quantity_positive"),
        CheckConstraint("unit_price > 0", name="ck_po_item_price_positive"),
    )

    def __repr__(self) -> str:
        return f"<PurchaseOrderItem {self.quantity_ordered}>"




# ============================================================
# TABLE: Stock Take
# ============================================================

class StockTake(Base):
    """
    Stock take (physical inventory count).
    
    Tracks physical inventory count sessions for reconciliation.
    """
    __tablename__ = "stock_take"

    stock_take_number = Column(String(50), nullable=False, unique=True, index=True)
    
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)
    
    # Status: in_progress → completed → closed
    status = Column(SQLEnum(StockTakeStatus), default=StockTakeStatus.IN_PROGRESS,
                    nullable=False, index=True)
    
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)
    
    completed_at = Column(DateTime, nullable=True)
    completed_by = Column(GUID(), ForeignKey("users.id"), nullable=True)

    # Relationships
    items = relationship("StockTakeItem", back_populates="stock_take",
                        cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_stock_take_number", "stock_take_number"),
        Index("idx_stock_take_status", "status"),
        Index("idx_stock_take_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<StockTake {self.stock_take_number}>"


# ============================================================
# TABLE: Stock Take Items
# ============================================================

class StockTakeItem(Base):
    """
    Stock take line item.
    
    Records physical count results for each product.
    Variance = physical_quantity - system_quantity
    """
    __tablename__ = "stock_take_items"

    stock_take_id = Column(GUID(), ForeignKey("stock_take.id", ondelete="CASCADE"),
                           nullable=False, index=True)
    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False)
    
    # Quantities
    system_quantity = Column(Numeric(18, 6), nullable=True)  # From system before count
    physical_quantity = Column(Numeric(18, 6), nullable=False)  # What was counted
    variance = Column(Numeric(18, 6), nullable=True)  # physical - system
    
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)

    # Relationships
    stock_take = relationship("StockTake", back_populates="items")
    product = relationship("Product")
    unit = relationship("Unit")

    __table_args__ = (
        Index("idx_stock_take_items_stock_take", "stock_take_id"),
        Index("idx_stock_take_items_product", "product_id"),
        UniqueConstraint("stock_take_id", "product_id", 
                        name="uq_stock_take_product"),
    )

    def __repr__(self) -> str:
        return f"<StockTakeItem variance: {self.variance}>"
