"""Focused Phase 4 sales transaction tests."""

from decimal import Decimal
from uuid import uuid4

import pytest

from app.core.exceptions import InvalidPaymentAmount, MissingCostPrice
from app.database.models.auth import Role, User
from app.database.models.inventory import StockMovement, StockMovementType
from app.database.models.product import (
    Category, OpeningStock, Product, ProductPrice, ProductUnit, Unit,
)
from app.database.models.sales import PaymentMethod, SalesOrderStatus
from app.services.sales_service import SalesService


@pytest.fixture
def sales_fixture(test_db):
    role = Role(id=uuid4(), name="Salesperson")
    user = User(
        id=uuid4(), username="cashier", passcode="legacy",
        role_id=role.id, is_active=True,
    )
    category = Category(id=uuid4(), name="Sales Test")
    unit = Unit(
        id=uuid4(), name="Piece", code="pcs", unit_type="count", is_active=True
    )
    product = Product(
        id=uuid4(), name="Test Item", sku="SALE-001",
        category_id=category.id, base_unit_id=unit.id, is_active=True,
    )
    product_unit = ProductUnit(
        id=uuid4(), product_id=product.id, unit_id=unit.id,
        conversion_ratio=Decimal("1"), is_enabled=True,
    )
    price = ProductPrice(
        id=uuid4(), product_id=product.id, product_unit_id=product_unit.id,
        selling_price=Decimal("500"), is_active=True,
    )
    opening = OpeningStock(
        id=uuid4(), product_id=product.id, quantity_base_unit=Decimal("10"),
        cost_per_base_unit=Decimal("300"), total_value=Decimal("3000"),
    )
    stock = StockMovement(
        id=uuid4(), product_id=product.id,
        movement_type=StockMovementType.OPENING,
        quantity_base_unit=Decimal("10"), unit_id=unit.id,
        quantity_in_unit=Decimal("10"), created_by=user.id,
    )
    test_db.add_all([role, user, category, unit, product, product_unit, price, opening, stock])
    test_db.commit()
    return test_db, user, product, unit


def test_cash_checkout_records_invoice_and_deducts_stock(sales_fixture):
    session, user, product, unit = sales_fixture
    service = SalesService(session)
    order = service.start_new_order(user.id)
    service.add_item_to_order(order.id, product.id, unit.id, Decimal("2"), user.id)

    completed = service.checkout(order.id, PaymentMethod.CASH, Decimal("1200"), user.id)

    assert completed.status == SalesOrderStatus.COMPLETED
    assert completed.total_amount == Decimal("1000.00")
    assert completed.change_amount == Decimal("200.00")
    assert len(completed.invoices) == 1
    assert service._stock_level(product.id) == Decimal("8.000000")


def test_checkout_rejects_underpayment_without_mutating_order(sales_fixture):
    session, user, product, unit = sales_fixture
    service = SalesService(session)
    order = service.start_new_order(user.id)
    service.add_item_to_order(order.id, product.id, unit.id, Decimal("2"), user.id)

    with pytest.raises(InvalidPaymentAmount):
        service.checkout(order.id, PaymentMethod.TRANSFER, Decimal("10"), user.id)

    session.refresh(order)
    assert order.status == SalesOrderStatus.DRAFT
    assert service._stock_level(product.id) == Decimal("10.000000")


def test_checkout_requires_actual_cost_snapshot(test_db):
    role = Role(id=uuid4(), name="Salesperson")
    user = User(id=uuid4(), username="cashier-no-cost", passcode="legacy", role_id=role.id, is_active=True)
    category = Category(id=uuid4(), name="No Cost")
    unit = Unit(id=uuid4(), name="Piece", code="pcs2", unit_type="count", is_active=True)
    product = Product(id=uuid4(), name="No Cost Item", sku="SALE-002", category_id=category.id, base_unit_id=unit.id, is_active=True)
    product_unit = ProductUnit(id=uuid4(), product_id=product.id, unit_id=unit.id, conversion_ratio=Decimal("1"), is_enabled=True)
    price = ProductPrice(id=uuid4(), product_id=product.id, product_unit_id=product_unit.id, selling_price=Decimal("500"), is_active=True)
    stock = StockMovement(id=uuid4(), product_id=product.id, movement_type=StockMovementType.OPENING, quantity_base_unit=Decimal("2"), unit_id=unit.id, quantity_in_unit=Decimal("2"), created_by=user.id)
    test_db.add_all([role, user, category, unit, product, product_unit, price, stock])
    test_db.commit()
    service = SalesService(test_db)
    order = service.start_new_order(user.id)
    service.add_item_to_order(order.id, product.id, unit.id, Decimal("1"), user.id)

    with pytest.raises(MissingCostPrice):
        service.checkout(order.id, PaymentMethod.CASH, Decimal("500"), user.id)
