"""
Inventory and stock management repositories.

Repositories for suppliers, stock movements, adjustments, purchase orders, and stock take.
"""

from decimal import Decimal
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func

from app.core.logger import get_logger
from app.core.exceptions import ValidationError, RecordNotFound, DatabaseError
from app.database.models.inventory import (
    Supplier, StockMovement, StockAdjustment, 
    PurchaseOrder, PurchaseOrderItem, StockTake, StockTakeItem,
    StockMovementType, AdjustmentType, PurchaseOrderStatus, StockTakeStatus
)
from app.database.models.product import Product, Unit

logger = get_logger(__name__)


# ============================================================
# SUPPLIER REPOSITORY
# ============================================================

class SupplierRepository:
    """Repository for Supplier operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def create(
        self,
        name: str,
        contact_person: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        address: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        country: Optional[str] = None,
        postal_code: Optional[str] = None,
        payment_terms: Optional[str] = None,
        tax_id: Optional[str] = None,
        website: Optional[str] = None,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> Supplier:
        """
        Create new supplier.
        
        Args:
            name: Supplier name (required)
            contact_person: Contact person name
            email: Email address
            phone: Phone number
            address: Street address
            city: City
            state: State/province
            country: Country
            postal_code: Postal code
            payment_terms: Payment terms
            tax_id: Tax ID
            website: Website URL
            notes: Additional notes
            created_by: User ID who created this
            
        Returns:
            Created Supplier instance
            
        Raises:
            ValidationError: If validation fails
        """
        if not name or not name.strip():
            raise ValidationError("Supplier name is required")
        
        supplier = Supplier(
            name=name.strip(),
            contact_person=contact_person,
            email=email,
            phone=phone,
            address=address,
            city=city,
            state=state,
            country=country,
            postal_code=postal_code,
            payment_terms=payment_terms,
            tax_id=tax_id,
            website=website,
            notes=notes,
            created_by=created_by
        )
        self.session.add(supplier)
        self.session.flush()
        logger.info(f"Created supplier: {name}")
        return supplier

    def read(self, supplier_id: UUID) -> Optional[Supplier]:
        """Get supplier by ID."""
        return self.session.query(Supplier).filter(Supplier.id == supplier_id).first()

    def read_or_404(self, supplier_id: UUID) -> Supplier:
        """Get supplier or raise 404."""
        supplier = self.read(supplier_id)
        if not supplier:
            raise RecordNotFound(f"Supplier not found: {supplier_id}")
        return supplier

    def update(self, supplier_id: UUID, **kwargs) -> Supplier:
        """Update supplier."""
        supplier = self.read_or_404(supplier_id)
        
        # Validate name if updating
        if 'name' in kwargs and not kwargs['name'].strip():
            raise ValidationError("Supplier name cannot be empty")
        
        for key, value in kwargs.items():
            if hasattr(supplier, key):
                setattr(supplier, key, value)
        
        supplier.updated_at = datetime.utcnow()
        self.session.flush()
        logger.info(f"Updated supplier: {supplier_id}")
        return supplier

    def search(
        self,
        query: Optional[str] = None,
        is_active: bool = True
    ) -> List[Supplier]:
        """
        Search suppliers by name, email, or city.
        
        Args:
            query: Search query
            is_active: Filter by active status
            
        Returns:
            List of matching suppliers
        """
        q = self.session.query(Supplier)
        
        if is_active is not None:
            q = q.filter(Supplier.is_active == is_active)
        
        if query:
            search_term = f"%{query}%"
            q = q.filter(
                or_(
                    Supplier.name.ilike(search_term),
                    Supplier.email.ilike(search_term),
                    Supplier.city.ilike(search_term),
                    Supplier.contact_person.ilike(search_term)
                )
            )
        
        return q.order_by(Supplier.name).all()

    def get_all_active(self) -> List[Supplier]:
        """Get all active suppliers."""
        return self.session.query(Supplier)\
            .filter(Supplier.is_active == True)\
            .order_by(Supplier.name)\
            .all()


# ============================================================
# STOCK MOVEMENT REPOSITORY
# ============================================================

class StockMovementRepository:
    """Repository for StockMovement operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def create(
        self,
        product_id: UUID,
        movement_type: StockMovementType,
        quantity_base_unit: Decimal,
        unit_id: UUID,
        quantity_in_unit: Decimal,
        reference_type: Optional[str] = None,
        reference_id: Optional[UUID] = None,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockMovement:
        """
        Record a stock movement.
        
        Args:
            product_id: Product ID
            movement_type: Type of movement
            quantity_base_unit: Quantity in base unit
            unit_id: Unit ID for this movement
            quantity_in_unit: Quantity in that unit
            reference_type: Reference to source (e.g., 'purchase_order')
            reference_id: Reference ID
            notes: Optional notes
            created_by: User ID who recorded this
            
        Returns:
            Created StockMovement instance
        """
        if quantity_base_unit == 0:
            raise ValidationError("Movement quantity cannot be zero")
        
        # Validate product exists
        product = self.session.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValidationError(f"Product not found: {product_id}")
        
        # Validate unit exists
        unit = self.session.query(Unit).filter(Unit.id == unit_id).first()
        if not unit:
            raise ValidationError(f"Unit not found: {unit_id}")
        
        movement = StockMovement(
            product_id=product_id,
            movement_type=movement_type,
            quantity_base_unit=quantity_base_unit,
            unit_id=unit_id,
            quantity_in_unit=quantity_in_unit,
            reference_type=reference_type,
            reference_id=reference_id,
            notes=notes,
            created_by=created_by
        )
        self.session.add(movement)
        self.session.flush()
        logger.info(f"Recorded movement: {movement_type} - {quantity_base_unit}")
        return movement

    def get_product_stock_level(self, product_id: UUID) -> Decimal:
        """
        Get current stock level for product (sum of all movements).
        
        Args:
            product_id: Product ID
            
        Returns:
            Current stock quantity in base unit
        """
        result = self.session.query(
            func.sum(StockMovement.quantity_base_unit)
        ).filter(StockMovement.product_id == product_id).scalar()
        
        return Decimal(result or 0)

    def get_movements(
        self,
        product_id: Optional[UUID] = None,
        movement_type: Optional[StockMovementType] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[StockMovement]:
        """
        Get stock movements with optional filtering.
        
        Args:
            product_id: Filter by product
            movement_type: Filter by movement type
            start_date: Filter by start date
            end_date: Filter by end date
            limit: Maximum records to return
            
        Returns:
            List of stock movements
        """
        q = self.session.query(StockMovement)
        
        if product_id:
            q = q.filter(StockMovement.product_id == product_id)
        
        if movement_type:
            q = q.filter(StockMovement.movement_type == movement_type)
        
        if start_date:
            q = q.filter(StockMovement.created_at >= start_date)
        
        if end_date:
            q = q.filter(StockMovement.created_at <= end_date)
        
        return q.order_by(StockMovement.created_at.desc()).limit(limit).all()

    def get_movement_history(self, product_id: UUID) -> List[StockMovement]:
        """Get complete movement history for a product."""
        return self.session.query(StockMovement)\
            .filter(StockMovement.product_id == product_id)\
            .order_by(StockMovement.created_at.desc())\
            .all()


# ============================================================
# STOCK ADJUSTMENT REPOSITORY
# ============================================================

class StockAdjustmentRepository:
    """Repository for StockAdjustment operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def create(
        self,
        product_id: UUID,
        adjustment_type: AdjustmentType,
        quantity_before: Decimal,
        quantity_adjusted: Decimal,
        quantity_after: Decimal,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockAdjustment:
        """
        Create a stock adjustment record.
        
        Args:
            product_id: Product ID
            adjustment_type: Type of adjustment
            quantity_before: Stock before adjustment
            quantity_adjusted: Amount adjusted
            quantity_after: Stock after adjustment
            reason: Reason for adjustment
            notes: Optional notes
            created_by: User ID who created this
            
        Returns:
            Created StockAdjustment instance
        """
        # Validate product exists
        product = self.session.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValidationError(f"Product not found: {product_id}")
        
        # Validate math: quantity_after = quantity_before + quantity_adjusted
        if quantity_after != quantity_before + quantity_adjusted:
            raise ValidationError("Invalid adjustment: after != before + adjusted")
        
        # Validate no negative stock after adjustment
        if quantity_after < 0:
            raise ValidationError("Adjustment would result in negative stock")
        
        adjustment = StockAdjustment(
            product_id=product_id,
            adjustment_type=adjustment_type,
            quantity_before=quantity_before,
            quantity_adjusted=quantity_adjusted,
            quantity_after=quantity_after,
            reason=reason,
            notes=notes,
            created_by=created_by
        )
        self.session.add(adjustment)
        self.session.flush()
        logger.info(f"Created adjustment: {adjustment_type} - {quantity_adjusted}")
        return adjustment

    def approve(
        self,
        adjustment_id: UUID,
        approved_by: UUID
    ) -> StockAdjustment:
        """
        Approve a stock adjustment.
        
        Args:
            adjustment_id: Adjustment ID
            approved_by: User ID who approved this
            
        Returns:
            Updated StockAdjustment
        """
        adjustment = self.session.query(StockAdjustment)\
            .filter(StockAdjustment.id == adjustment_id).first()
        
        if not adjustment:
            raise RecordNotFound(f"Adjustment not found: {adjustment_id}")
        
        if adjustment.approved_at:
            raise ValidationError("Adjustment already approved")
        
        adjustment.approved_at = datetime.utcnow()
        adjustment.approved_by = approved_by
        self.session.flush()
        logger.info(f"Approved adjustment: {adjustment_id}")
        return adjustment

    def get_pending(self) -> List[StockAdjustment]:
        """Get unapproved adjustments."""
        return self.session.query(StockAdjustment)\
            .filter(StockAdjustment.approved_at.is_(None))\
            .order_by(StockAdjustment.created_at.asc())\
            .all()

    def get_product_adjustments(self, product_id: UUID) -> List[StockAdjustment]:
        """Get all adjustments for a product."""
        return self.session.query(StockAdjustment)\
            .filter(StockAdjustment.product_id == product_id)\
            .order_by(StockAdjustment.created_at.desc())\
            .all()


# ============================================================
# PURCHASE ORDER REPOSITORY
# ============================================================

class PurchaseOrderRepository:
    """Repository for PurchaseOrder operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def create(
        self,
        po_number: str,
        supplier_id: UUID,
        created_by: UUID,
        order_date: Optional[datetime] = None,
        expected_delivery_date: Optional[datetime] = None,
        notes: Optional[str] = None
    ) -> PurchaseOrder:
        """
        Create a purchase order.
        
        Args:
            po_number: Purchase order number (must be unique)
            supplier_id: Supplier ID
            created_by: User ID who created this
            order_date: Order date
            expected_delivery_date: Expected delivery date
            notes: Optional notes
            
        Returns:
            Created PurchaseOrder instance
        """
        if not po_number or not po_number.strip():
            raise ValidationError("PO number is required")
        
        # Check PO number uniqueness
        existing = self.session.query(PurchaseOrder)\
            .filter(PurchaseOrder.po_number == po_number.strip()).first()
        if existing:
            raise ValidationError(f"PO number '{po_number}' already exists")
        
        # Validate supplier exists
        supplier = self.session.query(Supplier)\
            .filter(Supplier.id == supplier_id).first()
        if not supplier:
            raise ValidationError(f"Supplier not found: {supplier_id}")
        
        po = PurchaseOrder(
            po_number=po_number.strip(),
            supplier_id=supplier_id,
            order_date=order_date or datetime.utcnow(),
            expected_delivery_date=expected_delivery_date,
            created_by=created_by,
            notes=notes
        )
        self.session.add(po)
        self.session.flush()
        logger.info(f"Created purchase order: {po_number}")
        return po

    def read(self, po_id: UUID) -> Optional[PurchaseOrder]:
        """Get PO by ID."""
        return self.session.query(PurchaseOrder)\
            .filter(PurchaseOrder.id == po_id).first()

    def read_or_404(self, po_id: UUID) -> PurchaseOrder:
        """Get PO or raise 404."""
        po = self.read(po_id)
        if not po:
            raise RecordNotFound(f"Purchase order not found: {po_id}")
        return po

    def get_by_po_number(self, po_number: str) -> Optional[PurchaseOrder]:
        """Get PO by PO number."""
        return self.session.query(PurchaseOrder)\
            .filter(PurchaseOrder.po_number == po_number).first()

    def update_status(
        self,
        po_id: UUID,
        status: PurchaseOrderStatus,
        updated_by: UUID
    ) -> PurchaseOrder:
        """Update PO status."""
        po = self.read_or_404(po_id)
        po.status = status
        po.updated_by = updated_by
        self.session.flush()
        logger.info(f"Updated PO status: {po_id} -> {status}")
        return po

    def get_by_supplier(
        self,
        supplier_id: UUID,
        status: Optional[PurchaseOrderStatus] = None
    ) -> List[PurchaseOrder]:
        """Get POs for a supplier."""
        q = self.session.query(PurchaseOrder)\
            .filter(PurchaseOrder.supplier_id == supplier_id)
        
        if status:
            q = q.filter(PurchaseOrder.status == status)
        
        return q.order_by(PurchaseOrder.order_date.desc()).all()

    def get_pending(self) -> List[PurchaseOrder]:
        """Get pending POs (not fully received)."""
        return self.session.query(PurchaseOrder)\
            .filter(
                PurchaseOrder.status.in_([
                    PurchaseOrderStatus.SUBMITTED,
                    PurchaseOrderStatus.CONFIRMED,
                    PurchaseOrderStatus.PARTIALLY_RECEIVED
                ])
            ).order_by(PurchaseOrder.order_date.asc()).all()


# ============================================================
# PURCHASE ORDER ITEM REPOSITORY
# ============================================================

class PurchaseOrderItemRepository:
    """Repository for PurchaseOrderItem operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def add_item(
        self,
        purchase_order_id: UUID,
        product_id: UUID,
        unit_id: UUID,
        quantity_ordered: Decimal,
        unit_price: Decimal,
        notes: Optional[str] = None
    ) -> PurchaseOrderItem:
        """
        Add item to purchase order.
        
        Args:
            purchase_order_id: PO ID
            product_id: Product ID
            unit_id: Unit ID
            quantity_ordered: Ordered quantity
            unit_price: Price per unit
            notes: Optional notes
            
        Returns:
            Created PurchaseOrderItem
        """
        if quantity_ordered <= 0:
            raise ValidationError("Quantity must be positive")
        
        if unit_price <= 0:
            raise ValidationError("Unit price must be positive")
        
        # Validate PO exists
        po = self.session.query(PurchaseOrder)\
            .filter(PurchaseOrder.id == purchase_order_id).first()
        if not po:
            raise ValidationError(f"Purchase order not found: {purchase_order_id}")
        
        # Validate product exists
        product = self.session.query(Product)\
            .filter(Product.id == product_id).first()
        if not product:
            raise ValidationError(f"Product not found: {product_id}")
        
        # Validate unit exists
        unit = self.session.query(Unit)\
            .filter(Unit.id == unit_id).first()
        if not unit:
            raise ValidationError(f"Unit not found: {unit_id}")
        
        # Calculate total price
        total_price = quantity_ordered * unit_price
        
        item = PurchaseOrderItem(
            purchase_order_id=purchase_order_id,
            product_id=product_id,
            unit_id=unit_id,
            quantity_ordered=quantity_ordered,
            unit_price=unit_price,
            total_price=total_price,
            notes=notes
        )
        self.session.add(item)
        self.session.flush()
        logger.info(f"Added item to PO: {product_id}")
        return item

    def get_po_items(self, purchase_order_id: UUID) -> List[PurchaseOrderItem]:
        """Get all items in a PO."""
        return self.session.query(PurchaseOrderItem)\
            .filter(PurchaseOrderItem.purchase_order_id == purchase_order_id)\
            .all()

    def record_receipt(
        self,
        item_id: UUID,
        quantity_received: Decimal
    ) -> PurchaseOrderItem:
        """
        Record receipt of PO item.
        
        Args:
            item_id: PO Item ID
            quantity_received: Quantity received
            
        Returns:
            Updated PurchaseOrderItem
        """
        item = self.session.query(PurchaseOrderItem)\
            .filter(PurchaseOrderItem.id == item_id).first()
        
        if not item:
            raise RecordNotFound(f"PO item not found: {item_id}")
        
        if quantity_received < 0:
            raise ValidationError("Received quantity cannot be negative")
        
        if quantity_received > item.quantity_ordered:
            raise ValidationError("Received quantity exceeds ordered")
        
        item.quantity_received = quantity_received
        self.session.flush()
        logger.info(f"Recorded receipt: {item_id} - {quantity_received}")
        return item


# ============================================================
# STOCK TAKE REPOSITORY
# ============================================================

class StockTakeRepository:
    """Repository for StockTake operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def create(
        self,
        stock_take_number: str,
        created_by: UUID,
        start_date: Optional[datetime] = None,
        notes: Optional[str] = None
    ) -> StockTake:
        """
        Create a stock take session.
        
        Args:
            stock_take_number: Unique stock take number
            created_by: User ID who created this
            start_date: Start date/time
            notes: Optional notes
            
        Returns:
            Created StockTake instance
        """
        if not stock_take_number or not stock_take_number.strip():
            raise ValidationError("Stock take number is required")
        
        # Check uniqueness
        existing = self.session.query(StockTake)\
            .filter(StockTake.stock_take_number == stock_take_number.strip()).first()
        if existing:
            raise ValidationError(f"Stock take number already exists: {stock_take_number}")
        
        st = StockTake(
            stock_take_number=stock_take_number.strip(),
            start_date=start_date or datetime.utcnow(),
            created_by=created_by,
            notes=notes
        )
        self.session.add(st)
        self.session.flush()
        logger.info(f"Created stock take: {stock_take_number}")
        return st

    def read(self, stock_take_id: UUID) -> Optional[StockTake]:
        """Get stock take by ID."""
        return self.session.query(StockTake)\
            .filter(StockTake.id == stock_take_id).first()

    def read_or_404(self, stock_take_id: UUID) -> StockTake:
        """Get stock take or raise 404."""
        st = self.read(stock_take_id)
        if not st:
            raise RecordNotFound(f"Stock take not found: {stock_take_id}")
        return st

    def close(
        self,
        stock_take_id: UUID,
        completed_by: UUID
    ) -> StockTake:
        """
        Close a stock take session.
        
        Args:
            stock_take_id: Stock take ID
            completed_by: User ID who completed this
            
        Returns:
            Updated StockTake
        """
        st = self.read_or_404(stock_take_id)
        
        if st.status == StockTakeStatus.CLOSED:
            raise ValidationError("Stock take already closed")
        
        st.status = StockTakeStatus.CLOSED
        st.completed_at = datetime.utcnow()
        st.completed_by = completed_by
        self.session.flush()
        logger.info(f"Closed stock take: {stock_take_id}")
        return st

    def get_active(self) -> List[StockTake]:
        """Get active stock take sessions."""
        return self.session.query(StockTake)\
            .filter(StockTake.status == StockTakeStatus.IN_PROGRESS)\
            .order_by(StockTake.start_date.asc())\
            .all()


# ============================================================
# STOCK TAKE ITEM REPOSITORY
# ============================================================

class StockTakeItemRepository:
    """Repository for StockTakeItem operations."""

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def record_count(
        self,
        stock_take_id: UUID,
        product_id: UUID,
        unit_id: UUID,
        physical_quantity: Decimal,
        system_quantity: Optional[Decimal] = None,
        notes: Optional[str] = None,
        created_by: Optional[UUID] = None
    ) -> StockTakeItem:
        """
        Record physical count for a product.
        
        Args:
            stock_take_id: Stock take ID
            product_id: Product ID
            unit_id: Unit ID
            physical_quantity: Physically counted quantity
            system_quantity: System quantity (optional, for variance)
            notes: Optional notes
            created_by: User ID who recorded this
            
        Returns:
            Created StockTakeItem
        """
        if physical_quantity < 0:
            raise ValidationError("Physical quantity cannot be negative")
        
        # Check if already recorded
        existing = self.session.query(StockTakeItem)\
            .filter(
                and_(
                    StockTakeItem.stock_take_id == stock_take_id,
                    StockTakeItem.product_id == product_id
                )
            ).first()
        
        if existing:
            raise ValidationError(f"Product already recorded in this stock take")
        
        # Calculate variance
        variance = None
        if system_quantity is not None:
            variance = physical_quantity - system_quantity
        
        item = StockTakeItem(
            stock_take_id=stock_take_id,
            product_id=product_id,
            unit_id=unit_id,
            physical_quantity=physical_quantity,
            system_quantity=system_quantity,
            variance=variance,
            notes=notes,
            created_by=created_by
        )
        self.session.add(item)
        self.session.flush()
        logger.info(f"Recorded count: {product_id} - {physical_quantity}")
        return item

    def get_stock_take_items(self, stock_take_id: UUID) -> List[StockTakeItem]:
        """Get all items in a stock take."""
        return self.session.query(StockTakeItem)\
            .filter(StockTakeItem.stock_take_id == stock_take_id)\
            .all()

    def get_variances(
        self,
        stock_take_id: UUID,
        variance_only: bool = True
    ) -> List[StockTakeItem]:
        """
        Get items with variances.
        
        Args:
            stock_take_id: Stock take ID
            variance_only: Only items with non-zero variance
            
        Returns:
            List of StockTakeItems
        """
        q = self.session.query(StockTakeItem)\
            .filter(StockTakeItem.stock_take_id == stock_take_id)
        
        if variance_only:
            q = q.filter(StockTakeItem.variance != 0)
        
        return q.all()
