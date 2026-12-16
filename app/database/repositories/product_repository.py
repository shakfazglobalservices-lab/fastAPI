"""
Product repository for database operations.

Implements CRUD operations and search for products, categories, units, and pricing.
"""

from typing import Optional, List, Dict, Any
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, or_, func
from sqlalchemy.orm import Session

from app.database.models.product import (
    Product, Category, Unit, ProductUnit, ProductPrice, OpeningStock, UnitConversion
)
from app.core.logger import get_logger
from app.core.exceptions import RecordNotFound, DatabaseError, ValidationError

logger = get_logger(__name__)


class CategoryRepository:
    """Repository for Category operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def create(self, name: str, description: Optional[str] = None) -> Category:
        """
        Create new category.
        
        Args:
            name: Category name
            description: Optional description
            
        Returns:
            Created Category instance
            
        Raises:
            ValidationError: If name is empty or already exists
        """
        if not name or not name.strip():
            raise ValidationError("Category name cannot be empty")
        
        # Check if exists
        existing = self.session.query(Category).filter(Category.name == name.strip()).first()
        if existing:
            raise ValidationError(f"Category '{name}' already exists")
        
        category = Category(name=name.strip(), description=description)
        self.session.add(category)
        self.session.flush()
        logger.info(f"Created category: {category.id} - {name}")
        return category

    def get_active(self) -> List[Category]:
        """Get all active categories."""
        return self.session.query(Category).filter(Category.is_active == True).all()

    def read(self, category_id: UUID) -> Optional[Category]:
        """Get category by ID."""
        return self.session.query(Category).filter(Category.id == category_id).first()

    def read_or_404(self, category_id: UUID) -> Category:
        """Get category or raise 404."""
        cat = self.read(category_id)
        if not cat:
            raise RecordNotFound(f"Category not found: {category_id}")
        return cat


class UnitRepository:
    """Repository for Unit operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def create(self, name: str, code: str, unit_type: str, description: Optional[str] = None) -> Unit:
        """
        Create new unit.
        
        Args:
            name: Unit name (e.g., "Kilogram")
            code: Unit code (e.g., "kg")
            unit_type: Unit type (e.g., "weight", "volume", "count")
            description: Optional description
            
        Returns:
            Created Unit instance
        """
        if not name or not code or not unit_type:
            raise ValidationError("Name, code, and type are required")
        
        unit = Unit(name=name, code=code, unit_type=unit_type, description=description)
        self.session.add(unit)
        self.session.flush()
        logger.info(f"Created unit: {code}")
        return unit

    def get_active(self) -> List[Unit]:
        """Get all active units."""
        return self.session.query(Unit).filter(Unit.is_active == True).all()

    def get_by_code(self, code: str) -> Optional[Unit]:
        """Get unit by code."""
        return self.session.query(Unit).filter(Unit.code == code).first()

    def read(self, unit_id: UUID) -> Optional[Unit]:
        """Get unit by ID."""
        return self.session.query(Unit).filter(Unit.id == unit_id).first()


