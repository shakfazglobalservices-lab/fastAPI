"""Administrator sales-order workspace.

Orders are read from the local database on every refresh.  This is deliberate:
the sync service applies remote cashier operations to the same local database,
so the owner sees the persisted, auditable record rather than a UI cache.

Styled to match the Sales History and Products pages.
"""

import csv
from datetime import datetime, timedelta
from decimal import Decimal

from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QStackedWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from app.database.connection import get_session
from app.database.models.auth import User
from app.database.models.sales import SalesOrder, SalesOrderStatus
from app.services.sales_service import money
from app.ui.components.cards import add_soft_shadow
from app.ui.main.sales_history_window import HISTORY_QSS, STATUS_COLORS, _combo_arrow_path

# Only what Sales History's stylesheet does not already provide.
ORDERS_QSS = """
QLineEdit#searchInput {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 0px 14px; min-height: 44px; font-size: 15px; color: #0B1534;
}
QLineEdit#searchInput:hover { border: 1px solid #9FB3D9; }
QLineEdit#searchInput:focus { border: 2px solid #2563EB; }
"""


class OrdersWindow(QMainWindow):
    """Read-only admin view of sales submitted by all salespeople."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Orders")
        self.setMinimumSize(1100, 680)
        self.session = get_session()
        self._orders = []
        self._users_by_id = {}
        self._setup_ui()
        self._load_orders()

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
    def _cell(text, right: bool = False) -> QTableWidgetItem:
        item = QTableWidgetItem(str(text))
        align = Qt.AlignRight if right else Qt.AlignLeft
        item.setTextAlignment(int(align | Qt.AlignVCenter))
        return item

    @staticmethod
    def _make_panel() -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        add_soft_shadow(panel, 22, 5, 26)
        return panel

    @staticmethod
    def _style_table(table: QTableWidget, fixed_widths: dict, stretch_col: int, right_cols) -> None:
        table.setObjectName("historyTable")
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

    # ------------------------------------------------------------------ UI --

    def _setup_ui(self) -> None:
        central = QWidget()
        central.setStyleSheet(HISTORY_QSS.replace("__ARROW__", _combo_arrow_path()) + ORDERS_QSS)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 4, 12, 16)
        self.pages = QStackedWidget()
        root.addWidget(self.pages)

        # ---------------------------------------------------- List page ----
        list_page = QWidget()
        self.pages.addWidget(list_page)
        layout = QVBoxLayout(list_page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(self._label("Orders", "pageTitle"))
        title_box.addWidget(self._label(
            "Sales received from POS terminals and synchronized into the local database",
            "pageSubtitle",
        ))
        header.addLayout(title_box)
        header.addStretch()
        self.summary = self._label("0 order(s)", "chip")
        header.addWidget(self.summary)
        refresh = self._button("Refresh", "btnOutline")
        refresh.setToolTip("Reload orders from the local database")
        refresh.clicked.connect(self._load_orders)
        header.addWidget(refresh)
        export = self._button("Export CSV", "btnOutline")
        export.setToolTip("Export an order report")
        export.clicked.connect(self._export_report)
        header.addWidget(export)
        layout.addLayout(header)

        panel = self._make_panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 18)
        panel_layout.setSpacing(14)

        filters = QHBoxLayout()
        filters.setSpacing(12)
        self.search = QLineEdit()
        self.search.setObjectName("searchInput")
        self.search.setPlaceholderText("Search by order number, customer, or salesperson...")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._apply_filters)
        filters.addWidget(self.search, 1)

        filters.addWidget(self._label("Status", "fieldCaption"))
        self.status = QComboBox()
        self.status.setObjectName("historyCombo")
        self.status.setMinimumWidth(160)
        self.status.addItem("All statuses", None)
        for value in SalesOrderStatus:
            self.status.addItem(value.value.title(), value)
        self.status.currentIndexChanged.connect(self._apply_filters)
        filters.addWidget(self.status)

        filters.addWidget(self._label("Date", "fieldCaption"))
        self.date_filter = QComboBox()
        self.date_filter.setObjectName("historyCombo")
        self.date_filter.setMinimumWidth(150)
        for label, value in (
            ("All dates", "all"), ("Today", "today"), ("Yesterday", "yesterday"),
            ("This week", "week"), ("This month", "month"),
        ):
            self.date_filter.addItem(label, value)
        self.date_filter.currentIndexChanged.connect(self._apply_filters)
        filters.addWidget(self.date_filter)
        panel_layout.addLayout(filters)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "ORDER", "DATE", "CUSTOMER", "SALESPERSON", "PAYMENT", "TOTAL", "STATUS", "ITEMS",
        ])
        self._style_table(
            self.table,
            {0: 170, 1: 160, 3: 150, 4: 120, 5: 170, 6: 120, 7: 80},
            2,
            right_cols={5, 7},
        )
        self.table.itemDoubleClicked.connect(lambda _item: self._show_selected_order())
        panel_layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        self.footer_info = self._label("", "syncStatus")
        actions.addWidget(self.footer_info)
        actions.addStretch()
        actions.addWidget(self._label("Double-click an order to view its details", "hint"))
        details = self._button("View order details", "btnPrimary")
        details.clicked.connect(self._show_selected_order)
        actions.addWidget(details)
        panel_layout.addLayout(actions)
        layout.addWidget(panel, 1)

        # -------------------------------------------------- Detail page ----
        detail_page = QWidget()
        self.pages.addWidget(detail_page)
        detail_layout = QVBoxLayout(detail_page)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_layout.setSpacing(14)

        back = self._button("← Back to Orders", "linkButton")
        back.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        detail_layout.addWidget(back, 0, Qt.AlignLeft)

        self.detail_title = self._label("Order details", "pageTitle")
        detail_layout.addWidget(self.detail_title)
        self.detail_summary = self._label("", "pageSubtitle")
        detail_layout.addWidget(self.detail_summary)

        detail_panel = self._make_panel()
        detail_panel_layout = QVBoxLayout(detail_panel)
        detail_panel_layout.setContentsMargins(18, 16, 18, 18)
        detail_panel_layout.setSpacing(14)
        self.detail_items = QTableWidget(0, 5)
        self.detail_items.setHorizontalHeaderLabels(["PRODUCT", "QUANTITY", "UNIT", "UNIT PRICE", "LINE TOTAL"])
        self._style_table(self.detail_items, {1: 120, 2: 100, 3: 180, 4: 190}, 0, right_cols={1, 3, 4})
        detail_panel_layout.addWidget(self.detail_items, 1)
        detail_layout.addWidget(detail_panel, 1)

    # ---------------------------------------------------------------- data --

    def _query_orders(self):
        """Return fresh persisted rows, including orders pulled by sync."""
        self.session.expire_all()
        self._users_by_id = {
            str(user.id): user.username
            for user in self.session.query(User).all()
        }
        return self.session.query(SalesOrder).order_by(
            SalesOrder.order_date.desc(), SalesOrder.created_at.desc()
        ).limit(2000).all()

    def _load_orders(self):
        try:
            self._orders = self._query_orders()
            self._apply_filters()
        except Exception as error:
            QMessageBox.warning(self, "Orders unavailable", str(error))

    def refresh(self):
        """Reload persisted orders when the module is revisited after sync."""
        self._load_orders()

    def _apply_filters(self):
        query = self.search.text().strip().lower() if hasattr(self, "search") else ""
        selected_status = self.status.currentData() if hasattr(self, "status") else None
        rows = []
        for order in self._orders:
            customer = order.customer.name if order.customer else "Walk-in customer"
            salesperson = self._users_by_id.get(str(order.created_by), "Unknown")
            searchable = f"{order.order_number} {customer} {salesperson}".lower()
            if query and query not in searchable:
                continue
            if selected_status and order.status != selected_status:
                continue
            if not self._matches_date(order):
                continue
            rows.append((order, customer, salesperson))

        self.table.setRowCount(len(rows))
        total = Decimal("0")
        for row, (order, customer, salesperson) in enumerate(rows):
            values = (
                order.order_number,
                order.order_date.strftime("%Y-%m-%d %H:%M") if order.order_date else "",
                customer,
                salesperson,
                order.payment_method.value.title() if order.payment_method else "Pending",
                f"NGN {money(order.total_amount):,.2f}",
                order.status.value.title(),
                str(len(order.items)),
            )
            for column, value in enumerate(values):
                cell = self._cell(value, right=(column in (5, 7)))
                if column == 6:
                    cell.setForeground(QColor(STATUS_COLORS.get(str(value).lower(), "#43557A")))
                    status_font = cell.font()
                    status_font.setBold(True)
                    cell.setFont(status_font)
                self.table.setItem(row, column, cell)
            self.table.item(row, 0).setData(32, str(order.id))
            if order.status == SalesOrderStatus.COMPLETED:
                total += Decimal(str(order.total_amount or 0))

        self.summary.setText(f"{len(rows)} order(s)  |  NGN {total:,.2f}")
        if rows:
            self.footer_info.setText(f"Showing {len(rows)} of {len(self._orders)} orders  ·  Completed value shown in the header")
        else:
            self.footer_info.setText("No orders found")

    def _selected_order(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            return None
        order_id = self.table.item(row, 0).data(32)
        return self.session.query(SalesOrder).filter(SalesOrder.id == order_id).first()

    def _matches_date(self, order):
        period = self.date_filter.currentData()
        if period == "all" or not order.order_date:
            return True
        day = order.order_date.date()
        today = datetime.utcnow().date()
        if period == "today":
            return day == today
        if period == "yesterday":
            return day == today - timedelta(days=1)
        if period == "week":
            return day >= today - timedelta(days=today.weekday())
        if period == "month":
            return day.year == today.year and day.month == today.month
        return True

    def _show_selected_order(self):
        order = self._selected_order()
        if order is None:
            QMessageBox.information(self, "Select an order", "Select an order to view its details.")
            return
        customer = order.customer.name if order.customer else "Walk-in customer"
        self.detail_title.setText(f"Order {order.order_number}")
        self.detail_summary.setText(
            f"{customer}  ·  {order.status.value.title()}  ·  "
            f"Total: NGN {money(order.total_amount):,.2f}"
        )
        self.detail_items.setRowCount(len(order.items))
        for row, item in enumerate(order.items):
            values = (
                item.product.name if item.product else "Product",
                f"{item.quantity:,.2f}", item.unit.code if item.unit else "",
                f"NGN {money(item.unit_price):,.2f}", f"NGN {money(item.item_total):,.2f}",
            )
            for column, value in enumerate(values):
                self.detail_items.setItem(row, column, self._cell(value, right=(column in (1, 3, 4))))
        self.pages.setCurrentIndex(1)

    def _export_report(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export order report", "shakfaz-orders.csv", "CSV files (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["Order", "Date", "Customer", "Salesperson", "Payment", "Total", "Status", "Product", "Quantity", "Line total"])
                for order in self._orders:
                    customer = order.customer.name if order.customer else "Walk-in customer"
                    salesperson = self._users_by_id.get(str(order.created_by), "Unknown")
                    for item in order.items or [None]:
                        writer.writerow([
                            order.order_number, order.order_date.isoformat() if order.order_date else "",
                            customer, salesperson, order.payment_method.value if order.payment_method else "",
                            money(order.total_amount), order.status.value,
                            item.product.name if item and item.product else "", item.quantity if item else "",
                            money(item.item_total) if item else money(order.total_amount),
                        ])
            QMessageBox.information(self, "Report exported", f"Saved to:\n{path}")
        except Exception as error:
            QMessageBox.warning(self, "Export failed", str(error))

    def closeEvent(self, event):
        self.session.close()
        super().closeEvent(event)