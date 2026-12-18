"""Customer management and outstanding-balance screen.

Styled to match Sales History / Inventory: page header, summary cards,
a single table panel with search, status badges and a ledger dialog.
"""

from decimal import Decimal

from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QSizePolicy, QStackedWidget, QTableWidget,
    QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from app.database.connection import get_session
from app.database.models.sales import Customer
from app.services.finance_service import FinanceService, money
from app.services.session_service import SessionService
from app.ui.components.cards import add_soft_shadow
from app.ui.main.sales_history_window import (
    HISTORY_QSS, SalesHistoryWindow, _combo_arrow_path,
)

CUSTOMER_QSS = """
QLineEdit#searchBox {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 0px 14px; min-height: 44px; font-size: 15px; color: #0B1534;
}
QLineEdit#searchBox:hover { border: 1px solid #9FB3D9; }
QLineEdit#searchBox:focus { border: 2px solid #2563EB; }

QFrame#statCard { background-color: #FFFFFF; border: 1px solid #E1E8F5; border-radius: 18px; }
QLabel#statCaption { font-size: 12px; font-weight: 700; color: #6B7A99; letter-spacing: 0.8px; }
QLabel#statValue { font-size: 26px; font-weight: 800; color: #0B1534; }
QLabel#statDetail { font-size: 13px; color: #8190AD; }

QLabel#sectionTitle { font-size: 18px; font-weight: 700; color: #0B1534; }
QLabel#sectionSub { font-size: 13px; color: #6B7A99; }
QLabel#countPill {
    background-color: #EEF3FC; color: #43557A; border-radius: 14px;
    padding: 5px 14px; font-size: 12px; font-weight: 700;
}
QFrame#divider { background-color: #EDF1F8; border: none; max-height: 1px; min-height: 1px; }
QLabel#emptyTitle { font-size: 16px; font-weight: 700; color: #1F2A44; }
QLabel#emptyText { font-size: 13px; color: #6B7A99; }
QDialog { background-color: #F4F7FD; }
"""

OK_COLOR = "#0A8F77"
BAD_COLOR = "#BE123C"


def _label(text: str, name: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName(name)
    return label


def _button(text: str, name: str) -> QPushButton:
    button = QPushButton(text)
    button.setObjectName(name)
    button.setCursor(Qt.PointingHandCursor)
    return button


def _icon_badge(glyph: str, color: str, tint: str, size: int = 48) -> QLabel:
    badge = QLabel(glyph)
    badge.setFixedSize(size, size)
    badge.setAlignment(Qt.AlignCenter)
    badge.setStyleSheet(
        f"background:{tint}; color:{color}; border:none; "
        f"border-radius:{size // 2}px; font-size:{int(size * 0.42)}px; font-weight:700;"
    )
    return badge


def _qss() -> str:
    return HISTORY_QSS.replace("__ARROW__", _combo_arrow_path()) + CUSTOMER_QSS


class LedgerDialog(QDialog):
    """Read-only customer ledger in the shared table style."""

    def __init__(self, customer_name: str, entries, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Ledger - {customer_name}")
        self.setMinimumSize(640, 460)
        self.setStyleSheet(_qss())

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)
        layout.addWidget(_label(customer_name, "pageTitle"))
        layout.addWidget(_label("Customer ledger - all recorded transactions", "pageSubtitle"))

        panel = SalesHistoryWindow._make_panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 18)

        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels(["DATE", "TYPE", "AMOUNT"])
        SalesHistoryWindow._style_table(table, {0: 190, 2: 170}, 1, right_cols={2})
        cell = SalesHistoryWindow._cell
        entries = list(entries)
        table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            kind = getattr(entry.transaction_type, "value", entry.transaction_type)
            table.setItem(row, 0, cell(f"{entry.transaction_date:%Y-%m-%d %H:%M}"))
            table.setItem(row, 1, cell(str(kind).replace("_", " ").title()))
            table.setItem(row, 2, cell(f"NGN {entry.amount:,.2f}", right=True))

        if entries:
            panel_layout.addWidget(table)
        else:
            empty = _label("No ledger entries yet", "emptyTitle")
            empty.setAlignment(Qt.AlignCenter)
            panel_layout.addWidget(empty, 1)
        layout.addWidget(panel, 1)

        close = _button("Close", "btnOutline")
        close.clicked.connect(self.accept)
        bar = QHBoxLayout()
        bar.addStretch()
        bar.addWidget(close)
        layout.addLayout(bar)


class CustomerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Customers")
        self.setMinimumSize(980, 620)
        self.session = get_session()
        self.finance = FinanceService(self.session)
        self.context = SessionService.require_auth()
        self._setup_ui()
        self._load_customers()

    # ------------------------------------------------------------------ UI --

    def _stat_card(self, caption, value_label, detail, glyph, color, tint) -> QFrame:
        card = QFrame()
        card.setObjectName("statCard")
        card.setFixedHeight(118)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        add_soft_shadow(card, 22, 5, 26)
        row = QHBoxLayout(card)
        row.setContentsMargins(22, 16, 22, 16)
        row.setSpacing(12)
        col = QVBoxLayout()
        col.setSpacing(4)
        col.addWidget(_label(caption, "statCaption"))
        col.addStretch()
        col.addWidget(value_label, 0, Qt.AlignLeft)
        col.addWidget(_label(detail, "statDetail"))
        row.addLayout(col, 1)
        row.addWidget(_icon_badge(glyph, color, tint), 0, Qt.AlignTop)
        return card

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        central.setStyleSheet(_qss())

        root = QVBoxLayout(central)
        root.setContentsMargins(12, 4, 12, 16)
        root.setSpacing(18)

        # ---- Header ----
        header = QHBoxLayout()
        header.setSpacing(12)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(_label("Customers", "pageTitle"))
        titles.addWidget(_label("Manage customer accounts, credit limits and outstanding balances", "pageSubtitle"))
        header.addLayout(titles)
        header.addStretch()
        refresh = _button("Refresh", "btnOutline")
        refresh.clicked.connect(self._load_customers)
        header.addWidget(refresh, 0, Qt.AlignVCenter)
        add = _button("+  Add customer", "btnPrimary")
        add.clicked.connect(self._add_customer)
        header.addWidget(add, 0, Qt.AlignVCenter)
        root.addLayout(header)

        # ---- Summary cards ----
        self.total_label = _label("0", "statValue")
        self.outstanding_label = _label("NGN 0.00", "statValue")
        self.over_label = _label("0", "statValue")
        stats = QHBoxLayout()
        stats.setSpacing(18)
        stats.addWidget(self._stat_card("CUSTOMERS", self.total_label, "Active accounts", "◉", "#1479F5", "#E6F0FE"))
        stats.addWidget(self._stat_card("TOTAL OUTSTANDING", self.outstanding_label, "Owed across all customers", "₦", "#0A8F77", "#E3F7F2"))
        stats.addWidget(self._stat_card("OVER LIMIT", self.over_label, "Customers above their credit limit", "!", "#BE123C", "#FFF1F2"))
        root.addLayout(stats)

        # ---- Table panel ----
        panel = SalesHistoryWindow._make_panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(24, 20, 24, 20)
        panel_layout.setSpacing(12)

        head = QHBoxLayout()
        head.setSpacing(12)
        head_titles = QVBoxLayout()
        head_titles.setSpacing(2)
        head_titles.addWidget(_label("Customer accounts", "sectionTitle"))
        head_titles.addWidget(_label("Select a customer to view their ledger", "sectionSub"))
        head.addLayout(head_titles)
        head.addStretch()
        self.search = QLineEdit()
        self.search.setObjectName("searchBox")
        self.search.setPlaceholderText("Search name, phone or email")
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(300)
        self.search.textChanged.connect(self._apply_filter)
        head.addWidget(self.search, 0, Qt.AlignVCenter)
        self.count_pill = _label("0 customers", "countPill")
        head.addWidget(self.count_pill, 0, Qt.AlignVCenter)
        panel_layout.addLayout(head)

        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFrameShape(QFrame.NoFrame)
        panel_layout.addWidget(divider)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["NAME", "PHONE", "EMAIL", "CREDIT LIMIT", "OUTSTANDING", "STATUS"])
        SalesHistoryWindow._style_table(
            self.table, {1: 160, 3: 170, 4: 170, 5: 140}, 0, right_cols={3, 4}
        )
        self.table.itemDoubleClicked.connect(lambda _item: self._view_ledger())

        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.setAlignment(Qt.AlignCenter)
        empty_layout.setSpacing(6)
        empty_layout.addWidget(_icon_badge("◉", "#1479F5", "#E6F0FE", 60), 0, Qt.AlignHCenter)
        empty_layout.addSpacing(6)
        self.empty_title = _label("No customers yet", "emptyTitle")
        self.empty_text = _label("Add your first customer to start tracking credit and balances.", "emptyText")
        empty_layout.addWidget(self.empty_title, 0, Qt.AlignHCenter)
        empty_layout.addWidget(self.empty_text, 0, Qt.AlignHCenter)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.table)  # 0
        self.stack.addWidget(empty)       # 1
        self.stack.setMinimumHeight(220)
        panel_layout.addWidget(self.stack, 1)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        hint = _label("Double-click a customer to open their ledger", "hint")
        actions.addWidget(hint)
        actions.addStretch()
        ledger = _button("View ledger", "btnPrimary")
        ledger.clicked.connect(self._view_ledger)
        actions.addWidget(ledger)
        panel_layout.addLayout(actions)

        root.addWidget(panel, 1)

    # ---------------------------------------------------------------- data --

    def _load_customers(self):
        customers = (
            self.session.query(Customer)
            .filter(Customer.is_active.is_(True))
            .order_by(Customer.name.asc())
            .all()
        )
        self.table.setRowCount(0)
        cell = SalesHistoryWindow._cell
        total_outstanding = Decimal("0")
        over_count = 0

        for customer in customers:
            row = self.table.rowCount()
            self.table.insertRow(row)
            balance = self.finance.customer_balance(customer.id)
            limit = money(customer.credit_limit)
            over = balance > limit
            total_outstanding += balance
            over_count += 1 if over else 0

            values = (
                customer.name,
                customer.phone or "",
                customer.email or "",
                f"NGN {limit:,.2f}",
                f"NGN {balance:,.2f}",
                "Over limit" if over else "Within limit",
            )
            for column, value in enumerate(values):
                item = cell(value, right=(column in (3, 4)))
                if column == 4 and over:
                    item.setForeground(QColor(BAD_COLOR))
                if column == 5:
                    item.setForeground(QColor(BAD_COLOR if over else OK_COLOR))
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                self.table.setItem(row, column, item)
            self.table.item(row, 0).setData(32, str(customer.id))

        self.total_label.setText(str(len(customers)))
        self.outstanding_label.setText(f"NGN {total_outstanding:,.2f}")
        self.over_label.setText(str(over_count))
        self._apply_filter()

    def _apply_filter(self):
        needle = self.search.text().strip().lower() if hasattr(self, "search") else ""
        visible = 0
        for row in range(self.table.rowCount()):
            haystack = " ".join(
                (self.table.item(row, col).text() if self.table.item(row, col) else "")
                for col in (0, 1, 2)
            ).lower()
            match = needle in haystack
            self.table.setRowHidden(row, not match)
            visible += 1 if match else 0

        total = self.table.rowCount()
        self.count_pill.setText(f"{visible} customer{'s' if visible != 1 else ''}")
        if visible:
            self.stack.setCurrentIndex(0)
        else:
            searching = bool(needle) and total > 0
            self.empty_title.setText("No matching customers" if searching else "No customers yet")
            self.empty_text.setText(
                "Try a different name, phone number or email."
                if searching else "Add your first customer to start tracking credit and balances."
            )
            self.stack.setCurrentIndex(1)

    def _selected_customer(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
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
            self.finance.create_customer(
                name, self.context.user_id,
                phone=phone.strip() or None, credit_limit=Decimal(str(limit)),
            )
            self._load_customers()
        except Exception as error:
            QMessageBox.warning(self, "Customer not saved", str(error))

    def _view_ledger(self):
        customer = self._selected_customer()
        if customer is None:
            QMessageBox.information(self, "Select a customer", "Select a customer first.")
            return
        entries = self.finance.customer_ledger(customer.id)
        LedgerDialog(customer.name, entries, self).exec()

    def closeEvent(self, event):
        self.session.close()
        super().closeEvent(event)