class ProductRepository:
    """Repository for Product operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def create(
        self,
        name: str,
        sku: str,
        category_id: UUID,
        base_unit_id: UUID,
        barcode: Optional[str] = None,
        description: Optional[str] = None
    ) -> Product:
        """
        Create new product.
        
        Args:
            name: Product name
            sku: Stock keeping unit (must be unique)
            category_id: Category ID
            base_unit_id: Base unit ID
            barcode: Optional barcode
            description: Optional description
            
        Returns:
            Created Product instance
            
        Raises:
            ValidationError: If validation fails
        """
        if not name or not sku:
            raise ValidationError("Product name and SKU are required")
        
        # Check SKU uniqueness
        existing = self.session.query(Product).filter(Product.sku == sku).first()
        if existing:
            raise ValidationError(f"SKU '{sku}' already exists")
        
        # Validate category exists
        category = self.session.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise ValidationError(f"Category not found: {category_id}")
        
        # Validate base unit exists
        unit = self.session.query(Unit).filter(Unit.id == base_unit_id).first()
        if not unit:
            raise ValidationError(f"Unit not found: {base_unit_id}")
        
        product = Product(
            name=name,
            sku=sku,
            category_id=category_id,
            base_unit_id=base_unit_id,
            barcode=barcode,
            description=description
        )
        self.session.add(product)
        self.session.flush()
        logger.info(f"Created product: {sku} - {name}")
        return product

    def search(
        self,
        query: Optional[str] = None,
        category_id: Optional[UUID] = None,
        is_active: Optional[bool] = True
    ) -> List[Product]:
        """
        Search products by name, SKU, or barcode.
        
        Args:
            query: Search query (name, SKU, or barcode)
            category_id: Filter by category
            is_active: Filter by active status
            
        Returns:
            List of matching products
        """
        q = self.session.query(Product)
        
        if is_active is not None:
            q = q.filter(Product.is_active == is_active)
        
        if category_id:
            q = q.filter(Product.category_id == category_id)
        
        if query:
            # Search in name, SKU, barcode (case-insensitive)
            search_term = f"%{query}%"
            q = q.filter(
                or_(
                    Product.name.ilike(search_term),
                    Product.sku.ilike(search_term),
                    Product.barcode.ilike(search_term)
                )
            )
        
        return q.order_by(Product.name).all()

    def get_by_sku(self, sku: str) -> Optional[Product]:
        """Get product by SKU."""
        return self.session.query(Product).filter(Product.sku == sku).first()

    def get_by_barcode(self, barcode: str) -> Optional[Product]:
        """Get product by barcode."""
        return self.session.query(Product).filter(Product.barcode == barcode).first()

    def read(self, product_id: UUID) -> Optional[Product]:
        """Get product by ID."""
        return self.session.query(Product).filter(Product.id == product_id).first()

    def read_or_404(self, product_id: UUID) -> Product:
        """Get product or raise 404."""
        product = self.read(product_id)
        if not product:
            raise RecordNotFound(f"Product not found: {product_id}")
        return product

    def get_all_active(self) -> List[Product]:
        """Get all active products."""
        return self.session.query(Product)\
            .filter(Product.is_active == True)\
            .order_by(Product.name)\
            .all()


class ProductUnitRepository:
    """Repository for ProductUnit operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def add_unit(
        self,
        product_id: UUID,
        unit_id: UUID,
        conversion_ratio: Decimal,
        is_enabled: bool = True,
        display_order: int = 0
    ) -> ProductUnit:
        """
        Add a unit to a product.
        
        Args:
            product_id: Product ID
            unit_id: Unit ID
            conversion_ratio: Conversion ratio from base unit
            is_enabled: Whether unit is enabled
            display_order: Display order
            
        Returns:
            Created ProductUnit
        """
        if conversion_ratio <= 0:
            raise ValidationError("Conversion ratio must be positive")
        
        # Check if already exists
        existing = self.session.query(ProductUnit).filter(
            and_(
                ProductUnit.product_id == product_id,
                ProductUnit.unit_id == unit_id
            )
        ).first()
        
        if existing:
            raise ValidationError("Unit already added to this product")
        
        pu = ProductUnit(
            product_id=product_id,
            unit_id=unit_id,
            conversion_ratio=conversion_ratio,
            is_enabled=is_enabled,
            display_order=str(display_order)
        )
        self.session.add(pu)
        self.session.flush()
        logger.info(f"Added unit to product: {product_id}")
        return pu

    def get_product_units(self, product_id: UUID, enabled_only: bool = False) -> List[ProductUnit]:
        """Get all units for a product."""
        q = self.session.query(ProductUnit).filter(ProductUnit.product_id == product_id)
        
        if enabled_only:
            q = q.filter(ProductUnit.is_enabled == True)
        
        return q.order_by(ProductUnit.display_order).all()


