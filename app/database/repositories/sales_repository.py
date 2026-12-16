"""Repositories for Phase 4 sales and customer records."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from sqlalchemy import or_

from app.database.models.sales import (
    Customer, Invoice, Payment, SalesOrder, SalesOrderItem,
    SalesOrderStatus,
)
from app.database.repositories.base_repository import BaseRepository
from app.core.exceptions import RecordNotFound


class CustomerRepository(BaseRepository[Customer]):
    model = Customer

    def search(self, query: Optional[str] = None) -> List[Customer]:
        statement = self.session.query(Customer).filter(Customer.is_active.is_(True))
        if query:
            value = f"%{query.strip()}%"
            statement = statement.filter(or_(
                Customer.name.ilike(value),
                Customer.email.ilike(value),
                Customer.phone.ilike(value),
            ))
        return statement.order_by(Customer.name.asc()).limit(100).all()

    def get_active_credit_customers(self) -> List[Customer]:
        return self.session.query(Customer).filter(
            Customer.is_active.is_(True), Customer.credit_used > 0
        ).order_by(Customer.name.asc()).all()


class SalesOrderRepository(BaseRepository[SalesOrder]):
    model = SalesOrder

    def get_by_order_number(self, order_number: str) -> Optional[SalesOrder]:
        return self.session.query(SalesOrder).filter(
            SalesOrder.order_number == order_number
        ).first()

    def get_draft(self, order_id: UUID) -> SalesOrder:
        order = self.session.query(SalesOrder).filter(
            SalesOrder.id == order_id,
            SalesOrder.status == SalesOrderStatus.DRAFT,
        ).first()
        if order is None:
            raise RecordNotFound(f"Draft sales order not found: {order_id}")
        return order

    def get_today_completed(self) -> List[SalesOrder]:
        start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        return self.session.query(SalesOrder).filter(
            SalesOrder.status == SalesOrderStatus.COMPLETED,
            SalesOrder.completed_at >= start,
        ).order_by(SalesOrder.completed_at.desc()).all()


class SalesOrderItemRepository(BaseRepository[SalesOrderItem]):
    model = SalesOrderItem

    def get_order_items(self, order_id: UUID) -> List[SalesOrderItem]:
        return self.session.query(SalesOrderItem).filter(
            SalesOrderItem.sales_order_id == order_id
        ).order_by(SalesOrderItem.created_at.asc()).all()


class PaymentRepository(BaseRepository[Payment]):
    model = Payment

    def get_order_payments(self, order_id: UUID) -> List[Payment]:
        return self.session.query(Payment).filter(
            Payment.sales_order_id == order_id
        ).order_by(Payment.created_at.asc()).all()


class InvoiceRepository(BaseRepository[Invoice]):
    model = Invoice

    def get_by_invoice_number(self, invoice_number: str) -> Optional[Invoice]:
        return self.session.query(Invoice).filter(
            Invoice.invoice_number == invoice_number
        ).first()

    def get_order_invoice(self, order_id: UUID) -> Optional[Invoice]:
        return self.session.query(Invoice).filter(
            Invoice.sales_order_id == order_id
        ).order_by(Invoice.created_at.desc()).first()
