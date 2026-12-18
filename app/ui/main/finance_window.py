"""Supplier balances, expenses, and liabilities management.

Styled to match the Sales History, Products and Orders pages.
"""

from decimal import Decimal

from PySide6.QtWidgets import (
    QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
    QMainWindow, QMessageBox, QPushButton, QTabWidget, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from app.database.connection import get_session
from app.database.models.financial import Expense, ExpenseCategory, OtherLiability
from app.database.models.inventory import Supplier
from app.services.finance_service import FinanceService, money
from app.services.session_service import SessionService
from app.ui.components.cards import add_soft_shadow
from app.ui.main.sales_history_window import HISTORY_QSS, STATUS_COLORS, _combo_arrow_path

# Only what Sales History's stylesheet does not already provide.
FINANCE_QSS = """
QTabWidget::pane { border: none; background: transparent; }
QTabBar { qproperty-drawBase: 0; background: transparent; }
QTabBar::tab {
    background: transparent; color: #43557A; padding: 10px 22px; margin-right: 6px;
    font-size: 15px; font-weight: 600; border: none; border-bottom: 3px solid transparent;
}
QTabBar::tab:hover:!selected { color: #0B1534; }
QTabBar::tab:selected { color: #1D4ED8; border-bottom: 3px solid #2563EB; }
"""

FINANCE_STATUS_COLORS = {
    **STATUS_COLORS,
    "approved": "#0A8F77", "paid": "#0A8F77", "settled": "#0A8F77", "active": "#0A8F77",
    "pending": "#B45309", "partial": "#B45309", "open": "#B45309",
    "rejected": "#BE123C", "overdue": "#BE123C",
}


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

    # ------------------------------------------------------------ helpers --

    @staticmethod
    def _button(text: str, object_name: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(object_name)
        button.setCursor(Qt.PointingHandCursor)
        return button

    @staticmethod
    def _label(text: str, object_name: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName(object_name)
        return label

    @staticmethod
    def _cell(text, right: bool = False, status: bool = False) -> QTableWidgetItem:
        item = QTableWidgetItem(str(text))
        align = Qt.AlignRight if right else Qt.AlignLeft
        item.setTextAlignment(int(align | Qt.AlignVCenter))
        if status:
            item.setForeground(QColor(FINANCE_STATUS_COLORS.get(str(text).lower(), "#43557A")))
            font = item.font()
            font.setBold(True)
            item.setFont(font)
        return item

    @staticmethod
    def _make_table(headers, fixed_widths: dict, stretch_col: int, right_cols) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setObjectName("historyTable")
        table.setHorizontalHeaderLabels([h.upper() for h in headers])
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setTextElideMode(Qt.ElideRight)
        table.setFrameShape(QFrame.NoFrame)
        table.setFocusPolicy(Qt.NoFocus)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(48)
        header = table.horizontalHeader()
        header.setHighlightSections(False)
        header.setSectionResizeMode(stretch_col, QHeaderView.Stretch)
        for column, width in fixed_widths.items():
            header.setSectionResizeMode(column, QHeaderView.Fixed)
            table.setColumnWidth(column, width)
        for column in range(table.columnCount()):
            header_item = table.horizontalHeaderItem(column)
            if header_item is not None:
                align = Qt.AlignRight if column in right_cols else Qt.AlignLeft
                header_item.setTextAlignment(int(align | Qt.AlignVCenter))
        return table

    def _build_tab(self, table: QTableWidget, buttons, hint: str):
        """White panel with an action bar, the table and a footer line.

        Returns (page, info_label). `buttons` is a list of (text, object_name, slot).
        """
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 14, 0, 0)
        panel = QFrame()
        panel.setObjectName("panel")
        add_soft_shadow(panel, 22, 5, 26)
        page_layout.addWidget(panel)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 16, 18, 18)
        layout.setSpacing(14)

        bar = QHBoxLayout()
        bar.setSpacing(12)
        bar.addWidget(self._label(hint, "hint"))
        bar.addStretch()
        for text, object_name, slot in buttons:
            button = self._button(text, object_name)
            button.clicked.connect(slot)
            bar.addWidget(button)
        layout.addLayout(bar)

        layout.addWidget(table, 1)
        info = self._label("", "syncStatus")
        layout.addWidget(info)
        return page, info

    # ------------------------------------------------------------------ UI --

    def _setup_ui(self) -> None:
        central = QWidget()
        central.setStyleSheet(HISTORY_QSS.replace("__ARROW__", _combo_arrow_path()) + FINANCE_QSS)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 4, 12, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(self._label("Financial Records", "pageTitle"))
        title_box.addWidget(self._label("Track supplier balances, expenses and other liabilities", "pageSubtitle"))
        header.addLayout(title_box)
        header.addStretch()
        self.summary_chip = self._label("Suppliers owed: NGN 0.00", "chip")
        header.addWidget(self.summary_chip)
        refresh = self._button("Refresh", "btnOutline")
        refresh.clicked.connect(self._load_all)
        header.addWidget(refresh)
        root.addLayout(header)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        # ---- Supplier balances ----
        self.suppliers_table = self._make_table(
            ["Supplier", "Outstanding", "Contact"], {1: 220, 2: 280}, 0, right_cols={1}
        )
        page, self.suppliers_info = self._build_tab(
            self.suppliers_table,
            [
                ("Record Supplier Charge", "btnOutline", self._record_charge),
                ("Record Supplier Payment", "btnPrimary", self._record_supplier_payment),
            ],
            "Select a supplier, then record a charge or payment",
        )
        self.tabs.addTab(page, "Supplier balances")

        # ---- Expenses ----
        self.expenses_table = self._make_table(
            ["Date", "Category", "Description", "Amount", "Method", "Status"],
            {0: 120, 1: 180, 3: 170, 4: 130, 5: 130}, 2, right_cols={3},
        )
        page, self.expenses_info = self._build_tab(
            self.expenses_table,
            [
                ("Add Category", "btnOutline", self._add_category),
                ("Record Expense", "btnPrimary", self._add_expense),
                ("Approve Selected", "btnSuccess", self._approve_expense),
            ],
            "Record business expenses and approve them",
        )
        self.tabs.addTab(page, "Expenses")

        # ---- Liabilities ----
        self.liabilities_table = self._make_table(
            ["Type", "Description", "Amount", "Balance", "Status"],
            {0: 180, 2: 170, 3: 170, 4: 130}, 1, right_cols={2, 3},
        )
        page, self.liabilities_info = self._build_tab(
            self.liabilities_table,
            [
                ("Add Liability", "btnPrimary", self._add_liability),
                ("Approve Selected", "btnSuccess", self._approve_liability),
            ],
            "Loans, deposits and other amounts the business owes",
        )
        self.tabs.addTab(page, "Liabilities")

    # ---------------------------------------------------------------- data --

    def _load_all(self) -> None:
        self.session.expire_all()
        self._load_suppliers()
        self._load_expenses()
        self._load_liabilities()

    def _load_suppliers(self) -> None:
        suppliers = (
            self.session.query(Supplier).filter(Supplier.is_active.is_(True))
            .order_by(Supplier.name.asc()).all()
        )
        self.suppliers_table.setRowCount(len(suppliers))
        owed = Decimal("0")
        for row, supplier in enumerate(suppliers):
            balance = self.finance.supplier_balance(supplier.id)
            owed += Decimal(str(balance or 0))
            self.suppliers_table.setItem(row, 0, self._cell(supplier.name))
            self.suppliers_table.setItem(row, 1, self._cell(f"NGN {balance:,.2f}", right=True))
            self.suppliers_table.setItem(row, 2, self._cell(supplier.phone or supplier.email or "—"))
            self.suppliers_table.item(row, 0).setData(32, str(supplier.id))
        self.summary_chip.setText(f"Suppliers owed: NGN {owed:,.2f}")
        self.suppliers_info.setText(
            f"{len(suppliers)} active supplier(s)" if suppliers else "No active suppliers"
        )

    def _load_expenses(self) -> None:
        expenses = self.finance.list_expenses()
        self.expenses_table.setRowCount(len(expenses))
        for row, expense in enumerate(expenses):
            values = (
                expense.expense_date.strftime("%Y-%m-%d"),
                expense.category.name if expense.category else "—",
                expense.description,
                f"NGN {money(expense.amount):,.2f}",
                str(expense.payment_method or "").title(),
                expense.status.value.title(),
            )
            for col, value in enumerate(values):
                self.expenses_table.setItem(
                    row, col, self._cell(value, right=(col == 3), status=(col == 5))
                )
            # Keep the real record id on the row so approvals never hit the wrong expense.
            self.expenses_table.item(row, 0).setData(32, str(expense.id))
        self.expenses_info.setText(
            f"{len(expenses)} expense(s)" if expenses else "No expenses recorded yet"
        )

    def _load_liabilities(self) -> None:
        liabilities = self.finance.list_liabilities()
        self.liabilities_table.setRowCount(len(liabilities))
        for row, liability in enumerate(liabilities):
            values = (
                liability.liability_type,
                liability.description,
                f"NGN {money(liability.amount):,.2f}",
                f"NGN {money(liability.balance):,.2f}",
                liability.status.value.title(),
            )
            for col, value in enumerate(values):
                self.liabilities_table.setItem(
                    row, col, self._cell(value, right=(col in (2, 3)), status=(col == 4))
                )
            self.liabilities_table.item(row, 0).setData(32, str(liability.id))
        self.liabilities_info.setText(
            f"{len(liabilities)} liabilit{'y' if len(liabilities) == 1 else 'ies'}"
            if liabilities else "No liabilities recorded yet"
        )

    # ------------------------------------------------------------ selection --

    def _selected_supplier(self):
        row = self.suppliers_table.currentRow()
        if row < 0 or self.suppliers_table.item(row, 0) is None:
            QMessageBox.information(self, "Select a supplier", "Select a supplier first.")
            return None
        return self.session.query(Supplier).filter(
            Supplier.id == self.suppliers_table.item(row, 0).data(32)
        ).first()

    def _ask_amount(self, title: str):
        amount, accepted = QInputDialog.getDouble(self, title, "Amount (NGN):", 0, 0, 999999999, 2)
        if not accepted:
            return None
        if amount <= 0:
            QMessageBox.information(self, "Amount required", "Enter an amount greater than zero.")
            return None
        return Decimal(str(amount))

    # -------------------------------------------------------------- actions --

    def _record_charge(self) -> None:
        supplier = self._selected_supplier()
        if supplier is None:
            return
        amount = self._ask_amount("Supplier charge")
        if amount is None:
            return
        try:
            self.finance.record_supplier_charge(supplier.id, amount, self.context.user_id)
            self._load_all()
        except Exception as error:
            QMessageBox.warning(self, "Not saved", str(error))

    def _record_supplier_payment(self) -> None:
        supplier = self._selected_supplier()
        if supplier is None:
            return
        amount = self._ask_amount("Supplier payment")
        if amount is None:
            return
        try:
            self.finance.record_supplier_payment(supplier.id, amount, self.context.user_id)
            self._load_all()
        except Exception as error:
            QMessageBox.warning(self, "Not saved", str(error))

    def _add_category(self) -> None:
        name, accepted = QInputDialog.getText(self, "Expense category", "Name:")
        if not accepted or not name.strip():
            return
        try:
            self.finance.create_expense_category(name.strip())
            QMessageBox.information(self, "Saved", "Expense category created.")
        except Exception as error:
            QMessageBox.warning(self, "Not saved", str(error))

    def _add_expense(self) -> None:
        categories = (
            self.session.query(ExpenseCategory).filter(ExpenseCategory.is_active.is_(True))
            .order_by(ExpenseCategory.name.asc()).all()
        )
        if not categories:
            QMessageBox.information(self, "Expense category required", "Create an expense category first.")
            return
        names = [item.name for item in categories]
        choice, accepted = QInputDialog.getItem(self, "Expense", "Category:", names, 0, False)
        if not accepted:
            return
        description, accepted = QInputDialog.getText(self, "Expense", "Description:")
        if not accepted:
            return
        amount = self._ask_amount("Expense")
        if amount is None:
            return
        try:
            self.finance.record_expense(
                categories[names.index(choice)].id, amount, description, self.context.user_id
            )
            self._load_all()
        except Exception as error:
            QMessageBox.warning(self, "Not saved", str(error))

    def _add_liability(self) -> None:
        liability_type, accepted = QInputDialog.getText(self, "Liability", "Type:")
        if not accepted:
            return
        description, accepted = QInputDialog.getText(self, "Liability", "Description:")
        if not accepted:
            return
        amount = self._ask_amount("Liability")
        if amount is None:
            return
        try:
            self.finance.create_liability(liability_type, description, amount, self.context.user_id)
            self._load_all()
        except Exception as error:
            QMessageBox.warning(self, "Not saved", str(error))

    def _approve_expense(self) -> None:
        row = self.expenses_table.currentRow()
        if row < 0 or self.expenses_table.item(row, 0) is None:
            QMessageBox.information(self, "Select an expense", "Select an expense to approve.")
            return
        expense = self.session.query(Expense).filter(
            Expense.id == self.expenses_table.item(row, 0).data(32)
        ).first()
        if expense is None:
            return
        answer = QMessageBox.question(
            self, "Approve expense",
            f"Approve '{expense.description}' for NGN {money(expense.amount):,.2f}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.finance.approve_expense(expense.id, self.context.user_id)
            self._load_all()
        except Exception as error:
            QMessageBox.warning(self, "Approval failed", str(error))

    def _approve_liability(self) -> None:
        row = self.liabilities_table.currentRow()
        if row < 0 or self.liabilities_table.item(row, 0) is None:
            QMessageBox.information(self, "Select a liability", "Select a liability to approve.")
            return
        liability = self.session.query(OtherLiability).filter(
            OtherLiability.id == self.liabilities_table.item(row, 0).data(32)
        ).first()
        if liability is None:
            return
        answer = QMessageBox.question(
            self, "Approve liability",
            f"Approve '{liability.description}' for NGN {money(liability.amount):,.2f}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.finance.approve_liability(liability.id, self.context.user_id)
            self._load_all()
        except Exception as error:
            QMessageBox.warning(self, "Approval failed", str(error))

    def closeEvent(self, event) -> None:
        self.session.close()
        super().closeEvent(event)