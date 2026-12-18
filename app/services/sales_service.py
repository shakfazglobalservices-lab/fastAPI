"""Sales order and cart business rules for the POS terminal."""

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    InsufficientStock, InvalidPaymentAmount, InvalidTransaction,
    MissingCostPrice, RecordNotFound, ValidationError,
)
from app.database.models.inventory import StockMovement, StockMovementType
from app.database.models.product import OpeningStock, ProductPrice, ProductUnit
from app.database.models.sales import (
    Invoice, InvoiceStatus, Payment, PaymentMethod, PaymentStatus,
    SalesOrder, SalesOrderItem, SalesOrderStatus, SalesReturn, SalesReturnItem,
    ReturnStatus,
)
from app.database.models.financial import CustomerLedgerEntry
from app.database.models.financial import DailyClosure, ClosureStatus
from app.database.repositories.repository_factory import RepositoryFactory
from app.services.sync_service import SyncService
from app.services.converters import Converter


MONEY = Decimal("0.01")


def money(value: Any) -> Decimal:
    return Decimal(str(value or 0)).quantize(MONEY, rounding=ROUND_HALF_UP)


class SalesService:
    """Coordinates draft sales and atomic checkout operations."""

    def __init__(self, session: Session):
        self.session = session
        self.repos = RepositoryFactory(session)
        self.converter = Converter(session)

    def _new_order_number(self) -> str:
        prefix = datetime.utcnow().strftime("JFS-%Y%m%d")
        count = self.session.query(SalesOrder).filter(
            SalesOrder.order_number.like(f"{prefix}-%")
        ).count()
        return f"{prefix}-{count + 1:04d}"

    def start_new_order(
        self, created_by: UUID, customer_id: Optional[UUID] = None
    ) -> SalesOrder:
        order = SalesOrder(
            order_number=self._new_order_number(),
            customer_id=customer_id,
            created_by=created_by,
            status=SalesOrderStatus.DRAFT,
        )
        self.session.add(order)
        self.session.flush()
        return order

    def can_edit_order(self, order_id: UUID, user_id: Optional[UUID] = None) -> bool:
        """Only unsynced draft orders may be changed in the POS."""
        order = self.session.query(SalesOrder).filter(SalesOrder.id == order_id).first()
        if order is None or order.status != SalesOrderStatus.DRAFT:
            return False
        if user_id is not None and order.created_by != user_id:
            return False
        return not SyncService(self.session).entity_has_remote_record("sales_order", order.id)

    def delete_unsynced_order(self, order_id: UUID, user_id: UUID) -> None:
        """Delete a paused local order only before it has been synchronized."""
        order = self.session.query(SalesOrder).filter(SalesOrder.id == order_id).first()
        if order is None:
            raise RecordNotFound(f"Sales order not found: {order_id}")
        if not self.can_edit_order(order_id, user_id):
            raise ValidationError("Only your unsynced draft orders can be deleted")
        from app.database.models.sync import SyncOperation
        self.session.query(SyncOperation).filter(
            SyncOperation.entity_type == "sales_order",
            SyncOperation.entity_id == str(order.id),
            SyncOperation.status.in_(("pending", "failed", "conflict")),
        ).delete(synchronize_session=False)
        self.session.delete(order)
        self.session.commit()

    def _get_price(self, product_id: UUID, product_unit_id: Optional[UUID]) -> ProductPrice:
        query = self.session.query(ProductPrice).filter(
            ProductPrice.product_id == product_id,
            ProductPrice.is_active.is_(True),
        )
        if product_unit_id:
            # A newer product-level price must not be hidden by an older
            # unit-specific price created during product registration.
            query = query.filter(
                (ProductPrice.product_unit_id == product_unit_id)
                | ProductPrice.product_unit_id.is_(None)
            )
        price = query.order_by(ProductPrice.effective_from.desc()).first()
        if not price:
            raise ValidationError("No active selling price is configured for this product")
        return price

    def _stock_level(self, product_id: UUID) -> Decimal:
        result = self.session.query(StockMovement.quantity_base_unit).filter(
            StockMovement.product_id == product_id
        ).all()
        level = sum((Decimal(str(row[0] or 0)) for row in result), Decimal("0"))
        if not self.session.query(StockMovement).filter(
            StockMovement.product_id == product_id,
            StockMovement.movement_type == StockMovementType.OPENING,
        ).first():
            opening = self.session.query(OpeningStock).filter(
                OpeningStock.product_id == product_id
            ).order_by(OpeningStock.stock_date.desc()).first()
            if opening:
                level += Decimal(str(opening.quantity_base_unit or 0))
        return level

    def _cost_snapshot(self, product_id: UUID) -> Optional[Decimal]:
        opening = self.session.query(OpeningStock).filter(
            OpeningStock.product_id == product_id
        ).order_by(OpeningStock.stock_date.desc()).first()
        return money(opening.cost_per_base_unit) if opening else None

    def add_item_to_order(
        self,
        order_id: UUID,
        product_id: UUID,
        unit_id: UUID,
        quantity: Decimal,
        created_by: Optional[UUID] = None,
        unit_price: Optional[Decimal] = None,
        discount_percent: Decimal = Decimal("0"),
    ) -> SalesOrderItem:
        if not self.can_edit_order(order_id, created_by):
            raise ValidationError("This order is locked because it has already been synchronized")
        order = self.repos.sales_order.get_draft(order_id)
        product = self.repos.product.read_or_404(product_id)
        product_unit = self.session.query(ProductUnit).filter(
            ProductUnit.product_id == product_id,
            ProductUnit.unit_id == unit_id,
            ProductUnit.is_enabled.is_(True),
        ).first()
        if product_unit is None:
            raise ValidationError("The selected selling unit is not enabled for this product")

        quantity = Decimal(str(quantity))
        discount_percent = Decimal(str(discount_percent))
        if quantity <= 0:
            raise ValidationError("Quantity must be greater than zero")
        if discount_percent < 0 or discount_percent > 100:
            raise ValidationError("Discount must be between 0 and 100 percent")

        base_quantity = self.converter.get_base_unit_quantity(
            quantity, unit_id, product_id
        )
        available = self._stock_level(product_id)
        existing = sum(
            (Decimal(str(item.base_quantity)) for item in self._items_for_order(order.id)),
            Decimal("0"),
        )
        if available < existing + base_quantity:
            raise InsufficientStock(str(product_id), float(existing + base_quantity), float(available))

        price = self._get_price(product_id, product_unit.id)
        selling_price = money(unit_price if unit_price is not None else price.selling_price)
        if selling_price < 0:
            raise ValidationError("Selling price cannot be negative")
        line_gross = money(quantity * selling_price)
        discount_amount = money(line_gross * discount_percent / Decimal("100"))
        item_total = money(line_gross - discount_amount)

        existing_item = self.session.query(SalesOrderItem).filter(
            SalesOrderItem.sales_order_id == order.id,
            SalesOrderItem.product_id == product.id,
            SalesOrderItem.product_unit_id == product_unit.id,
            SalesOrderItem.unit_id == unit_id,
        ).first()
        if existing_item:
            # Re-selecting an item after an admin price update should merge
            # into the cart at the current active selling price.
            existing_item.unit_price = selling_price
            existing_item.quantity = Decimal(str(existing_item.quantity)) + quantity
            existing_item.base_quantity = Decimal(str(existing_item.base_quantity)) + base_quantity
            line_gross = money(existing_item.quantity * existing_item.unit_price)
            existing_item.discount_amount = money(line_gross * existing_item.discount_percent / Decimal("100"))
            existing_item.item_total = money(line_gross - existing_item.discount_amount)
            self.session.flush()
            self.recalculate_order(order)
            return existing_item

        item = SalesOrderItem(
            sales_order_id=order.id,
            product_id=product.id,
            product_unit_id=product_unit.id,
            unit_id=unit_id,
            quantity=quantity,
            base_quantity=base_quantity,
            unit_price=selling_price,
            unit_cost=self._cost_snapshot(product_id),
            discount_percent=discount_percent,
            discount_amount=discount_amount,
            item_total=item_total,
            created_by=created_by,
        )
        self.session.add(item)
        self.session.flush()
        self.recalculate_order(order)
        return item

    def update_item_quantity(self, order_id: UUID, item_id: UUID, quantity: Decimal) -> SalesOrderItem:
        if not self.can_edit_order(order_id):
            raise ValidationError("This order is locked because it has already been synchronized")
        order = self.repos.sales_order.get_draft(order_id)
        item = self.session.query(SalesOrderItem).filter(
            SalesOrderItem.id == item_id, SalesOrderItem.sales_order_id == order.id
        ).first()
        if item is None:
            raise RecordNotFound(f"Sale item not found: {item_id}")
        quantity = Decimal(str(quantity))
        if quantity <= 0:
            raise ValidationError("Quantity must be greater than zero")
        base_quantity = self.converter.get_base_unit_quantity(quantity, item.unit_id, item.product_id)
        other_quantity = sum((Decimal(str(row.base_quantity)) for row in self._items_for_order(order.id) if row.id != item.id), Decimal("0"))
        available = self._stock_level(item.product_id)
        if available < other_quantity + base_quantity:
            raise InsufficientStock(str(item.product_id), float(other_quantity + base_quantity), float(available))
        item.quantity = quantity
        item.base_quantity = base_quantity
        line_gross = money(quantity * item.unit_price)
        item.discount_amount = money(line_gross * item.discount_percent / Decimal("100"))
        item.item_total = money(line_gross - item.discount_amount)
        self.session.flush()
        self.recalculate_order(order)
        return item

    def remove_item(self, order_id: UUID, item_id: UUID) -> None:
        if not self.can_edit_order(order_id):
            raise ValidationError("This order is locked because it has already been synchronized")
        order = self.repos.sales_order.get_draft(order_id)
        item = self.session.query(SalesOrderItem).filter(
            SalesOrderItem.id == item_id,
            SalesOrderItem.sales_order_id == order.id,
        ).first()
        if item is None:
            raise RecordNotFound(f"Sale item not found: {item_id}")
        self.session.delete(item)
        self.session.flush()
        self.recalculate_order(order)

    def recalculate_order(self, order: SalesOrder) -> SalesOrder:
        items = self._items_for_order(order.id)
        order.subtotal = money(sum((money(item.item_total) for item in items), Decimal("0")))
        order.tax_amount = Decimal("0")
        order.total_amount = money(order.subtotal - money(order.discount_amount) + order.tax_amount)
        self.session.flush()
        return order

    def _items_for_order(self, order_id: UUID) -> List[SalesOrderItem]:
        """Read current line items without relying on a cached relationship."""
        return self.session.query(SalesOrderItem).filter(
            SalesOrderItem.sales_order_id == order_id
        ).order_by(SalesOrderItem.created_at.asc()).all()

    def get_order_summary(self, order_id: UUID) -> Dict[str, Any]:
        order = self.session.query(SalesOrder).filter(SalesOrder.id == order_id).first()
        if order is None:
            raise RecordNotFound(f"Sales order not found: {order_id}")
        self.recalculate_order(order)
        items = self._items_for_order(order.id)
        return {
            "order": order,
            "items": items,
            "subtotal": money(order.subtotal),
            "discount": money(order.discount_amount),
            "tax": money(order.tax_amount),
            "total": money(order.total_amount),
            "items_count": len(items),
        }

    def checkout(
        self,
        order_id: UUID,
        payment_method: PaymentMethod,
        amount_paid: Decimal,
        created_by: UUID,
        reference_number: Optional[str] = None,
    ) -> SalesOrder:
        return self.checkout_mixed(
            order_id,
            [(payment_method, amount_paid, reference_number)],
            created_by,
        )

    def checkout_mixed(
        self,
        order_id: UUID,
        allocations: List[tuple[PaymentMethod, Decimal, Optional[str]]],
        created_by: UUID,
    ) -> SalesOrder:
        """Complete a sale using one or more payment allocations atomically."""
        try:
            return self._checkout_allocations(order_id, allocations, created_by)
        except (
            InvalidPaymentAmount,
            InvalidTransaction,
            MissingCostPrice,
            InsufficientStock,
            ValidationError,
            RecordNotFound,
        ):
            # These checks happen before payment or stock rows are written;
            # preserve the draft order so the cashier can correct it.
            raise
        except Exception:
            self.session.rollback()
            raise

    def _checkout(
        self,
        order_id: UUID,
        payment_method: PaymentMethod,
        amount_paid: Decimal,
        created_by: UUID,
        reference_number: Optional[str] = None,
    ) -> SalesOrder:
        return self._checkout_allocations(
            order_id, [(payment_method, amount_paid, reference_number)], created_by
        )

    def _checkout_allocations(
        self,
        order_id: UUID,
        allocations: List[tuple[PaymentMethod, Decimal, Optional[str]]],
        created_by: UUID,
    ) -> SalesOrder:
        """Complete an order, payment, invoice, and stock movements atomically."""
        order = self.repos.sales_order.get_draft(order_id)
        business_date = (order.order_date or datetime.utcnow()).date()
        if self.session.query(DailyClosure).filter(
            DailyClosure.closure_date == business_date,
            DailyClosure.status == ClosureStatus.CLOSED,
        ).first():
            raise InvalidTransaction("This business date is closed and cannot accept new sales")
        self.recalculate_order(order)
        items = self._items_for_order(order.id)
        if not items:
            raise InvalidTransaction("Cannot checkout an empty order")
        if any(item.unit_cost is None for item in items):
            raise MissingCostPrice("Every sale item must have a recorded inventory cost")

        if not allocations:
            raise InvalidPaymentAmount("At least one payment is required")
        normalized = [
            (method, money(amount), reference)
            for method, amount, reference in allocations
        ]
        if any(amount <= 0 for _, amount, _ in normalized):
            raise InvalidPaymentAmount("Payment amount must be greater than zero")
        amount_paid = money(sum((amount for _, amount, _ in normalized), Decimal("0")))
        total = money(order.total_amount)
        has_credit = any(method == PaymentMethod.CREDIT for method, _, _ in normalized)
        if amount_paid < total and not has_credit:
            raise InvalidPaymentAmount("Payment allocations must cover the full order total")
        if has_credit and order.customer_id is None:
            raise InvalidTransaction("Credit sales require a customer account")

        if has_credit:
            customer = self.repos.customer.read_or_404(order.customer_id)
            available_credit = money(customer.credit_limit) - money(customer.credit_used)
            non_credit_paid = money(sum(
                (amount for method, amount, _ in normalized if method != PaymentMethod.CREDIT),
                Decimal("0"),
            ))
            outstanding = money(max(total - non_credit_paid, Decimal("0")))
            if outstanding > available_credit:
                raise InvalidPaymentAmount("Customer credit limit would be exceeded")
            customer.credit_used = money(customer.credit_used + outstanding)
            self.session.add(CustomerLedgerEntry(
                customer_id=customer.id,
                transaction_type="credit_sale",
                transaction_id=order.id,
                amount=outstanding,
                description=f"Credit sale {order.order_number}",
                created_by=created_by,
            ))

        for item in items:
            current_stock = self._stock_level(item.product_id)
            if current_stock < Decimal(str(item.base_quantity)):
                raise InsufficientStock(
                    str(item.product_id), float(item.base_quantity), float(current_stock)
                )
            self.session.add(StockMovement(
                product_id=item.product_id,
                movement_type=StockMovementType.SALE_OUT,
                quantity_base_unit=-Decimal(str(item.base_quantity)),
                unit_id=item.unit_id,
                quantity_in_unit=-Decimal(str(item.quantity)),
                reference_type="sales_order",
                reference_id=order.id,
                created_by=created_by,
            ))

        for method, amount, reference in normalized:
            self.session.add(Payment(
                sales_order_id=order.id,
                payment_method=method,
                amount=amount,
                reference_number=reference,
                status=PaymentStatus.COMPLETED,
                processed_at=datetime.utcnow(),
                created_by=created_by,
            ))
        customer_name = order.customer.name if order.customer else "Walk-in Customer"
        self.session.add(Invoice(
            invoice_number=f"INV-{order.order_number}",
            sales_order_id=order.id,
            customer_name=customer_name,
            customer_email=order.customer.email if order.customer else None,
            customer_phone=order.customer.phone if order.customer else None,
            status=InvoiceStatus.PAID if amount_paid >= total else InvoiceStatus.ISSUED,
            created_by=created_by,
        ))
        order.payment_method = normalized[0][0] if len(normalized) == 1 else PaymentMethod.MIXED
        order.amount_paid = amount_paid
        order.change_amount = money(amount_paid - total) if any(
            method == PaymentMethod.CASH for method, _, _ in normalized
        ) else Decimal("0")
        order.status = SalesOrderStatus.COMPLETED
        order.completed_at = datetime.utcnow()
        SyncService(self.session).enqueue(
            entity_type="sales_order",
            entity_id=order.id,
            operation="upsert",
            operation_key=f"sales_order:{order.id}:completed",
            payload={
                "order_number": order.order_number,
                "order_date": order.order_date.isoformat() if order.order_date else None,
                "customer_id": str(order.customer_id) if order.customer_id else None,
                "created_by": str(created_by),
                "status": order.status.value,
                "subtotal": str(order.subtotal),
                "discount_amount": str(order.discount_amount),
                "tax_amount": str(order.tax_amount),
                "total_amount": str(order.total_amount),
                "amount_paid": str(order.amount_paid),
                "change_amount": str(order.change_amount),
                "payment_method": order.payment_method.value if order.payment_method else None,
                "completed_at": order.completed_at.isoformat() if order.completed_at else None,
                "items": [
                    {
                        "id": str(item.id),
                        "product_id": str(item.product_id),
                        "product_unit_id": str(item.product_unit_id),
                        "unit_id": str(item.unit_id),
                        "quantity": str(item.quantity),
                        "base_quantity": str(item.base_quantity),
                        "unit_price": str(item.unit_price),
                        "unit_cost": str(item.unit_cost) if item.unit_cost is not None else None,
                        "discount_percent": str(item.discount_percent),
                        "discount_amount": str(item.discount_amount),
                        "item_total": str(item.item_total),
                    }
                    for item in items
                ],
                "payments": [
                    {
                        "id": str(payment.id),
                        "payment_method": payment.payment_method.value,
                        "amount": str(payment.amount),
                        "reference_number": payment.reference_number,
                        "status": payment.status.value,
                        "processed_at": payment.processed_at.isoformat() if payment.processed_at else None,
                    }
                    for payment in order.payments
                ],
                "invoice": {
                    "invoice_number": f"INV-{order.order_number}",
                    "customer_name": customer_name,
                    "customer_email": order.customer.email if order.customer else None,
                    "customer_phone": order.customer.phone if order.customer else None,
                    "status": InvoiceStatus.PAID.value if amount_paid >= total else InvoiceStatus.ISSUED.value,
                },
            },
        )
        self.session.commit()
        return order

    def get_today_sales(self) -> List[SalesOrder]:
        return self.repos.sales_order.get_today_completed()

    def refund_order(self, order_id: UUID, created_by: UUID, reason: str) -> SalesReturn:
        """Refund a completed sale and put every sold quantity back into stock."""
        order = self.session.query(SalesOrder).filter(
            SalesOrder.id == order_id,
            SalesOrder.status == SalesOrderStatus.COMPLETED,
        ).first()
        if order is None:
            raise RecordNotFound(f"Completed sales order not found: {order_id}")
        if not reason or not reason.strip():
            raise ValidationError("A return reason is required")
        existing = self.session.query(SalesReturn).filter(
            SalesReturn.sales_order_id == order.id,
            SalesReturn.status == ReturnStatus.COMPLETED,
        ).first()
        if existing:
            raise InvalidTransaction("This sale has already been refunded")
        items = self._items_for_order(order.id)
        returned = SalesReturn(
            sales_order_id=order.id,
            return_number=f"RET-{order.order_number}",
            total_amount=money(order.total_amount),
            reason=reason.strip(),
            status=ReturnStatus.COMPLETED,
            created_by=created_by,
        )
        self.session.add(returned)
        self.session.flush()
        for item in items:
            self.session.add(SalesReturnItem(
                sales_return_id=returned.id,
                sales_order_item_id=item.id,
                product_id=item.product_id,
                unit_id=item.unit_id,
                quantity=item.quantity,
                base_quantity=item.base_quantity,
                amount=item.item_total,
            ))
            self.session.add(StockMovement(
                product_id=item.product_id,
                movement_type=StockMovementType.RETURN_IN,
                quantity_base_unit=Decimal(str(item.base_quantity)),
                unit_id=item.unit_id,
                quantity_in_unit=Decimal(str(item.quantity)),
                reference_type="sales_return",
                reference_id=returned.id,
                created_by=created_by,
            ))
        order.status = SalesOrderStatus.REFUNDED
        self.session.commit()
        return returned

    def get_daily_total(self) -> Decimal:
        return money(sum((money(order.total_amount) for order in self.get_today_sales()), Decimal("0")))
