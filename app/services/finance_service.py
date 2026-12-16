"""Phase 5 customer, supplier, expense, and liability services."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import RecordNotFound, ValidationError
from app.database.models.financial import (
    CustomerLedgerEntry, Expense, ExpenseCategory, FinancialRecordStatus,
    OtherLiability, SupplierLedgerEntry,
)
from app.database.models.inventory import Supplier
from app.database.models.sales import Customer
from app.services.sync_payload import queue_model


def money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(Decimal("0.01"))


class FinanceService:
    """Enforce Phase 5 financial rules and keep ledger balances auditable."""

    def __init__(self, session: Session):
        self.session = session

    def create_customer(self, name: str, created_by: UUID, **fields) -> Customer:
        if not name or not name.strip():
            raise ValidationError("Customer name is required")
        limit = money(fields.pop("credit_limit", 0))
        if limit < 0:
            raise ValidationError("Credit limit cannot be negative")
        customer = Customer(name=name.strip(), credit_limit=limit, credit_used=Decimal("0"), created_by=created_by, **fields)
        self.session.add(customer)
        self.session.commit()
        queue_model(self.session, "customer", customer)
        self.session.commit()
        return customer

    def update_customer(self, customer_id: UUID, **fields) -> Customer:
        customer = self.session.query(Customer).filter(Customer.id == customer_id).first()
        if customer is None:
            raise RecordNotFound(f"Customer not found: {customer_id}")
        if "name" in fields and not str(fields["name"]).strip():
            raise ValidationError("Customer name is required")
        if "credit_limit" in fields:
            fields["credit_limit"] = money(fields["credit_limit"])
            if fields["credit_limit"] < money(customer.credit_used):
                raise ValidationError("Credit limit cannot be lower than current outstanding balance")
        for key, value in fields.items():
            if hasattr(customer, key):
                setattr(customer, key, value.strip() if isinstance(value, str) and key == "name" else value)
        self.session.commit()
        queue_model(self.session, "customer", customer)
        self.session.commit()
        return customer

    def customer_balance(self, customer_id: UUID) -> Decimal:
        return money(sum((Decimal(str(row[0] or 0)) for row in self.session.query(CustomerLedgerEntry.amount).filter(
            CustomerLedgerEntry.customer_id == customer_id
        ).all()), Decimal("0")))

    def record_customer_payment(self, customer_id: UUID, amount: Decimal, created_by: UUID, description: str = "Customer payment") -> CustomerLedgerEntry:
        amount = money(amount)
        if amount <= 0:
            raise ValidationError("Payment amount must be greater than zero")
        customer = self.session.query(Customer).filter(Customer.id == customer_id).first()
        if customer is None:
            raise RecordNotFound(f"Customer not found: {customer_id}")
        balance = self.customer_balance(customer_id)
        if amount > balance:
            raise ValidationError("Payment cannot exceed the customer's outstanding balance")
        entry = CustomerLedgerEntry(customer_id=customer_id, transaction_type="payment", amount=-amount, description=description, created_by=created_by)
        self.session.add(entry)
        customer.credit_used = money(max(money(customer.credit_used) - amount, Decimal("0")))
        self.session.commit()
        return entry

    def customer_ledger(self, customer_id: UUID) -> List[CustomerLedgerEntry]:
        return self.session.query(CustomerLedgerEntry).filter(
            CustomerLedgerEntry.customer_id == customer_id
        ).order_by(CustomerLedgerEntry.transaction_date.desc()).all()

    def create_expense_category(self, name: str, description: Optional[str] = None) -> ExpenseCategory:
        if not name or not name.strip():
            raise ValidationError("Expense category name is required")
        category = ExpenseCategory(name=name.strip(), description=description)
        self.session.add(category)
        self.session.commit()
        queue_model(self.session, "expense_category", category)
        self.session.commit()
        return category

    def record_expense(self, category_id: UUID, amount: Decimal, description: str, created_by: UUID, vendor: Optional[str] = None, payment_method: str = "cash") -> Expense:
        amount = money(amount)
        if amount <= 0 or not description.strip():
            raise ValidationError("Expense amount and description are required")
        category = self.session.query(ExpenseCategory).filter(ExpenseCategory.id == category_id, ExpenseCategory.is_active.is_(True)).first()
        if category is None:
            raise RecordNotFound(f"Expense category not found: {category_id}")
        expense = Expense(category_id=category_id, amount=amount, description=description.strip(), vendor=vendor, payment_method=payment_method, status=FinancialRecordStatus.PAID, created_by=created_by)
        self.session.add(expense)
        self.session.commit()
        queue_model(self.session, "expense", expense)
        self.session.commit()
        return expense

    def create_liability(self, liability_type: str, description: str, amount: Decimal, created_by: UUID, due_date: Optional[datetime] = None) -> OtherLiability:
        amount = money(amount)
        if amount <= 0 or not liability_type.strip() or not description.strip():
            raise ValidationError("Liability type, description, and amount are required")
        liability = OtherLiability(liability_type=liability_type.strip(), description=description.strip(), amount=amount, balance=amount, due_date=due_date, created_by=created_by)
        self.session.add(liability)
        self.session.commit()
        queue_model(self.session, "liability", liability)
        self.session.commit()
        return liability

    def supplier_balance(self, supplier_id: UUID) -> Decimal:
        return money(sum((Decimal(str(row[0] or 0)) for row in self.session.query(SupplierLedgerEntry.amount).filter(
            SupplierLedgerEntry.supplier_id == supplier_id
        ).all()), Decimal("0")))

    def record_supplier_charge(self, supplier_id: UUID, amount: Decimal, created_by: UUID, transaction_id: Optional[UUID] = None, description: str = "Supplier charge") -> SupplierLedgerEntry:
        amount = money(amount)
        if amount <= 0:
            raise ValidationError("Supplier charge must be greater than zero")
        if self.session.query(Supplier).filter(Supplier.id == supplier_id).first() is None:
            raise RecordNotFound(f"Supplier not found: {supplier_id}")
        entry = SupplierLedgerEntry(supplier_id=supplier_id, transaction_type="charge", transaction_id=transaction_id, amount=amount, description=description, created_by=created_by)
        self.session.add(entry)
        self.session.commit()
        return entry

    def record_supplier_payment(self, supplier_id: UUID, amount: Decimal, created_by: UUID, description: str = "Supplier payment") -> SupplierLedgerEntry:
        amount = money(amount)
        balance = self.supplier_balance(supplier_id)
        if amount <= 0 or amount > balance:
            raise ValidationError("Payment must be positive and cannot exceed supplier balance")
        entry = SupplierLedgerEntry(supplier_id=supplier_id, transaction_type="payment", amount=-amount, description=description, created_by=created_by)
        self.session.add(entry)
        self.session.commit()
        return entry

    def supplier_ledger(self, supplier_id: UUID) -> List[SupplierLedgerEntry]:
        return self.session.query(SupplierLedgerEntry).filter(
            SupplierLedgerEntry.supplier_id == supplier_id
        ).order_by(SupplierLedgerEntry.transaction_date.desc()).all()

    def list_expenses(self) -> List[Expense]:
        return self.session.query(Expense).order_by(Expense.expense_date.desc()).limit(500).all()

    def list_liabilities(self) -> List[OtherLiability]:
        return self.session.query(OtherLiability).order_by(OtherLiability.due_date.asc()).limit(500).all()

    def approve_expense(self, expense_id: UUID, approved_by: UUID) -> Expense:
        expense = self.session.query(Expense).filter(Expense.id == expense_id).first()
        if expense is None:
            raise RecordNotFound(f"Expense not found: {expense_id}")
        if expense.status != FinancialRecordStatus.PENDING:
            raise ValidationError("Only pending expenses can be approved")
        expense.status = FinancialRecordStatus.APPROVED
        expense.approved_by = approved_by
        self.session.commit()
        return expense

    def approve_liability(self, liability_id: UUID, approved_by: UUID) -> OtherLiability:
        liability = self.session.query(OtherLiability).filter(OtherLiability.id == liability_id).first()
        if liability is None:
            raise RecordNotFound(f"Liability not found: {liability_id}")
        if liability.status != FinancialRecordStatus.PENDING:
            raise ValidationError("Only pending liabilities can be approved")
        liability.status = FinancialRecordStatus.APPROVED
        self.session.commit()
        return liability

    def settle_liability(self, liability_id: UUID, amount: Decimal, approved_by: UUID) -> OtherLiability:
        liability = self.approve_liability(liability_id, approved_by) if self.session.query(OtherLiability).filter(OtherLiability.id == liability_id, OtherLiability.status == FinancialRecordStatus.PENDING).first() else self.session.query(OtherLiability).filter(OtherLiability.id == liability_id).first()
        if liability is None:
            raise RecordNotFound(f"Liability not found: {liability_id}")
        amount = money(amount)
        if amount <= 0 or amount > money(liability.balance) or liability.status == FinancialRecordStatus.CANCELLED:
            raise ValidationError("Invalid liability settlement amount")
        liability.balance = money(liability.balance - amount)
        if liability.balance == 0:
            liability.status = FinancialRecordStatus.PAID
        self.session.commit()
        return liability
