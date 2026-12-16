"""Read-only Phase 6 operational and financial summaries."""

from datetime import date, datetime, timedelta
from decimal import Decimal
import csv
from pathlib import Path

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.models.financial import CustomerLedgerEntry, DailyClosure, Expense, SupplierLedgerEntry, ClosureStatus
from app.database.models.inventory import StockMovement
from app.database.models.sales import Payment, PaymentMethod, SalesOrder, SalesOrderItem, SalesOrderStatus
from app.services.finance_service import money


class ReportService:
    def __init__(self, session: Session):
        self.session = session

    def sales_summary(self, start: datetime, end: datetime):
        orders = self.session.query(SalesOrder).filter(
            SalesOrder.status == SalesOrderStatus.COMPLETED,
            SalesOrder.completed_at >= start,
            SalesOrder.completed_at < end,
        ).all()
        total = money(sum((Decimal(str(item.total_amount or 0)) for item in orders), Decimal("0")))
        gross_profit = Decimal("0")
        for order in orders:
            for item in self.session.query(SalesOrderItem).filter(SalesOrderItem.sales_order_id == order.id).all():
                gross_profit += Decimal(str(item.item_total or 0)) - Decimal(str(item.unit_cost or 0)) * Decimal(str(item.base_quantity or 0))
        return {"count": len(orders), "total": total, "gross_profit": money(gross_profit)}

    def payment_reconciliation(self, start: datetime, end: datetime):
        rows = self.session.query(Payment.payment_method, func.sum(Payment.amount)).join(
            SalesOrder, SalesOrder.id == Payment.sales_order_id
        ).filter(SalesOrder.status == SalesOrderStatus.COMPLETED, Payment.processed_at >= start, Payment.processed_at < end).group_by(Payment.payment_method).all()
        result = {method.value: money(amount) for method, amount in rows}
        return {method.value: result.get(method.value, money(0)) for method in PaymentMethod if method != PaymentMethod.MIXED}

    def inventory_summary(self):
        rows = self.session.query(StockMovement.product_id, func.sum(StockMovement.quantity_base_unit)).group_by(StockMovement.product_id).all()
        return {"products": len(rows), "units": Decimal(sum((Decimal(str(row[1] or 0)) for row in rows), Decimal("0")))}

    def customer_outstanding(self):
        value = self.session.query(func.sum(CustomerLedgerEntry.amount)).scalar() or 0
        return money(value)

    def supplier_debt(self):
        value = self.session.query(func.sum(SupplierLedgerEntry.amount)).scalar() or 0
        return money(value)

    def expenses(self, start: datetime, end: datetime):
        value = self.session.query(func.sum(Expense.amount)).filter(Expense.expense_date >= start, Expense.expense_date < end).scalar() or 0
        return money(value)

    def export_csv(self, start: datetime, end: datetime, path: str) -> str:
        sales = self.sales_summary(start, end)
        payments = self.payment_reconciliation(start, end)
        target = Path(path)
        with target.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["Shakfaz Store Report", start.isoformat(), end.isoformat()])
            writer.writerow(["Sales count", sales["count"]])
            writer.writerow(["Sales total", sales["total"]])
            writer.writerow(["Gross profit", sales["gross_profit"]])
            writer.writerow(["Customer outstanding", self.customer_outstanding()])
            writer.writerow(["Supplier debt", self.supplier_debt()])
            writer.writerow(["Expenses", self.expenses(start, end)])
            writer.writerow([])
            writer.writerow(["Payment method", "Amount"])
            writer.writerows(payments.items())
            writer.writerow([])
            writer.writerow(["Order", "Date", "Customer", "Payment", "Product", "Quantity", "Sale total", "Gross profit"])
            for order in self.session.query(SalesOrder).filter(
                SalesOrder.status == SalesOrderStatus.COMPLETED,
                SalesOrder.completed_at >= start,
                SalesOrder.completed_at < end,
            ).order_by(SalesOrder.completed_at.asc()).all():
                items = self.session.query(SalesOrderItem).filter(SalesOrderItem.sales_order_id == order.id).all()
                for item in items:
                    profit = Decimal(str(item.item_total or 0)) - Decimal(str(item.unit_cost or 0)) * Decimal(str(item.base_quantity or 0))
                    writer.writerow([order.order_number, order.completed_at.isoformat(), order.customer.name if order.customer else "Walk-in customer", order.payment_method.value if order.payment_method else "", item.product.name, item.quantity, item.item_total, money(profit)])
        return str(target)

    def export_pdf(self, start: datetime, end: datetime, path: str) -> str:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        sales = self.sales_summary(start, end)
        payments = self.payment_reconciliation(start, end)
        document = canvas.Canvas(path, pagesize=letter)
        y = 740
        document.setFont("Helvetica-Bold", 18); document.drawString(54, y, "Shakfaz Store Report")
        y -= 32; document.setFont("Helvetica", 11)
        lines = [f"Period: {start:%Y-%m-%d} to {end:%Y-%m-%d}", f"Sales: {sales['count']} | NGN {sales['total']:,.2f}", f"Gross profit: NGN {sales['gross_profit']:,.2f}", f"Customer outstanding: NGN {self.customer_outstanding():,.2f}", f"Supplier debt: NGN {self.supplier_debt():,.2f}", f"Expenses: NGN {self.expenses(start, end):,.2f}", "", "Payments:"]
        lines += [f"  {key.title()}: NGN {value:,.2f}" for key, value in payments.items()]
        for line in lines:
            document.drawString(54, y, line); y -= 20
        document.save(); return path

    def close_day(self, business_date: date, authorized_by, notes: str = "") -> DailyClosure:
        existing = self.session.query(DailyClosure).filter(DailyClosure.closure_date == business_date).first()
        if existing and existing.status == ClosureStatus.CLOSED:
            raise ValueError("This business date is already closed")
        start = datetime.combine(business_date, datetime.min.time()); end = start + timedelta(days=1)
        sales = self.sales_summary(start, end); payments = self.payment_reconciliation(start, end)
        closure = existing or DailyClosure(closure_date=business_date)
        closure.sales_total = sales["total"]; closure.cash_total = payments["cash"]; closure.transfer_total = payments["transfer"]
        closure.pos_total = payments["pos"]; closure.credit_total = payments["credit"]; closure.expense_total = self.expenses(start, end)
        closure.status = ClosureStatus.CLOSED; closure.authorized_by = authorized_by; closure.notes = notes
        self.session.add(closure); self.session.commit(); return closure

    def closed_days(self):
        return self.session.query(DailyClosure).filter(
            DailyClosure.status == ClosureStatus.CLOSED
        ).order_by(DailyClosure.closure_date.desc()).limit(100).all()
