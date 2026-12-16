"""
Product service for product operations.

Handles product registration, updates, pricing, and unit management.
Coordinates between repositories for atomic operations.
"""

from typing import Optional, List, Dict, Any, Tuple
from uuid import UUID
from decimal import Decimal
from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.core.exceptions import (
    ValidationError,
    RecordNotFound,
    DatabaseError,
)
from app.database.repositories.repository_factory import RepositoryFactory
from app.services.sync_service import SyncService
from app.services.sync_payload import queue_model
from app.database.models.product import (
    Product, Category, Unit, ProductUnit, ProductPrice, OpeningStock
)

logger = get_logger(__name__)


class ProductService:
    """
    Product management service.
    
    Handles product registration, updates, pricing, and unit management.
    Uses Decimal for all numeric operations to ensure precision.
    """

    def __init__(self, session: Session):
        """
        Initialize product service.
        
        Args:
            session: Database session
        """
        self.session = session
        self.repos = RepositoryFactory(session)

    def register_product(
        self,
        name: str,
        sku: str,
        category_id: UUID,
        base_unit_id: UUID,
        barcode: Optional[str] = None,
        description: Optional[str] = None
    ) -> Product:
        """
        Register a new product.
        
        Args:
            name: Product name
            sku: Stock keeping unit (must be unique)
            category_id: Category ID
            base_unit_id: Base unit ID
            barcode: Optional barcode
            description: Optional description
            
        Returns:
            Created Product
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            product = self.repos.product.create(
                name=name,
                sku=sku,
                category_id=category_id,
                base_unit_id=base_unit_id,
                barcode=barcode,
                description=description
            )
            self.repos.commit()
            queue_model(self.session, "product", product)
            self.repos.commit()
            logger.info(f"Registered product: {sku}")
            return product
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error registering product: {e}")
            raise

    def update_product(
        self,
        product_id: UUID,
        name: Optional[str] = None,
        barcode: Optional[str] = None,
        description: Optional[str] = None,
        is_active: Optional[bool] = None,
        category_id: Optional[UUID] = None,
    ) -> Product:
        """
        Update product information.
        
        Args:
            product_id: Product ID
            name: New name (optional)
            barcode: New barcode (optional)
            description: New description (optional)
            is_active: Active status (optional)
            
        Returns:
            Updated Product
            
        Raises:
            RecordNotFound: If product not found
        """
        try:
            product = self.repos.product.read_or_404(product_id)
            
            if name is not None:
                product.name = name
            if barcode is not None:
                product.barcode = barcode
            if description is not None:
                product.description = description
            if category_id is not None:
                if self.repos.category.read(category_id) is None:
                    raise ValidationError("Category not found")
                product.category_id = category_id
            if is_active is not None:
                product.is_active = is_active
            
            self.repos.commit()
            queue_model(self.session, "product", product)
            self.repos.commit()
            logger.info(f"Updated product: {product.sku}")
            return product
        except RecordNotFound:
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error updating product: {e}")
            raise

    def add_unit_to_product(
        self,
        product_id: UUID,
        unit_id: UUID,
        conversion_ratio: Decimal,
        is_enabled: bool = True,
        display_order: int = 0
    ) -> ProductUnit:
        """
        Add a unit to product.
        
        Args:
            product_id: Product ID
            unit_id: Unit ID
            conversion_ratio: Conversion ratio from base unit
            is_enabled: Whether unit is enabled
            display_order: Display order
            
        Returns:
            Created ProductUnit
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            # Validate product exists
            self.repos.product.read_or_404(product_id)
            
            # Validate unit exists
            unit = self.repos.unit.read(unit_id)
            if not unit:
                raise ValidationError(f"Unit not found: {unit_id}")
            
            product_unit = self.repos.product_unit.add_unit(
                product_id=product_id,
                unit_id=unit_id,
                conversion_ratio=Decimal(str(conversion_ratio)),
                is_enabled=is_enabled,
                display_order=display_order
            )
            self.repos.commit()
            queue_model(self.session, "product_unit", product_unit)
            self.repos.commit()
            logger.info(f"Added unit to product {product_id}")
            return product_unit
        except (ValidationError, RecordNotFound):
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error adding unit to product: {e}")
            raise

    def set_selling_price(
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
            selling_price: Selling price
            product_unit_id: Optional product unit ID
            minimum_price: Optional minimum price
            
        Returns:
            Created ProductPrice
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            # Validate product exists
            self.repos.product.read_or_404(product_id)
            
            # Convert to Decimal
            selling_price = Decimal(str(selling_price))
            if minimum_price:
                minimum_price = Decimal(str(minimum_price))
            
            price = self.repos.product_price.set_price(
                product_id=product_id,
                selling_price=selling_price,
                product_unit_id=product_unit_id,
                minimum_price=minimum_price
            )
            SyncService(self.session).enqueue(
                entity_type="product_price",
                entity_id=price.id,
                operation="upsert",
                operation_key=f"product_price:{price.id}:upsert",
                payload={
                    "product_id": str(product_id),
                    "product_unit_id": str(product_unit_id) if product_unit_id else None,
                    "selling_price": str(price.selling_price),
                    "minimum_price": str(price.minimum_price) if price.minimum_price is not None else None,
                    "effective_from": price.effective_from.isoformat() if price.effective_from else None,
                    "created_at": price.created_at.isoformat() if price.created_at else None,
                    "created_by": str(getattr(price, "created_by", None)) if getattr(price, "created_by", None) else None,
                    "is_active": price.is_active,
                },
            )
            self.repos.commit()
            logger.info(f"Set price for product {product_id}: {selling_price}")
            return price
        except RecordNotFound:
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error setting price: {e}")
            raise

    def record_opening_stock(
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
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            # Validate product exists
            self.repos.product.read_or_404(product_id)
            
            # Convert to Decimal
            quantity_base_unit = Decimal(str(quantity_base_unit))
            cost_per_base_unit = Decimal(str(cost_per_base_unit))
            
            opening_stock = self.repos.opening_stock.record(
                product_id=product_id,
                quantity_base_unit=quantity_base_unit,
                cost_per_base_unit=cost_per_base_unit,
                notes=notes
            )
            self.repos.commit()
            queue_model(self.session, "opening_stock", opening_stock)
            self.repos.commit()
            logger.info(f"Recorded opening stock for product {product_id}")
            return opening_stock
        except RecordNotFound:
            self.repos.rollback()
            raise
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error recording opening stock: {e}")
            raise

    def search_products(
        self,
        query: Optional[str] = None,
        category_id: Optional[UUID] = None,
        is_active: Optional[bool] = True
    ) -> List[Product]:
        """
        Search products.
        
        Args:
            query: Search query (name, SKU, barcode)
            category_id: Filter by category
            is_active: Filter by active status
            
        Returns:
            List of matching products
        """
        return self.repos.product.search(
            query=query,
            category_id=category_id,
            is_active=is_active
        )

    def get_product(self, product_id: UUID) -> Product:
        """
        Get product by ID.
        
        Args:
            product_id: Product ID
            
        Returns:
            Product
            
        Raises:
            RecordNotFound: If not found
        """
        return self.repos.product.read_or_404(product_id)

    def get_product_by_sku(self, sku: str) -> Optional[Product]:
        """Get product by SKU."""
        return self.repos.product.get_by_sku(sku)

    def get_product_by_barcode(self, barcode: str) -> Optional[Product]:
        """Get product by barcode."""
        return self.repos.product.get_by_barcode(barcode)

    def get_all_active_products(self) -> List[Product]:
        """Get all active products."""
        return self.repos.product.get_all_active()

    def get_product_units(
        self,
        product_id: UUID,
        enabled_only: bool = False
    ) -> List[ProductUnit]:
        """Get all units for a product."""
        return self.repos.product_unit.get_product_units(
            product_id=product_id,
            enabled_only=enabled_only
        )

    def get_active_price(
        self,
        product_id: UUID,
        product_unit_id: Optional[UUID] = None
    ) -> Optional[ProductPrice]:
        """Get current active price for product."""
        return self.repos.product_price.get_active_price(
            product_id=product_id,
            product_unit_id=product_unit_id
        )

    def get_price_history(self, product_id: UUID) -> List[ProductPrice]:
        """Get price history for product."""
        return self.repos.product_price.get_price_history(product_id)

    def get_opening_stock(self, product_id: UUID) -> Optional[OpeningStock]:
        """Get opening stock for product."""
        return self.repos.opening_stock.get_product_opening_stock(product_id)

    # Category operations

    def create_category(
        self,
        name: str,
        description: Optional[str] = None
    ) -> Category:
        """Create a new category."""
        try:
            category = self.repos.category.create(name, description)
            self.repos.commit()
            queue_model(self.session, "category", category)
            self.repos.commit()
            logger.info(f"Created category: {name}")
            return category
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error creating category: {e}")
            raise

    def get_categories(self) -> List[Category]:
        """Get all active categories."""
        return self.repos.category.get_active()

    def get_category(self, category_id: UUID) -> Category:
        """Get category by ID."""
        return self.repos.category.read_or_404(category_id)

    # Unit operations

    def create_unit(
        self,
        name: str,
        code: str,
        unit_type: str,
        description: Optional[str] = None
    ) -> Unit:
        """Create a new unit."""
        try:
            unit = self.repos.unit.create(name, code, unit_type, description)
            self.repos.commit()
            queue_model(self.session, "unit", unit)
            self.repos.commit()
            logger.info(f"Created unit: {code}")
            return unit
        except Exception as e:
            self.repos.rollback()
            logger.error(f"Error creating unit: {e}")
            raise

    def get_units(self) -> List[Unit]:
        """Get all active units."""
        return self.repos.unit.get_active()

    def get_unit(self, unit_id: UUID) -> Optional[Unit]:
        """Get unit by ID."""
        return self.repos.unit.read(unit_id)

    def get_unit_by_code(self, code: str) -> Optional[Unit]:
        """Get unit by code."""
        return self.repos.unit.get_by_code(code)

    # Reporting

    def get_total_opening_value(self) -> Decimal:
        """Get total value of all opening stock."""
        return self.repos.opening_stock.get_total_opening_value()

    def get_product_summary(self, product_id: UUID) -> Dict[str, Any]:
        """
        Get complete product summary.
        
        Returns all information about a product including units, prices, and stock.
        """
        product = self.repos.product.read_or_404(product_id)
        units = self.repos.product_unit.get_product_units(product_id)
        active_price = self.repos.product_price.get_active_price(product_id)
        opening_stock = self.repos.opening_stock.get_product_opening_stock(product_id)
        
        return {
            "product": product,
            "units": units,
            "active_price": active_price,
            "opening_stock": opening_stock,
        }
