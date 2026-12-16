"""
Product and inventory models.

Models for products, categories, units, pricing, and opening stock.
Supports flexible multi-unit product systems with accurate conversions.
"""

from decimal import Decimal
from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    Column, String, Text, Numeric, Boolean, DateTime, ForeignKey,
    UniqueConstraint, Index, CheckConstraint
)
from sqlalchemy.orm import relationship

from app.database.models.base import Base, GUID
from app.core.logger import get_logger

logger = get_logger(__name__)


class Category(Base):
    """
    Product category.
    
    Organizes products into categories for easier management and filtering.
    """
    __tablename__ = "categories"

    name = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Relationships
    products = relationship("Product", back_populates="category")

    __table_args__ = (
        UniqueConstraint("name", name="uq_category_name"),
        Index("idx_category_name", "name"),
        Index("idx_category_is_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Category {self.name}>"


class Unit(Base):
    """
    Unit of measurement.
    
    Predefined units like pieces, kg, liters, meters, etc.
    Each product can use multiple units with conversion ratios.
    """
    __tablename__ = "units"

    # Unit name: "Pieces", "Kilogram", "Liter", etc.
    name = Column(String(50), nullable=False, unique=True, index=True)
    # Short code: "pcs", "kg", "l", "m", etc.
    code = Column(String(10), nullable=False, unique=True, index=True)
    # Unit type: "count", "weight", "volume", "length", etc.
    unit_type = Column(String(50), nullable=False, index=True)
    
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Relationships
    products = relationship("Product", back_populates="base_unit")
    product_units = relationship("ProductUnit", back_populates="unit", cascade="all, delete-orphan")
    unit_conversions_from = relationship(
        "UnitConversion",
        foreign_keys="UnitConversion.from_unit_id",
        back_populates="from_unit"
    )
    unit_conversions_to = relationship(
        "UnitConversion",
        foreign_keys="UnitConversion.to_unit_id",
        back_populates="to_unit"
    )

    __table_args__ = (
        UniqueConstraint("name", name="uq_unit_name"),
        UniqueConstraint("code", name="uq_unit_code"),
        Index("idx_unit_name", "name"),
        Index("idx_unit_code", "code"),
        Index("idx_unit_type", "unit_type"),
        Index("idx_unit_is_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Unit {self.code}>"


class UnitConversion(Base):
    """
    Unit conversion ratios.
    
    Defines how to convert between units (e.g., 1 kg = 1000 g).
    Can be used globally or product-specific.
    """
    __tablename__ = "unit_conversions"

    # Units being converted
    from_unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False, index=True)
    to_unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False, index=True)
    
    # Conversion ratio: to_quantity = from_quantity * ratio
    # E.g., 1 kg to 1000 g: ratio = 1000
    ratio = Column(Numeric(18, 6), nullable=False)  # Use Decimal for precision
    
    # Optional product_id for product-specific conversions
    # If NULL, this is a global conversion
    product_id = Column(GUID(), ForeignKey("products.id"), nullable=True, index=True)
    
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Relationships
    from_unit = relationship(
        "Unit",
        foreign_keys=[from_unit_id],
        back_populates="unit_conversions_from"
    )
    to_unit = relationship(
        "Unit",
        foreign_keys=[to_unit_id],
        back_populates="unit_conversions_to"
    )
    product = relationship("Product", back_populates="custom_conversions")

    __table_args__ = (
        UniqueConstraint(
            "from_unit_id", "to_unit_id", "product_id",
            name="uq_conversion_from_to_product"
        ),
        Index("idx_conversion_from_unit", "from_unit_id"),
        Index("idx_conversion_to_unit", "to_unit_id"),
        Index("idx_conversion_product", "product_id"),
        CheckConstraint("ratio > 0", name="ck_conversion_ratio_positive"),
    )

    def __repr__(self) -> str:
        return f"<UnitConversion {self.from_unit_id} → {self.to_unit_id}>"


class Product(Base):
    """
    Product master.
    
    Core product information including name, SKU, category, base unit.
    Products can be sold in multiple units with different prices.
    """
    __tablename__ = "products"

    # Product name
    name = Column(String(200), nullable=False, index=True)
    # Stock Keeping Unit (unique product identifier)
    sku = Column(String(50), nullable=False, unique=True, index=True)
    # Optional barcode used for fast POS lookup.
    barcode = Column(String(100), nullable=True, index=True)
    
    # Category
    category_id = Column(GUID(), ForeignKey("categories.id"), nullable=False, index=True)
    
    # Base unit (smallest standard unit for this product)
    # E.g., "pieces" for items, "kg" for commodities
    base_unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False, index=True)
    
    # Preferred supplier (optional)
    supplier_id = Column(GUID(), ForeignKey("suppliers.id"), nullable=True, index=True)
    
    # Reorder management
    reorder_level = Column(Numeric(18, 6), nullable=True)  # Stock level to trigger reorder
    reorder_quantity = Column(Numeric(18, 6), nullable=True)  # Standard reorder quantity
    
    # Product description
    description = Column(Text, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    
    # Tracking fields
    registered_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    category = relationship("Category", back_populates="products")
    base_unit = relationship("Unit", back_populates="products")
    supplier = relationship("Supplier", back_populates="products")
    
    product_units = relationship(
        "ProductUnit",
        back_populates="product",
        cascade="all, delete-orphan"
    )
    product_prices = relationship(
        "ProductPrice",
        back_populates="product",
        cascade="all, delete-orphan"
    )
    opening_stocks = relationship(
        "OpeningStock",
        back_populates="product",
        cascade="all, delete-orphan"
    )
    custom_conversions = relationship(
        "UnitConversion",
        back_populates="product",
        cascade="all, delete-orphan"
    )
    
    # Phase 3: Inventory relationships
    stock_movements = relationship(
        "StockMovement",
        back_populates="product",
        cascade="all, delete-orphan"
    )
    stock_adjustments = relationship(
        "StockAdjustment",
        back_populates="product",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("sku", name="uq_product_sku"),
        Index("idx_product_name", "name"),
        Index("idx_product_sku", "sku"),
        Index("idx_product_category", "category_id"),
        Index("idx_product_is_active", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Product {self.sku} - {self.name}>"


class ProductUnit(Base):
    """
    Product unit availability.
    
    Specifies which units can be used for a product.
    For example, a product might be sold in pieces, boxes (10 pieces), or pallets (100 pieces).
    """
    __tablename__ = "product_units"

    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    unit_id = Column(GUID(), ForeignKey("units.id"), nullable=False, index=True)
    
    # Conversion ratio from base unit
    # E.g., if base unit is pieces and this is "box":
    # conversion_ratio = 10 (1 box = 10 pieces)
    conversion_ratio = Column(Numeric(18, 6), nullable=False)
    
    # Is this unit enabled for this product?
    is_enabled = Column(Boolean, default=True, nullable=False, index=True)
    
    # Order for display (which unit shows first)
    display_order = Column(String(50), default="0", nullable=False)

    # Relationships
    product = relationship("Product", back_populates="product_units")
    unit = relationship("Unit", back_populates="product_units")

    __table_args__ = (
        UniqueConstraint(
            "product_id", "unit_id",
            name="uq_product_unit"
        ),
        Index("idx_product_unit_product", "product_id"),
        Index("idx_product_unit_unit", "unit_id"),
        Index("idx_product_unit_enabled", "is_enabled"),
        CheckConstraint("conversion_ratio > 0", name="ck_product_unit_ratio_positive"),
    )

    def __repr__(self) -> str:
        return f"<ProductUnit product_id={self.product_id} unit_id={self.unit_id}>"


class ProductPrice(Base):
    """
    Product price history.
    
    Tracks all selling prices for a product across different units.
    Maintains price history for cost tracking and reporting.
    """
    __tablename__ = "product_prices"

    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    # Price is per product_unit if specified, otherwise per base unit
    product_unit_id = Column(GUID(), ForeignKey("product_units.id"), nullable=True, index=True)
    
    # Selling price
    selling_price = Column(Numeric(15, 2), nullable=False)
    
    # Optional minimum selling price
    minimum_price = Column(Numeric(15, 2), nullable=True)
    
    # Date this price became effective
    effective_from = Column(DateTime, default=datetime.utcnow, nullable=False)
    # Date this price is no longer effective (NULL = still active)
    effective_to = Column(DateTime, nullable=True)
    
    # Is this the current active price?
    is_active = Column(Boolean, default=True, nullable=False, index=True)

    # Relationships
    product = relationship("Product", back_populates="product_prices")

    __table_args__ = (
        Index("idx_product_price_product", "product_id"),
        Index("idx_product_price_active", "is_active"),
        Index("idx_product_price_effective", "effective_from", "effective_to"),
        CheckConstraint("selling_price >= 0", name="ck_product_price_positive"),
        CheckConstraint("minimum_price IS NULL OR minimum_price >= 0", name="ck_product_min_price_positive"),
    )

    def __repr__(self) -> str:
        return f"<ProductPrice product_id={self.product_id} price={self.selling_price}>"


class OpeningStock(Base):
    """
    Product opening stock record.
    
    Records the initial stock quantity and cost when a product is registered.
    Used to calculate opening inventory value.
    """
    __tablename__ = "opening_stocks"

    product_id = Column(GUID(), ForeignKey("products.id"), nullable=False, index=True)
    
    # Quantity in base unit
    quantity_base_unit = Column(Numeric(15, 6), nullable=False)
    
    # Actual cost per base unit (required for valuation)
    # E.g., if purchased 100 kg at ₦50,000 total: cost_per_base_unit = 500
    cost_per_base_unit = Column(Numeric(15, 2), nullable=False)
    
    # Total opening value
    total_value = Column(Numeric(15, 2), nullable=False)
    
    # Date of opening stock
    stock_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Optional notes about where stock came from
    notes = Column(Text, nullable=True)

    # Relationships
    product = relationship("Product", back_populates="opening_stocks")

    __table_args__ = (
        Index("idx_opening_stock_product", "product_id"),
        Index("idx_opening_stock_date", "stock_date"),
        CheckConstraint("quantity_base_unit >= 0", name="ck_opening_stock_qty_positive"),
        CheckConstraint("cost_per_base_unit > 0", name="ck_opening_stock_cost_positive"),
        CheckConstraint("total_value >= 0", name="ck_opening_stock_value_positive"),
    )

    def __repr__(self) -> str:
        return f"<OpeningStock product_id={self.product_id} qty={self.quantity_base_unit}>"