class ProductPriceRepository:
    """Repository for ProductPrice operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def set_price(
        self,
        product_id: UUID,
        selling_price: Decimal,
        product_unit_id: Optional[UUID] = None,
        minimum_price: Optional[Decimal] = None
    ) -> ProductPrice:
        """
        Set selling price for product.
        
        Deactivates old prices and creates new one.
        
        Args:
            product_id: Product ID
            selling_price: New selling price
            product_unit_id: Optional product unit (if NULL, applies to base unit)
            minimum_price: Optional minimum price
            
        Returns:
            Created ProductPrice
        """
        if selling_price <= 0:
            raise ValidationError("Selling price must be positive")
        
        if minimum_price and minimum_price < 0:
            raise ValidationError("Minimum price cannot be negative")
        
        # Deactivate old prices for this product/unit
        old_prices = self.session.query(ProductPrice).filter(
            and_(
                ProductPrice.product_id == product_id,
                ProductPrice.product_unit_id == product_unit_id,
                ProductPrice.is_active == True
            )
        ).all()
        
        for old_price in old_prices:
            old_price.is_active = False
            old_price.effective_to = func.now()
        
        # Create new price
        new_price = ProductPrice(
            product_id=product_id,
            product_unit_id=product_unit_id,
            selling_price=selling_price,
            minimum_price=minimum_price,
            is_active=True
        )
        self.session.add(new_price)
        self.session.flush()
        logger.info(f"Set price for product {product_id}: {selling_price}")
        return new_price

    def get_active_price(
        self,
        product_id: UUID,
        product_unit_id: Optional[UUID] = None
    ) -> Optional[ProductPrice]:
        """Get the latest active price applicable to a product/unit.

        A product-level price (``product_unit_id IS NULL``) is a valid
        fallback for every unit.  Compare it by effective date with the
        unit-specific price so a newer admin update cannot be hidden by an
        older price created during product registration.
        """
        query = self.session.query(ProductPrice).filter(
            ProductPrice.product_id == product_id,
            ProductPrice.is_active.is_(True),
        )
        if product_unit_id is not None:
            query = query.filter(
                (ProductPrice.product_unit_id == product_unit_id)
                | ProductPrice.product_unit_id.is_(None)
            )
        return query.order_by(ProductPrice.effective_from.desc()).first()

    def get_price_history(self, product_id: UUID) -> List[ProductPrice]:
        """Get price history for product."""
        return self.session.query(ProductPrice)\
            .filter(ProductPrice.product_id == product_id)\
            .order_by(ProductPrice.effective_from.desc())\
            .all()


class OpeningStockRepository:
    """Repository for OpeningStock operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def record(
        self,
        product_id: UUID,
        quantity_base_unit: Decimal,
        cost_per_base_unit: Decimal,
        notes: Optional[str] = None
    ) -> OpeningStock:
        """
        Record opening stock for product.
        
        Args:
            product_id: Product ID
            quantity_base_unit: Quantity in base unit
            cost_per_base_unit: Cost per base unit
            notes: Optional notes
            
        Returns:
            Created OpeningStock
        """
        if quantity_base_unit < 0:
            raise ValidationError("Quantity cannot be negative")
        
        if cost_per_base_unit <= 0:
            raise ValidationError("Cost per unit must be positive")
        
        # Calculate total value
        total_value = quantity_base_unit * cost_per_base_unit
        
        os = OpeningStock(
            product_id=product_id,
            quantity_base_unit=quantity_base_unit,
            cost_per_base_unit=cost_per_base_unit,
            total_value=total_value,
            notes=notes
        )
        self.session.add(os)
        self.session.flush()
        logger.info(f"Recorded opening stock for product {product_id}: {quantity_base_unit}")
        return os

    def get_product_opening_stock(self, product_id: UUID) -> Optional[OpeningStock]:
        """Get opening stock for product."""
        return self.session.query(OpeningStock)\
            .filter(OpeningStock.product_id == product_id)\
            .first()

    def get_total_opening_value(self) -> Decimal:
        """Get total value of all opening stock."""
        result = self.session.query(func.sum(OpeningStock.total_value)).scalar()
        return result or Decimal(0)
