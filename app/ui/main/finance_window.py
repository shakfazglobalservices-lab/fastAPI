"""Supplier balances, expenses, and liabilities management."""

from decimal import Decimal

from PySide6.QtWidgets import QInputDialog, QMainWindow, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QHBoxLayout, QWidget

from app.database.connection import get_session
from app.database.models.financial import ExpenseCategory
from app.database.models.inventory import Supplier
from app.services.finance_service import FinanceService, money
from app.services.session_service import SessionService


class FinanceWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Financial Records")
        self.setMinimumSize(1000, 640)
        self.session = get_session()
        self.finance = FinanceService(self.session)
        self.context = SessionService.require_auth()
        self._setup_ui()
        self._load_all()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)

        supplier_page, supplier_layout = self._page()
        supplier_actions = QHBoxLayout()
        charge = QPushButton("Record Supplier Charge")
        charge.clicked.connect(self._record_charge)
        supplier_actions.addWidget(charge)
        payment = QPushButton("Record Supplier Payment")
        payment.clicked.connect(self._record_supplier_payment)
        supplier_actions.addWidget(payment)
        supplier_actions.addStretch()
        supplier_layout.addLayout(supplier_actions)
        self.suppliers_table = QTableWidget(0, 3)
        self.suppliers_table.setHorizontalHeaderLabels(["Supplier", "Outstanding", "Contact"])
        self.suppliers_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        supplier_layout.addWidget(self.suppliers_table)
        self.tabs.addTab(supplier_page, "Supplier balances")

        expense_page, expense_layout = self._page()
        add_category = QPushButton("Add Expense Category")
        add_category.clicked.connect(self._add_category)
        expense_layout.addWidget(add_category)
        add_expense = QPushButton("Record Expense")
        add_expense.clicked.connect(self._add_expense)
        expense_layout.addWidget(add_expense)
        approve_expense = QPushButton("Approve Selected Expense")
        approve_expense.clicked.connect(self._approve_expense)
        expense_layout.addWidget(approve_expense)
        self.expenses_table = QTableWidget(0, 6)
        self.expenses_table.setHorizontalHeaderLabels(["Date", "Category", "Description", "Amount", "Method", "Status"])
        self.expenses_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        expense_layout.addWidget(self.expenses_table)
        self.tabs.addTab(expense_page, "Expenses")

        liability_page, liability_layout = self._page()
        add_liability = QPushButton("Add Liability")
        add_liability.clicked.connect(self._add_liability)
        liability_layout.addWidget(add_liability)
        approve_liability = QPushButton("Approve Selected Liability")
        approve_liability.clicked.connect(self._approve_liability)
        liability_layout.addWidget(approve_liability)
        self.liabilities_table = QTableWidget(0, 5)
        self.liabilities_table.setHorizontalHeaderLabels(["Type", "Description", "Amount", "Balance", "Status"])
        self.liabilities_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        liability_layout.addWidget(self.liabilities_table)
        self.tabs.addTab(liability_page, "Liabilities")

    def _page(self):
        page = QWidget()
        return page, QVBoxLayout(page)

    def _load_all(self):
        suppliers = self.session.query(Supplier).filter(Supplier.is_active.is_(True)).order_by(Supplier.name.asc()).all()
        self.suppliers_table.setRowCount(0)
        for supplier in suppliers:
            row = self.suppliers_table.rowCount(); self.suppliers_table.insertRow(row)
            values = (supplier.name, f"NGN {self.finance.supplier_balance(supplier.id):,.2f}", supplier.phone or supplier.email or "")
            for col, value in enumerate(values): self.suppliers_table.setItem(row, col, QTableWidgetItem(str(value)))
            self.suppliers_table.item(row, 0).setData(32, str(supplier.id))
        self.suppliers_table.resizeColumnsToContents()
        expenses = self.finance.list_expenses(); self.expenses_table.setRowCount(0)
        for expense in expenses:
            row = self.expenses_table.rowCount(); self.expenses_table.insertRow(row)
            values = (expense.expense_date.strftime("%Y-%m-%d"), expense.category.name, expense.description, f"NGN {money(expense.amount):,.2f}", expense.payment_method, expense.status.value)
            for col, value in enumerate(values): self.expenses_table.setItem(row, col, QTableWidgetItem(str(value)))
        liabilities = self.finance.list_liabilities(); self.liabilities_table.setRowCount(0)
        for liability in liabilities:
            row = self.liabilities_table.rowCount(); self.liabilities_table.insertRow(row)
            values = (liability.liability_type, liability.description, f"NGN {money(liability.amount):,.2f}", f"NGN {money(liability.balance):,.2f}", liability.status.value)
            for col, value in enumerate(values): self.liabilities_table.setItem(row, col, QTableWidgetItem(str(value)))

    def _selected_supplier(self):
        row = self.suppliers_table.currentRow()
        if row < 0: return None
        return self.session.query(Supplier).filter(Supplier.id == self.suppliers_table.item(row, 0).data(32)).first()

    def _record_charge(self):
        supplier = self._selected_supplier()
        if supplier is None: return
        amount, accepted = QInputDialog.getDouble(self, "Supplier charge", "Amount (NGN):", 0, 0, 999999999, 2)
        if accepted:
            try: self.finance.record_supplier_charge(supplier.id, Decimal(str(amount)), self.context.user_id); self._load_all()
            except Exception as error: QMessageBox.warning(self, "Not saved", str(error))

    def _record_supplier_payment(self):
        supplier = self._selected_supplier()
        if supplier is None: return
        amount, accepted = QInputDialog.getDouble(self, "Supplier payment", "Amount (NGN):", 0, 0, 999999999, 2)
        if accepted:
            try: self.finance.record_supplier_payment(supplier.id, Decimal(str(amount)), self.context.user_id); self._load_all()
            except Exception as error: QMessageBox.warning(self, "Not saved", str(error))

    def _add_category(self):
        name, accepted = QInputDialog.getText(self, "Expense category", "Name:")
        if accepted:
            try: self.finance.create_expense_category(name); QMessageBox.information(self, "Saved", "Expense category created.")
            except Exception as error: QMessageBox.warning(self, "Not saved", str(error))

    def _add_expense(self):
        categories = self.session.query(ExpenseCategory).filter(ExpenseCategory.is_active.is_(True)).order_by(ExpenseCategory.name.asc()).all()
        if not categories:
            QMessageBox.information(self, "Expense category required", "Create an expense category first.")
            return
        choice, accepted = QInputDialog.getItem(self, "Expense", "Category:", [item.name for item in categories], 0, False)
        if not accepted: return
        description, accepted = QInputDialog.getText(self, "Expense", "Description:")
        if not accepted: return
        amount, accepted = QInputDialog.getDouble(self, "Expense", "Amount (NGN):", 0, 0, 999999999, 2)
        if accepted:
            try:
                self.finance.record_expense(categories[[item.name for item in categories].index(choice)].id, Decimal(str(amount)), description, self.context.user_id)
                self._load_all()
            except Exception as error: QMessageBox.warning(self, "Not saved", str(error))

    def _add_liability(self):
        liability_type, accepted = QInputDialog.getText(self, "Liability", "Type:")
        if not accepted: return
        description, accepted = QInputDialog.getText(self, "Liability", "Description:")
        if not accepted: return
        amount, accepted = QInputDialog.getDouble(self, "Liability", "Amount (NGN):", 0, 0, 999999999, 2)
        if accepted:
            try: self.finance.create_liability(liability_type, description, Decimal(str(amount)), self.context.user_id); self._load_all()
            except Exception as error: QMessageBox.warning(self, "Not saved", str(error))

    def _approve_expense(self):
        row = self.expenses_table.currentRow()
        if row < 0: return
        from app.database.models.financial import Expense
        expense = self.session.query(Expense).order_by(Expense.expense_date.desc()).limit(500).all()[row]
        try: self.finance.approve_expense(expense.id, self.context.user_id); self._load_all()
        except Exception as error: QMessageBox.warning(self, "Approval failed", str(error))

    def _approve_liability(self):
        row = self.liabilities_table.currentRow()
        if row < 0: return
        from app.database.models.financial import OtherLiability
        liability = self.session.query(OtherLiability).order_by(OtherLiability.due_date.asc()).limit(500).all()[row]
        try: self.finance.approve_liability(liability.id, self.context.user_id); self._load_all()
        except Exception as error: QMessageBox.warning(self, "Approval failed", str(error))

    def closeEvent(self, event):
        self.session.close(); super().closeEvent(event)
