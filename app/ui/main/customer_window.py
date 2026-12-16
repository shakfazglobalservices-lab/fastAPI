"""Customer management and outstanding-balance screen."""

from decimal import Decimal

from PySide6.QtWidgets import QInputDialog, QMainWindow, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QHBoxLayout, QWidget

from app.database.connection import get_session
from app.database.models.sales import Customer
from app.services.finance_service import FinanceService, money
from app.services.session_service import SessionService


class CustomerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Customers")
        self.setMinimumSize(900, 580)
        self.session = get_session()
        self.finance = FinanceService(self.session)
        self.context = SessionService.require_auth()
        self._setup_ui()
        self._load_customers()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        actions = QHBoxLayout()
        add = QPushButton("Add Customer")
        add.clicked.connect(self._add_customer)
        actions.addWidget(add)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self._load_customers)
        actions.addWidget(refresh)
        ledger = QPushButton("View Ledger")
        ledger.clicked.connect(self._view_ledger)
        actions.addWidget(ledger)
        actions.addStretch()
        layout.addLayout(actions)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Name", "Phone", "Email", "Credit limit", "Outstanding", "Status"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)

    def _load_customers(self):
        customers = self.session.query(Customer).filter(Customer.is_active.is_(True)).order_by(Customer.name.asc()).all()
        self.table.setRowCount(0)
        for customer in customers:
            row = self.table.rowCount()
            self.table.insertRow(row)
            balance = self.finance.customer_balance(customer.id)
            values = (customer.name, customer.phone or "", customer.email or "", f"NGN {money(customer.credit_limit):,.2f}", f"NGN {balance:,.2f}", "Within limit" if balance <= money(customer.credit_limit) else "Over limit")
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(str(value)))
            self.table.item(row, 0).setData(32, str(customer.id))
        self.table.resizeColumnsToContents()

    def _selected_customer(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        return self.session.query(Customer).filter(Customer.id == self.table.item(row, 0).data(32)).first()

    def _add_customer(self):
        name, accepted = QInputDialog.getText(self, "New customer", "Customer name:")
        if not accepted or not name.strip():
            return
        phone, accepted = QInputDialog.getText(self, "New customer", "Phone (optional):")
        if not accepted:
            return
        limit, accepted = QInputDialog.getDouble(self, "New customer", "Credit limit (NGN):", 0, 0, 999999999, 2)
        if not accepted:
            return
        try:
            self.finance.create_customer(name, self.context.user_id, phone=phone.strip() or None, credit_limit=Decimal(str(limit)))
            self._load_customers()
        except Exception as error:
            QMessageBox.warning(self, "Customer not saved", str(error))

    def _view_ledger(self):
        customer = self._selected_customer()
        if customer is None:
            QMessageBox.information(self, "Select a customer", "Select a customer first.")
            return
        entries = self.finance.customer_ledger(customer.id)
        message = "\n".join(f"{entry.transaction_date:%Y-%m-%d %H:%M}  {entry.transaction_type}: NGN {entry.amount:,.2f}" for entry in entries) or "No ledger entries."
        QMessageBox.information(self, f"Ledger - {customer.name}", message)

    def closeEvent(self, event):
        self.session.close()
        super().closeEvent(event)
