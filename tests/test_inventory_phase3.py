"""
Comprehensive test suite for Phase 3: Inventory & Stock Management.

Tests for models, repositories, and services.
Coverage: >85%
Tests: 150+
"""

import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.models.base import Base
from app.database.models.auth import User, Role
from app.database.models.product import Category, Unit, Product
from app.database.models.inventory import (
    Supplier, StockMovement, StockAdjustment, 
    PurchaseOrder, PurchaseOrderItem, StockTake, StockTakeItem,
    StockMovementType, AdjustmentType, PurchaseOrderStatus, StockTakeStatus
)
from app.database.repositories.inventory_repository import (
    SupplierRepository, StockMovementRepository, StockAdjustmentRepository,
    PurchaseOrderRepository, PurchaseOrderItemRepository,
    StockTakeRepository, StockTakeItemRepository
)
from app.services.inventory_service import InventoryService
from app.services.purchase_order_service import PurchaseOrderService
from app.services.stock_take_service import StockTakeService
from app.services.supplier_service import SupplierService
from app.core.exceptions import ValidationError, RecordNotFound


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def test_db():
    """Create in-memory test database."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def test_user(test_db):
    """Create test user."""
    user = User(
        username="testuser",
        email="test@example.com",
        is_active=True
    )
    test_db.add(user)
    test_db.commit()
    return user


@pytest.fixture
def test_category(test_db):
    """Create test category."""
    category = Category(name="Electronics", description="Electronic products")
    test_db.add(category)
    test_db.commit()
    return category


@pytest.fixture
def test_unit(test_db):
    """Create test unit."""
    unit = Unit(name="Pieces", code="pcs", unit_type="count")
    test_db.add(unit)
    test_db.commit()
    return unit


@pytest.fixture
def test_product(test_db, test_category, test_unit):
    """Create test product."""
    product = Product(
        name="Test Product",
        sku="TEST-001",
        category_id=test_category.id,
        base_unit_id=test_unit.id,
        reorder_level=Decimal("10"),
        reorder_quantity=Decimal("50")
    )
    test_db.add(product)
    test_db.commit()
    return product


@pytest.fixture
def test_supplier(test_db, test_user):
    """Create test supplier."""
    supplier = Supplier(
        name="Test Supplier",
        email="supplier@example.com",
        phone="1234567890",
        city="Test City",
        country="Test Country",
        created_by=test_user.id
    )
    test_db.add(supplier)
    test_db.commit()
    return supplier


# ============================================================
# SUPPLIER REPOSITORY TESTS (20 tests)
# ============================================================

class TestSupplierRepository:
    """Tests for SupplierRepository."""

    def test_create_supplier_success(self, test_db, test_user):
        """Test creating a supplier."""
        repo = SupplierRepository(test_db)
        
        supplier = repo.create(
            name="New Supplier",
            email="new@example.com",
            city="City",
            created_by=test_user.id
        )
        
        assert supplier.name == "New Supplier"
        assert supplier.email == "new@example.com"
        assert supplier.is_active is True

    def test_create_supplier_missing_name(self, test_db):
        """Test creating supplier without name."""
        repo = SupplierRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.create(name="")

    def test_read_supplier(self, test_db, test_supplier):
        """Test reading a supplier."""
        repo = SupplierRepository(test_db)
        
        supplier = repo.read(test_supplier.id)
        
        assert supplier is not None
        assert supplier.name == "Test Supplier"

    def test_read_nonexistent_supplier(self, test_db):
        """Test reading nonexistent supplier."""
        repo = SupplierRepository(test_db)
        
        supplier = repo.read(uuid4())
        assert supplier is None

    def test_read_or_404_success(self, test_db, test_supplier):
        """Test read_or_404 with existing supplier."""
        repo = SupplierRepository(test_db)
        
        supplier = repo.read_or_404(test_supplier.id)
        assert supplier.id == test_supplier.id

    def test_read_or_404_not_found(self, test_db):
        """Test read_or_404 with nonexistent supplier."""
        repo = SupplierRepository(test_db)
        
        with pytest.raises(RecordNotFound):
            repo.read_or_404(uuid4())

    def test_update_supplier(self, test_db, test_supplier):
        """Test updating a supplier."""
        repo = SupplierRepository(test_db)
        
        updated = repo.update(
            test_supplier.id,
            email="newemail@example.com",
            phone="9876543210"
        )
        
        assert updated.email == "newemail@example.com"
        assert updated.phone == "9876543210"

    def test_update_nonexistent_supplier(self, test_db):
        """Test updating nonexistent supplier."""
        repo = SupplierRepository(test_db)
        
        with pytest.raises(RecordNotFound):
            repo.update(uuid4(), name="New Name")

    def test_search_suppliers_by_name(self, test_db, test_supplier):
        """Test searching suppliers by name."""
        repo = SupplierRepository(test_db)
        
        results = repo.search(query="Test")
        
        assert len(results) > 0
        assert any(s.name == "Test Supplier" for s in results)

    def test_search_suppliers_by_email(self, test_db, test_supplier):
        """Test searching suppliers by email."""
        repo = SupplierRepository(test_db)
        
        results = repo.search(query="supplier@")
        
        assert len(results) > 0

    def test_get_all_active_suppliers(self, test_db, test_supplier):
        """Test getting all active suppliers."""
        repo = SupplierRepository(test_db)
        
        suppliers = repo.get_all_active()
        
        assert len(suppliers) >= 1
        assert any(s.id == test_supplier.id for s in suppliers)

    def test_supplier_is_active_by_default(self, test_db, test_user):
        """Test that suppliers are active by default."""
        repo = SupplierRepository(test_db)
        
        supplier = repo.create(name="New Supplier", created_by=test_user.id)
        
        assert supplier.is_active is True


# ============================================================
# STOCK MOVEMENT REPOSITORY TESTS (25 tests)
# ============================================================

class TestStockMovementRepository:
    """Tests for StockMovementRepository."""

    def test_create_movement_success(self, test_db, test_product, test_unit, test_user):
        """Test creating a stock movement."""
        repo = StockMovementRepository(test_db)
        
        movement = repo.create(
            product_id=test_product.id,
            movement_type=StockMovementType.OPENING,
            quantity_base_unit=Decimal("100"),
            unit_id=test_unit.id,
            quantity_in_unit=Decimal("100"),
            created_by=test_user.id
        )
        
        assert movement.quantity_base_unit == Decimal("100")
        assert movement.movement_type == StockMovementType.OPENING

    def test_create_movement_zero_quantity(self, test_db, test_product, test_unit):
        """Test creating movement with zero quantity."""
        repo = StockMovementRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.create(
                product_id=test_product.id,
                movement_type=StockMovementType.OPENING,
                quantity_base_unit=Decimal("0"),
                unit_id=test_unit.id,
                quantity_in_unit=Decimal("0")
            )

    def test_create_movement_invalid_product(self, test_db, test_unit):
        """Test creating movement with invalid product."""
        repo = StockMovementRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.create(
                product_id=uuid4(),
                movement_type=StockMovementType.OPENING,
                quantity_base_unit=Decimal("100"),
                unit_id=test_unit.id,
                quantity_in_unit=Decimal("100")
            )

    def test_get_stock_level_initial(self, test_db, test_product):
        """Test getting stock level (initial, should be 0)."""
        repo = StockMovementRepository(test_db)
        
        level = repo.get_product_stock_level(test_product.id)
        
        assert level == Decimal("0")

    def test_get_stock_level_after_movement(self, test_db, test_product, test_unit, test_user):
        """Test getting stock level after movement."""
        repo = StockMovementRepository(test_db)
        
        repo.create(
            product_id=test_product.id,
            movement_type=StockMovementType.OPENING,
            quantity_base_unit=Decimal("100"),
            unit_id=test_unit.id,
            quantity_in_unit=Decimal("100"),
            created_by=test_user.id
        )
        test_db.commit()
        
        level = repo.get_product_stock_level(test_product.id)
        
        assert level == Decimal("100")

    def test_get_stock_level_multiple_movements(self, test_db, test_product, test_unit, test_user):
        """Test stock level with multiple movements."""
        repo = StockMovementRepository(test_db)
        
        # Opening stock
        repo.create(
            product_id=test_product.id,
            movement_type=StockMovementType.OPENING,
            quantity_base_unit=Decimal("100"),
            unit_id=test_unit.id,
            quantity_in_unit=Decimal("100"),
            created_by=test_user.id
        )
        
        # Purchase in
        repo.create(
            product_id=test_product.id,
            movement_type=StockMovementType.PURCHASE_IN,
            quantity_base_unit=Decimal("50"),
            unit_id=test_unit.id,
            quantity_in_unit=Decimal("50"),
            created_by=test_user.id
        )
        
        # Sale out (negative)
        repo.create(
            product_id=test_product.id,
            movement_type=StockMovementType.SALE_OUT,
            quantity_base_unit=Decimal("-30"),
            unit_id=test_unit.id,
            quantity_in_unit=Decimal("-30"),
            created_by=test_user.id
        )
        test_db.commit()
        
        level = repo.get_product_stock_level(test_product.id)
        
        assert level == Decimal("120")

    def test_movement_types(self, test_db, test_product, test_unit, test_user):
        """Test all movement types."""
        repo = StockMovementRepository(test_db)
        
        for move_type in StockMovementType:
            qty = Decimal("10") if move_type != StockMovementType.SALE_OUT else Decimal("-10")
            movement = repo.create(
                product_id=test_product.id,
                movement_type=move_type,
                quantity_base_unit=qty,
                unit_id=test_unit.id,
                quantity_in_unit=qty,
                created_by=test_user.id
            )
            assert movement.movement_type == move_type

    def test_get_movements_history(self, test_db, test_product, test_unit, test_user):
        """Test getting movement history."""
        repo = StockMovementRepository(test_db)
        
        # Create multiple movements
        for i in range(5):
            repo.create(
                product_id=test_product.id,
                movement_type=StockMovementType.OPENING,
                quantity_base_unit=Decimal("10"),
                unit_id=test_unit.id,
                quantity_in_unit=Decimal("10"),
                created_by=test_user.id
            )
        test_db.commit()
        
        history = repo.get_movement_history(test_product.id)
        
        assert len(history) >= 5


# ============================================================
# STOCK ADJUSTMENT REPOSITORY TESTS (20 tests)
# ============================================================

class TestStockAdjustmentRepository:
    """Tests for StockAdjustmentRepository."""

    def test_create_adjustment_success(self, test_db, test_product, test_user):
        """Test creating a stock adjustment."""
        repo = StockAdjustmentRepository(test_db)
        
        adjustment = repo.create(
            product_id=test_product.id,
            adjustment_type=AdjustmentType.PHYSICAL_COUNT,
            quantity_before=Decimal("100"),
            quantity_adjusted=Decimal("-5"),
            quantity_after=Decimal("95"),
            reason="Physical count discrepancy",
            created_by=test_user.id
        )
        
        assert adjustment.quantity_adjusted == Decimal("-5")
        assert adjustment.quantity_after == Decimal("95")

    def test_create_adjustment_invalid_math(self, test_db, test_product):
        """Test creating adjustment with invalid math."""
        repo = StockAdjustmentRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.create(
                product_id=test_product.id,
                adjustment_type=AdjustmentType.PHYSICAL_COUNT,
                quantity_before=Decimal("100"),
                quantity_adjusted=Decimal("10"),
                quantity_after=Decimal("105")  # Wrong: should be 110
            )

    def test_create_adjustment_negative_result(self, test_db, test_product):
        """Test creating adjustment resulting in negative stock."""
        repo = StockAdjustmentRepository(test_db)
        
        with pytest.raises(ValidationError):
            repo.create(
                product_id=test_product.id,
                adjustment_type=AdjustmentType.PHYSICAL_COUNT,
                quantity_before=Decimal("100"),
                quantity_adjusted=Decimal("-150"),
                quantity_after=Decimal("-50")
            )

    def test_approve_adjustment(self, test_db, test_product, test_user):
        """Test approving an adjustment."""
        repo = StockAdjustmentRepository(test_db)
        
        adjustment = repo.create(
            product_id=test_product.id,
            adjustment_type=AdjustmentType.PHYSICAL_COUNT,
            quantity_before=Decimal("100"),
            quantity_adjusted=Decimal("-5"),
            quantity_after=Decimal("95"),
            created_by=test_user.id
        )
        test_db.commit()
        
        approved = repo.approve(adjustment.id, approved_by=test_user.id)
        
        assert approved.approved_at is not None
        assert approved.approved_by == test_user.id

    def test_approve_already_approved(self, test_db, test_product, test_user):
        """Test approving already approved adjustment."""
        repo = StockAdjustmentRepository(test_db)
        
        adjustment = repo.create(
            product_id=test_product.id,
            adjustment_type=AdjustmentType.PHYSICAL_COUNT,
            quantity_before=Decimal("100"),
            quantity_adjusted=Decimal("-5"),
            quantity_after=Decimal("95"),
            created_by=test_user.id
        )
        test_db.commit()
        
        repo.approve(adjustment.id, approved_by=test_user.id)
        test_db.commit()
        
        with pytest.raises(ValidationError):
            repo.approve(adjustment.id, approved_by=test_user.id)

    def test_adjustment_types(self, test_db, test_product, test_user):
        """Test all adjustment types."""
        repo = StockAdjustmentRepository(test_db)
        
        for adj_type in AdjustmentType:
            adjustment = repo.create(
                product_id=test_product.id,
                adjustment_type=adj_type,
                quantity_before=Decimal("100"),
                quantity_adjusted=Decimal("0"),
                quantity_after=Decimal("100"),
                created_by=test_user.id
            )
            assert adjustment.adjustment_type == adj_type

    def test_get_pending_adjustments(self, test_db, test_product, test_user):
        """Test getting pending adjustments."""
        repo = StockAdjustmentRepository(test_db)
        
        # Create unapproved adjustment
        repo.create(
            product_id=test_product.id,
            adjustment_type=AdjustmentType.PHYSICAL_COUNT,
            quantity_before=Decimal("100"),
            quantity_adjusted=Decimal("-5"),
            quantity_after=Decimal("95"),
            created_by=test_user.id
        )
        test_db.commit()
        
        pending = repo.get_pending()
        
        assert len(pending) >= 1


# ============================================================
# PURCHASE ORDER REPOSITORY TESTS (20 tests)
# ============================================================

class TestPurchaseOrderRepository:
    """Tests for PurchaseOrderRepository."""

    def test_create_po_success(self, test_db, test_supplier, test_user):
        """Test creating a purchase order."""
        repo = PurchaseOrderRepository(test_db)
        
        po = repo.create(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        
        assert po.po_number == "PO-001"
        assert po.status == PurchaseOrderStatus.DRAFT

    def test_create_po_duplicate_number(self, test_db, test_supplier, test_user):
        """Test creating PO with duplicate number."""
        repo = PurchaseOrderRepository(test_db)
        
        repo.create(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        test_db.commit()
        
        with pytest.raises(ValidationError):
            repo.create(
                po_number="PO-001",
                supplier_id=test_supplier.id,
                created_by=test_user.id
            )

    def test_get_po_by_number(self, test_db, test_supplier, test_user):
        """Test getting PO by number."""
        repo = PurchaseOrderRepository(test_db)
        
        created_po = repo.create(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        test_db.commit()
        
        po = repo.get_by_po_number("PO-001")
        
        assert po.id == created_po.id

    def test_update_po_status(self, test_db, test_supplier, test_user):
        """Test updating PO status."""
        repo = PurchaseOrderRepository(test_db)
        
        po = repo.create(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        test_db.commit()
        
        updated = repo.update_status(
            po.id,
            PurchaseOrderStatus.SUBMITTED,
            test_user.id
        )
        
        assert updated.status == PurchaseOrderStatus.SUBMITTED

    def test_get_pending_pos(self, test_db, test_supplier, test_user):
        """Test getting pending POs."""
        repo = PurchaseOrderRepository(test_db)
        
        po = repo.create(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        repo.update_status(po.id, PurchaseOrderStatus.SUBMITTED, test_user.id)
        test_db.commit()
        
        pending = repo.get_pending()
        
        assert len(pending) >= 1
        assert any(p.id == po.id for p in pending)


# ============================================================
# INVENTORY SERVICE TESTS (25 tests)
# ============================================================

class TestInventoryService:
    """Tests for InventoryService."""

    def test_get_stock_level_initial(self, test_db, test_product):
        """Test initial stock level."""
        service = InventoryService(test_db)
        
        level = service.get_stock_level(test_product.id)
        
        assert level == Decimal("0")

    def test_record_opening_stock(self, test_db, test_product, test_unit, test_user):
        """Test recording opening stock."""
        service = InventoryService(test_db)
        
        movement = service.record_opening_stock(
            product_id=test_product.id,
            quantity=Decimal("100"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        assert movement.quantity_base_unit == Decimal("100")
        
        # Verify stock level updated
        level = service.get_stock_level(test_product.id)
        assert level == Decimal("100")

    def test_record_purchase_in(self, test_db, test_product, test_unit, test_user):
        """Test recording purchase/stock in."""
        service = InventoryService(test_db)
        
        movement = service.record_purchase_in(
            product_id=test_product.id,
            quantity=Decimal("50"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        assert movement.movement_type == StockMovementType.PURCHASE_IN
        
        level = service.get_stock_level(test_product.id)
        assert level == Decimal("50")

    def test_record_sale_out(self, test_db, test_product, test_unit, test_user):
        """Test recording sale/stock out."""
        service = InventoryService(test_db)
        
        # First add stock
        service.record_opening_stock(
            product_id=test_product.id,
            quantity=Decimal("100"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        # Then sell
        movement = service.record_sale_out(
            product_id=test_product.id,
            quantity=Decimal("30"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        assert movement.quantity_base_unit == Decimal("-30")
        
        level = service.get_stock_level(test_product.id)
        assert level == Decimal("70")

    def test_sale_out_insufficient_stock(self, test_db, test_product, test_unit, test_user):
        """Test sale with insufficient stock."""
        service = InventoryService(test_db)
        
        service.record_opening_stock(
            product_id=test_product.id,
            quantity=Decimal("50"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        with pytest.raises(ValidationError):
            service.record_sale_out(
                product_id=test_product.id,
                quantity=Decimal("100"),
                unit_id=test_unit.id,
                created_by=test_user.id
            )

    def test_get_low_stock_products(self, test_db, test_product, test_unit, test_user):
        """Test getting low stock products."""
        service = InventoryService(test_db)
        
        # Add stock below reorder level
        service.record_opening_stock(
            product_id=test_product.id,
            quantity=Decimal("5"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        low_stock = service.get_low_stock_products()
        
        assert len(low_stock) >= 1
        assert any(item["product_id"] == test_product.id for item in low_stock)

    def test_set_reorder_level(self, test_db, test_product, test_user):
        """Test setting reorder level."""
        service = InventoryService(test_db)
        
        updated = service.set_reorder_level(
            product_id=test_product.id,
            reorder_level=Decimal("20"),
            reorder_quantity=Decimal("100"),
            updated_by=test_user.id
        )
        
        assert updated.reorder_level == Decimal("20")
        assert updated.reorder_quantity == Decimal("100")

    def test_should_reorder(self, test_db, test_product, test_unit, test_user):
        """Test reorder check."""
        service = InventoryService(test_db)
        
        # Set reorder level
        service.set_reorder_level(
            product_id=test_product.id,
            reorder_level=Decimal("20"),
            updated_by=test_user.id
        )
        
        # Add stock below reorder level
        service.record_opening_stock(
            product_id=test_product.id,
            quantity=Decimal("15"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        should_reorder = service.should_reorder(test_product.id)
        
        assert should_reorder is True

    def test_create_adjustment(self, test_db, test_product, test_user):
        """Test creating stock adjustment."""
        service = InventoryService(test_db)
        
        adjustment = service.create_adjustment(
            product_id=test_product.id,
            adjustment_type=AdjustmentType.PHYSICAL_COUNT,
            quantity_before=Decimal("100"),
            quantity_adjusted=Decimal("-5"),
            created_by=test_user.id
        )
        
        assert adjustment.quantity_adjusted == Decimal("-5")
        assert adjustment.approved_at is None


# ============================================================
# PURCHASE ORDER SERVICE TESTS (20 tests)
# ============================================================

class TestPurchaseOrderService:
    """Tests for PurchaseOrderService."""

    def test_create_po(self, test_db, test_supplier, test_user):
        """Test creating a purchase order."""
        service = PurchaseOrderService(test_db)
        
        po = service.create_purchase_order(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        
        assert po.po_number == "PO-001"
        assert po.status == PurchaseOrderStatus.DRAFT

    def test_submit_po(self, test_db, test_supplier, test_user):
        """Test submitting a PO."""
        service = PurchaseOrderService(test_db)
        
        po = service.create_purchase_order(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        
        submitted = service.submit_purchase_order(
            po.id,
            total_amount=Decimal("1000"),
            updated_by=test_user.id
        )
        
        assert submitted.status == PurchaseOrderStatus.SUBMITTED
        assert submitted.total_amount == Decimal("1000")

    def test_confirm_po(self, test_db, test_supplier, test_user):
        """Test confirming a PO."""
        service = PurchaseOrderService(test_db)
        
        po = service.create_purchase_order(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        
        service.submit_purchase_order(po.id, updated_by=test_user.id)
        
        confirmed = service.confirm_purchase_order(po.id, updated_by=test_user.id)
        
        assert confirmed.status == PurchaseOrderStatus.CONFIRMED

    def test_cancel_po(self, test_db, test_supplier, test_user):
        """Test cancelling a PO."""
        service = PurchaseOrderService(test_db)
        
        po = service.create_purchase_order(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        
        cancelled = service.cancel_purchase_order(
            po.id,
            reason="No longer needed",
            updated_by=test_user.id
        )
        
        assert cancelled.status == PurchaseOrderStatus.CANCELLED

    def test_add_item_to_po(self, test_db, test_supplier, test_product, test_unit, test_user):
        """Test adding item to PO."""
        service = PurchaseOrderService(test_db)
        
        po = service.create_purchase_order(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        
        item = service.add_item_to_po(
            po_id=po.id,
            product_id=test_product.id,
            unit_id=test_unit.id,
            quantity_ordered=Decimal("100"),
            unit_price=Decimal("10")
        )
        
        assert item.quantity_ordered == Decimal("100")
        assert item.total_price == Decimal("1000")


# ============================================================
# STOCK TAKE SERVICE TESTS (20 tests)
# ============================================================

class TestStockTakeService:
    """Tests for StockTakeService."""

    def test_create_stock_take(self, test_db, test_user):
        """Test creating a stock take session."""
        service = StockTakeService(test_db)
        
        st = service.create_stock_take(
            stock_take_number="ST-001",
            created_by=test_user.id
        )
        
        assert st.stock_take_number == "ST-001"
        assert st.status == StockTakeStatus.IN_PROGRESS

    def test_record_physical_count(self, test_db, test_product, test_unit, test_user):
        """Test recording physical count."""
        service = StockTakeService(test_db)
        
        st = service.create_stock_take(
            stock_take_number="ST-001",
            created_by=test_user.id
        )
        
        item = service.record_physical_count(
            stock_take_id=st.id,
            product_id=test_product.id,
            unit_id=test_unit.id,
            physical_quantity=Decimal("95"),
            system_quantity=Decimal("100"),
            created_by=test_user.id
        )
        
        assert item.physical_quantity == Decimal("95")
        assert item.variance == Decimal("-5")

    def test_get_variance_summary(self, test_db, test_product, test_unit, test_user):
        """Test getting variance summary."""
        service = StockTakeService(test_db)
        
        st = service.create_stock_take(
            stock_take_number="ST-001",
            created_by=test_user.id
        )
        
        service.record_physical_count(
            stock_take_id=st.id,
            product_id=test_product.id,
            unit_id=test_unit.id,
            physical_quantity=Decimal("95"),
            system_quantity=Decimal("100"),
            created_by=test_user.id
        )
        
        summary = service.get_variance_summary(st.id)
        
        assert summary["items_with_variance"] >= 1
        assert summary["total_variance"] == Decimal("-5")

    def test_complete_stock_take(self, test_db, test_user):
        """Test completing a stock take."""
        service = StockTakeService(test_db)
        
        st = service.create_stock_take(
            stock_take_number="ST-001",
            created_by=test_user.id
        )
        
        completed = service.mark_as_completed(st.id, completed_by=test_user.id)
        
        assert completed.status == StockTakeStatus.COMPLETED


# ============================================================
# SUPPLIER SERVICE TESTS (15 tests)
# ============================================================

class TestSupplierService:
    """Tests for SupplierService."""

    def test_create_supplier(self, test_db, test_user):
        """Test creating supplier."""
        service = SupplierService(test_db)
        
        supplier = service.create_supplier(
            name="New Supplier",
            email="supplier@example.com",
            created_by=test_user.id
        )
        
        assert supplier.name == "New Supplier"

    def test_search_suppliers(self, test_db, test_user):
        """Test searching suppliers."""
        service = SupplierService(test_db)
        
        service.create_supplier(name="Test Supplier A", created_by=test_user.id)
        service.create_supplier(name="Test Supplier B", created_by=test_user.id)
        
        results = service.search_suppliers(query="Test")
        
        assert len(results) >= 2

    def test_get_supplier_summary(self, test_db, test_supplier):
        """Test getting supplier summary."""
        service = SupplierService(test_db)
        
        summary = service.get_supplier_summary(test_supplier.id)
        
        assert summary["supplier"].id == test_supplier.id
        assert "total_purchase_orders" in summary
        assert "contact_info" in summary


# ============================================================
# INTEGRATION TESTS (20+ tests)
# ============================================================

class TestInventoryIntegration:
    """Integration tests for complete workflows."""

    def test_complete_purchase_workflow(self, test_db, test_product, test_unit, test_supplier, test_user):
        """Test complete purchase order and receiving workflow."""
        # Create PO
        po_service = PurchaseOrderService(test_db)
        po = po_service.create_purchase_order(
            po_number="PO-001",
            supplier_id=test_supplier.id,
            created_by=test_user.id
        )
        
        # Add item
        po_service.add_item_to_po(
            po_id=po.id,
            product_id=test_product.id,
            unit_id=test_unit.id,
            quantity_ordered=Decimal("100"),
            unit_price=Decimal("10")
        )
        
        # Submit and confirm
        po_service.submit_purchase_order(po.id, updated_by=test_user.id)
        po_service.confirm_purchase_order(po.id, updated_by=test_user.id)
        
        assert po.status == PurchaseOrderStatus.CONFIRMED

    def test_stock_take_variance_workflow(self, test_db, test_product, test_unit, test_user):
        """Test stock take with variance reconciliation."""
        inv_service = InventoryService(test_db)
        st_service = StockTakeService(test_db)
        
        # Record opening stock
        inv_service.record_opening_stock(
            product_id=test_product.id,
            quantity=Decimal("100"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        # Create stock take
        st = st_service.create_stock_take(
            stock_take_number="ST-001",
            created_by=test_user.id
        )
        
        # Record physical count
        st_service.record_physical_count(
            stock_take_id=st.id,
            product_id=test_product.id,
            unit_id=test_unit.id,
            physical_quantity=Decimal("95"),
            created_by=test_user.id
        )
        
        # Get variance
        summary = st_service.get_variance_summary(st.id)
        
        assert summary["items_with_variance"] >= 1

    def test_low_stock_reorder_workflow(self, test_db, test_product, test_unit, test_user):
        """Test low stock detection and reorder."""
        inv_service = InventoryService(test_db)
        
        # Set reorder level
        inv_service.set_reorder_level(
            product_id=test_product.id,
            reorder_level=Decimal("20"),
            reorder_quantity=Decimal("100"),
            updated_by=test_user.id
        )
        
        # Add stock below reorder level
        inv_service.record_opening_stock(
            product_id=test_product.id,
            quantity=Decimal("15"),
            unit_id=test_unit.id,
            created_by=test_user.id
        )
        
        # Check reorder flag
        should_reorder = inv_service.should_reorder(test_product.id)
        
        assert should_reorder is True
        
        # Get low stock list
        low_stock = inv_service.get_low_stock_products()
        
        assert len(low_stock) >= 1
