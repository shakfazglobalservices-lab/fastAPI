"""Phase 5 financial records: ledgers, expenses, and liabilities."""

from datetime import datetime
from decimal import Decimal
import enum

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Index, Numeric, String, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship

from app.database.models.base import Base, GUID


class FinancialRecordStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    PAID = "paid"
    CANCELLED = "cancelled"


class ClosureStatus(str, enum.Enum):
    CLOSED = "closed"
    REOPENED = "reopened"


class CustomerLedgerEntry(Base):
    """Immutable customer balance movement; positive amounts increase debt."""

    __tablename__ = "customer_ledger_entries"

    customer_id = Column(GUID(), ForeignKey("customers.id"), nullable=False, index=True)
    transaction_type = Column(String(40), nullable=False)
    transaction_id = Column(GUID(), nullable=True, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    description = Column(String(255), nullable=False)
    transaction_date = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)

    customer = relationship("Customer")

    __table_args__ = (Index("idx_customer_ledger_date", "customer_id", "transaction_date"),)


class SupplierLedgerEntry(Base):
    """Supplier payable movement; positive amounts increase what is owed."""

    __tablename__ = "supplier_ledger_entries"

    supplier_id = Column(GUID(), ForeignKey("suppliers.id"), nullable=False, index=True)
    transaction_type = Column(String(40), nullable=False)
    transaction_id = Column(GUID(), nullable=True, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    description = Column(String(255), nullable=False)
    transaction_date = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)

    supplier = relationship("Supplier")

    __table_args__ = (Index("idx_supplier_ledger_date", "supplier_id", "transaction_date"),)


class ExpenseCategory(Base):
    __tablename__ = "expense_categories"

    name = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)


class Expense(Base):
    __tablename__ = "expenses"

    category_id = Column(GUID(), ForeignKey("expense_categories.id"), nullable=False, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    expense_date = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    description = Column(String(255), nullable=False)
    vendor = Column(String(150), nullable=True)
    payment_method = Column(String(30), nullable=False, default="cash")
    status = Column(SQLEnum(FinancialRecordStatus), default=FinancialRecordStatus.PENDING, nullable=False, index=True)
    approved_by = Column(GUID(), ForeignKey("users.id"), nullable=True)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)

    category = relationship("ExpenseCategory")


class OtherLiability(Base):
    __tablename__ = "other_liabilities"

    liability_type = Column(String(50), nullable=False)
    description = Column(String(255), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    balance = Column(Numeric(15, 2), nullable=False)
    due_date = Column(DateTime, nullable=True, index=True)
    status = Column(SQLEnum(FinancialRecordStatus), default=FinancialRecordStatus.PENDING, nullable=False, index=True)
    created_by = Column(GUID(), ForeignKey("users.id"), nullable=False)


class DailyClosure(Base):
    """Authorized end-of-day snapshot; one closure per business date."""

    __tablename__ = "daily_closures"

    closure_date = Column(Date, nullable=False, unique=True, index=True)
    sales_total = Column(Numeric(15, 2), nullable=False)
    cash_total = Column(Numeric(15, 2), nullable=False)
    transfer_total = Column(Numeric(15, 2), nullable=False)
    pos_total = Column(Numeric(15, 2), nullable=False)
    credit_total = Column(Numeric(15, 2), nullable=False)
    expense_total = Column(Numeric(15, 2), nullable=False)
    status = Column(SQLEnum(ClosureStatus), default=ClosureStatus.CLOSED, nullable=False)
    authorized_by = Column(GUID(), ForeignKey("users.id"), nullable=False)
    notes = Column(Text, nullable=True)
