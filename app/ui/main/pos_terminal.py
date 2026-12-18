"""Cashier POS terminal for the Phase 4 sales workflow."""

from decimal import Decimal
from typing import Dict, Optional
from uuid import UUID

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.exceptions import WarehousePOSException
from app.database.connection import get_session
from app.database.models.product import Product, ProductPrice, ProductUnit
from app.database.models.sales import Customer, PaymentMethod, SalesOrderItem
from app.services.inventory_service import InventoryService
from app.services.invoice_service import InvoiceService
from app.services.product_service import ProductService
from app.services.sales_service import SalesService
from app.services.session_service import SessionService
from app.ui.components.cards import add_soft_shadow, glyph_pixmap

POS_QSS = """
QLabel#posTitle { font-size: 28px; font-weight: 800; color: #0B1534; }
QLabel#posSubtitle { font-size: 14px; color: #5B6B8C; }
QLabel#chip {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 17px;
    padding: 8px 16px; color: #1F2A44; font-size: 14px; font-weight: 600;
}
QFrame#panel { background-color: #FFFFFF; border: 1px solid #E1E8F5; border-radius: 18px; }
QLabel#panelTitle { font-size: 19px; font-weight: 700; color: #0B1534; }
QLabel#badge {
    background-color: #E8F0FF; color: #1D4ED8; border-radius: 12px;
    padding: 4px 12px; font-size: 13px; font-weight: 700;
}
QLabel#hint { color: #6B7A99; font-size: 13px; }
QLabel#emptyTitle { color: #26375E; font-size: 18px; font-weight: 700; }

QLineEdit#posSearch {
    background-color: #F5F8FD; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 0px 16px; min-height: 46px; font-size: 15px; color: #0B1534;
}
QLineEdit#posSearch:focus { background-color: #FFFFFF; border: 2px solid #2563EB; }

QTableWidget#posTable {
    background-color: transparent; border: none; gridline-color: transparent;
    alternate-background-color: #F8FAFE; font-size: 15px; color: #0B1534;
    selection-background-color: #DCE9FF; selection-color: #0B1534;
}
QTableWidget#posTable::item { padding: 0px 12px; border-bottom: 1px solid #EDF1F8; }
QTableWidget#posTable::item:selected { background-color: #DCE9FF; color: #0B1534; }
QTableWidget#posTable QHeaderView::section {
    background-color: #F1F5FB; color: #43557A; border: none;
    border-bottom: 1px solid #DCE4F3; padding: 0px 12px; min-height: 42px;
    font-size: 12px; font-weight: 700; letter-spacing: 0.5px;
}

QFrame#totals { background-color: #F5F8FD; border: 1px solid #E1E8F5; border-radius: 14px; }
QLabel#totalsKey { font-size: 15px; color: #43557A; }
QLabel#totalsValue { font-size: 16px; font-weight: 600; color: #0B1534; }
QLabel#grandKey { font-size: 16px; font-weight: 700; color: #0B1534; letter-spacing: 0.5px; }
QLabel#grandValue { font-size: 30px; font-weight: 800; color: #0A8F77; }
QLabel#sectionLabel { font-size: 12px; font-weight: 700; color: #43557A; letter-spacing: 0.8px; }

QPushButton { min-height: 0px; }
QPushButton#btnPrimary, QPushButton#btnOutline, QPushButton#btnDanger {
    border-radius: 12px; padding: 0px 20px; min-height: 46px; font-size: 15px; font-weight: 600;
}
QPushButton#btnPrimary {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2F7BFF, stop:1 #1556E6);
    color: #FFFFFF;
}
QPushButton#btnPrimary:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4A8DFF, stop:1 #1F63F0);
}
QPushButton#btnPrimary:pressed { background-color: #1246C2; }
QPushButton#btnOutline { background-color: #FFFFFF; color: #1F2A44; border: 1px solid #CBD6EA; }
QPushButton#btnOutline:hover { background-color: #F1F5FB; border: 1px solid #9FB3D9; }
QPushButton#btnDanger { background-color: #FFF1F2; color: #BE123C; border: 1px solid #FECDD3; }
QPushButton#btnDanger:hover { background-color: #FFE4E6; }

QPushButton#payCash, QPushButton#payTransfer, QPushButton#payPos, QPushButton#payCredit {
    border-radius: 14px; min-height: 58px; font-size: 16px; font-weight: 700; color: #FFFFFF;
}
QPushButton#payCash { background-color: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #17D1A6, stop:1 #0BA783); }
QPushButton#payCash:hover { background-color: #14C29A; }
QPushButton#payTransfer { background-color: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #2F7BFF, stop:1 #1556E6); }
QPushButton#payTransfer:hover { background-color: #3A83FF; }
QPushButton#payPos { background-color: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #8D5CF5, stop:1 #6A35DE); }
QPushButton#payPos:hover { background-color: #9A6CFA; }
QPushButton#payCredit { background-color: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #FFB02E, stop:1 #F08300); }
QPushButton#payCredit:hover { background-color: #FFB94A; }
"""


class POSTerminalWindow(QMainWindow):
    """Fast, keyboard-friendly sales terminal for authenticated sales staff."""

    order_loaded = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Sales Terminal")
        self.setMinimumSize(1200, 760)
        self.session = get_session()
        self.sales_service = SalesService(self.session)
        self.product_service = ProductService(self.session)
        self.invoice_service = InvoiceService(self.session)
        self.inventory_service = InventoryService(self.session)
        self._product_cache: Dict[UUID, Product] = {}
        self._context = SessionService.require_auth()
        self.order = self.sales_service.start_new_order(self._context.user_id)
        self._selected_customer: Optional[Customer] = None
        self._setup_ui()
        self._load_products()

    # ------------------------------------------------------------------ UI --

    @staticmethod
    def _make_panel() -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        add_soft_shadow(panel, 22, 5, 26)
        return panel

    @staticmethod
    def _make_button(text: str, object_name: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(object_name)
        button.setCursor(Qt.PointingHandCursor)
        return button

    @staticmethod
    def _cell(text: str, right: bool = False) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        align = Qt.AlignRight if right else Qt.AlignLeft
        item.setTextAlignment(int(align | Qt.AlignVCenter))
        return item

    @staticmethod
    def _style_table(table: QTableWidget, fixed_widths: Dict[int, int], right_cols) -> None:
        """Shared look: clean header, no grid, full-width product column."""
        table.setObjectName("posTable")
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setWordWrap(False)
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
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for column, width in fixed_widths.items():
            header.setSectionResizeMode(column, QHeaderView.Fixed)
            table.setColumnWidth(column, width)
        for column in range(table.columnCount()):
            header_item = table.horizontalHeaderItem(column)
            if header_item is not None:
                align = Qt.AlignRight if column in right_cols else Qt.AlignLeft
                header_item.setTextAlignment(int(align | Qt.AlignVCenter))

    def _setup_ui(self) -> None:
        central = QWidget()
        central.setStyleSheet(POS_QSS)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 4, 12, 16)
        root.setSpacing(18)

        # ---- Header -------------------------------------------------------
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("Sales Terminal")
        title.setObjectName("posTitle")
        subtitle = QLabel("Add products, take payment and issue receipts")
        subtitle.setObjectName("posSubtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()
        self.order_label = QLabel()
        self.order_label.setObjectName("chip")
        header.addWidget(self.order_label)
        self.customer_label = QLabel("Walk-in customer")
        self.customer_label.setObjectName("chip")
        header.addWidget(self.customer_label)
        customer_button = self._make_button("Select Customer", "btnOutline")
        customer_button.clicked.connect(self._select_customer)
        header.addWidget(customer_button)
        new_order = self._make_button("New Order", "btnPrimary")
        new_order.clicked.connect(self._start_new_order)
        header.addWidget(new_order)
        root.addLayout(header)

        content = QHBoxLayout()
        content.setSpacing(18)

        # ---- Products panel (left) ---------------------------------------
        product_panel = self._make_panel()
        product_layout = QVBoxLayout(product_panel)
        product_layout.setContentsMargins(22, 20, 22, 20)
        product_layout.setSpacing(14)

        products_title_row = QHBoxLayout()
        products_title = QLabel("Products")
        products_title.setObjectName("panelTitle")
        products_title_row.addWidget(products_title)
        products_title_row.addStretch()
        self.product_count_label = QLabel("0 available")
        self.product_count_label.setObjectName("badge")
        products_title_row.addWidget(self.product_count_label)
        product_layout.addLayout(products_title_row)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("posSearch")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setPlaceholderText("Search product name, SKU, or barcode")
        self.search_input.textChanged.connect(self._load_products)
        product_layout.addWidget(self.search_input)

        self.products_table = QTableWidget(0, 3)
        self.products_table.setHorizontalHeaderLabels(["PRODUCT", "PRICE", "STOCK"])
        self._style_table(self.products_table, {1: 170, 2: 110}, right_cols={1, 2})
        self.products_table.doubleClicked.connect(self._add_selected_product)
        product_layout.addWidget(self.products_table, 1)

        product_footer = QHBoxLayout()
        hint = QLabel("Double-click a product to add it to the cart")
        hint.setObjectName("hint")
        product_footer.addWidget(hint)
        product_footer.addStretch()
        add_button = self._make_button("Add Selected", "btnPrimary")
        add_button.clicked.connect(self._add_selected_product)
        product_footer.addWidget(add_button)
        product_layout.addLayout(product_footer)

        # ---- Cart panel (right) ------------------------------------------
        cart_panel = self._make_panel()
        cart_layout = QVBoxLayout(cart_panel)
        cart_layout.setContentsMargins(22, 20, 22, 20)
        cart_layout.setSpacing(14)

        cart_title_row = QHBoxLayout()
        cart_title = QLabel("Current cart")
        cart_title.setObjectName("panelTitle")
        cart_title_row.addWidget(cart_title)
        cart_title_row.addStretch()
        self.cart_count_label = QLabel("0 items")
        self.cart_count_label.setObjectName("badge")
        cart_title_row.addWidget(self.cart_count_label)
        cart_layout.addLayout(cart_title_row)

        self.cart_stack = QStackedWidget()
        empty_page = QWidget()
        empty_layout = QVBoxLayout(empty_page)
        empty_layout.setAlignment(Qt.AlignCenter)
        empty_layout.setSpacing(8)
        empty_icon = QLabel()
        empty_icon.setAlignment(Qt.AlignCenter)
        empty_icon.setPixmap(glyph_pixmap("cart", 64, "#B9C7E2"))
        empty_title = QLabel("Your cart is empty")
        empty_title.setObjectName("emptyTitle")
        empty_title.setAlignment(Qt.AlignCenter)
        empty_hint = QLabel("Select a product on the left to start a sale")
        empty_hint.setObjectName("hint")
        empty_hint.setAlignment(Qt.AlignCenter)
        empty_layout.addWidget(empty_icon)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(empty_hint)
        self.cart_stack.addWidget(empty_page)

        self.cart_table = QTableWidget(0, 5)
        self.cart_table.setHorizontalHeaderLabels(["PRODUCT", "QTY", "UNIT", "PRICE", "TOTAL"])
        self._style_table(self.cart_table, {1: 90, 2: 80, 3: 170, 4: 180}, right_cols={1, 3, 4})
        self.cart_table.itemDoubleClicked.connect(self._edit_cart_quantity)
        self.cart_stack.addWidget(self.cart_table)
        cart_layout.addWidget(self.cart_stack, 1)

        cart_tools = QHBoxLayout()
        cart_hint = QLabel("Double-click a cart line to change its quantity")
        cart_hint.setObjectName("hint")
        cart_tools.addWidget(cart_hint)
        cart_tools.addStretch()
        remove_button = self._make_button("Remove Item", "btnDanger")
        remove_button.clicked.connect(self._remove_selected_item)
        cart_tools.addWidget(remove_button)
        cart_layout.addLayout(cart_tools)

        # Totals box
        totals = QFrame()
        totals.setObjectName("totals")
        totals_layout = QGridLayout(totals)
        totals_layout.setContentsMargins(20, 14, 20, 14)
        totals_layout.setVerticalSpacing(6)
        subtotal_key = QLabel("Subtotal")
        subtotal_key.setObjectName("totalsKey")
        self.subtotal_label = QLabel()
        self.subtotal_label.setObjectName("totalsValue")
        self.subtotal_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        grand_key = QLabel("TOTAL")
        grand_key.setObjectName("grandKey")
        self.total_label = QLabel()
        self.total_label.setObjectName("grandValue")
        self.total_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background-color: #DCE4F3;")
        totals_layout.addWidget(subtotal_key, 0, 0)
        totals_layout.addWidget(self.subtotal_label, 0, 1)
        totals_layout.addWidget(divider, 1, 0, 1, 2)
        totals_layout.addWidget(grand_key, 2, 0)
        totals_layout.addWidget(self.total_label, 2, 1)
        totals_layout.setColumnStretch(1, 1)
        cart_layout.addWidget(totals)

        # Payment buttons
        pay_label = QLabel("PAYMENT METHOD")
        pay_label.setObjectName("sectionLabel")
        cart_layout.addWidget(pay_label)
        pay_grid = QGridLayout()
        pay_grid.setHorizontalSpacing(12)
        pay_grid.setVerticalSpacing(12)
        for column, (label, method, object_name) in enumerate((
            ("Cash", PaymentMethod.CASH, "payCash"),
            ("Transfer", PaymentMethod.TRANSFER, "payTransfer"),
            ("POS", PaymentMethod.POS, "payPos"),
            ("Credit", PaymentMethod.CREDIT, "payCredit"),
        )):
            payment_button = self._make_button(label, object_name)
            payment_button.clicked.connect(lambda _checked=False, value=method: self._checkout_payment(value))
            pay_grid.addWidget(payment_button, 0, column)
            pay_grid.setColumnStretch(column, 1)
        split_button = self._make_button("Split Cash + Transfer", "btnOutline")
        split_button.clicked.connect(self._checkout_split)
        pay_grid.addWidget(split_button, 1, 0, 1, 4)
        cart_layout.addLayout(pay_grid)

        content.addWidget(product_panel, 5)
        content.addWidget(cart_panel, 6)
        root.addLayout(content, 1)
        self._refresh_cart()

    # ---------------------------------------------------------------- Data --

    def _load_products(self, _query: str = "") -> None:
        # Admin price changes are committed by a different window/session.
        # Expire this session's identity map before rebuilding the POS list so
        # the salesperson always sees the current active price and stock.
        self.session.expire_all()
        query = self.search_input.text().strip().lower() if hasattr(self, "search_input") else ""
        statement = self.session.query(Product).filter(Product.is_active.is_(True))
        if query:
            pattern = f"%{query}%"
            statement = statement.filter(
                Product.name.ilike(pattern) |
                Product.sku.ilike(pattern) |
                Product.barcode.ilike(pattern)
            )
        products = statement.order_by(Product.name.asc()).limit(100).all()
        self.products_table.setRowCount(0)
        self._product_cache.clear()
        for product in products:
            product_unit = self.session.query(ProductUnit).filter(
                ProductUnit.product_id == product.id,
                ProductUnit.is_enabled.is_(True),
            ).order_by(ProductUnit.display_order.asc()).first()
            if product_unit is None:
                continue
            # Use the shared product-price lookup so prices saved against the
            # base product (product_unit_id IS NULL) are also respected.
            price = self.product_service.get_active_price(product.id, product_unit.id)
            if price is None:
                continue
            row = self.products_table.rowCount()
            self.products_table.insertRow(row)
            self._product_cache[product.id] = product
            name_item = self._cell(product.name)
            name_item.setData(Qt.ItemDataRole.UserRole, str(product.id))
            self.products_table.setItem(row, 0, name_item)
            self.products_table.setItem(
                row, 1, self._cell(f"NGN {Decimal(str(price.selling_price)):,.2f}", right=True)
            )
            stock = self.inventory_service.get_stock_level(product.id)
            stock_item = self._cell(f"{stock:,.2f}", right=True)
            if stock <= 0:
                stock_item.setForeground(QColor("#DC2626"))
            self.products_table.setItem(row, 2, stock_item)
        self.product_count_label.setText(f"{self.products_table.rowCount()} available")

    def refresh(self) -> None:
        """Refresh the POS product list after admin changes."""
        self._load_products()

    def load_existing_order(self, order_id: str) -> bool:
        """Load one of this salesperson's unsynced drafts into the cart."""
        try:
            from uuid import UUID
            self.session.expire_all()
            order = self.session.query(type(self.order)).filter(type(self.order).id == UUID(order_id)).first()
            if order is None or not self.sales_service.can_edit_order(order.id, self._context.user_id):
                QMessageBox.information(self, "Order locked", "Only your unsynced draft orders can be reopened in the POS terminal.")
                return False
            self.order = order
            self._selected_customer = order.customer
            self.customer_label.setText(order.customer.name if order.customer else "Walk-in customer")
            self._refresh_cart()
            self.order_loaded.emit(str(order.id))
            return True
        except Exception as error:
            QMessageBox.warning(self, "Order unavailable", str(error))
            return False

    def _selected_product(self) -> Optional[Product]:
        row = self.products_table.currentRow()
        if row < 0 or self.products_table.item(row, 0) is None:
            return None
        product_id = UUID(self.products_table.item(row, 0).data(Qt.ItemDataRole.UserRole))
        return self._product_cache.get(product_id)

    def _add_selected_product(self) -> None:
        product = self._selected_product()
        if product is None:
            QMessageBox.information(self, "Select a product", "Click a product in the list first.")
            return
        product_unit = self.session.query(ProductUnit).filter(
            ProductUnit.product_id == product.id,
            ProductUnit.is_enabled.is_(True),
        ).order_by(ProductUnit.display_order.asc()).first()
        try:
            quantity, accepted = QInputDialog.getDouble(
                self, "Quantity", f"Quantity of {product.name}:", 1.0, 0.01, 999999, 2
            )
            if not accepted:
                return
            self.sales_service.add_item_to_order(
                self.order.id,
                product.id,
                product_unit.unit_id,
                Decimal(str(quantity)),
                created_by=self._context.user_id,
            )
            self._refresh_cart()
        except WarehousePOSException as error:
            QMessageBox.warning(self, "Cannot add product", str(error))

    def _refresh_cart(self) -> None:
        summary = self.sales_service.get_order_summary(self.order.id)
        self.order_label.setText(f"Order {self.order.order_number}")
        self.subtotal_label.setText(f"NGN {summary['subtotal']:,.2f}")
        self.total_label.setText(f"NGN {summary['total']:,.2f}")
        self.cart_table.setRowCount(0)
        for item in summary["items"]:
            row = self.cart_table.rowCount()
            self.cart_table.insertRow(row)
            product_item = self._cell(item.product.name)
            product_item.setData(Qt.ItemDataRole.UserRole, str(item.id))
            self.cart_table.setItem(row, 0, product_item)
            quantity_item = self._cell(f"{item.quantity:,.2f}", right=True)
            quantity_item.setData(Qt.ItemDataRole.UserRole, str(item.id))
            self.cart_table.setItem(row, 1, quantity_item)
            self.cart_table.setItem(row, 2, self._cell(item.unit.code))
            self.cart_table.setItem(row, 3, self._cell(f"NGN {item.unit_price:,.2f}", right=True))
            self.cart_table.setItem(row, 4, self._cell(f"NGN {item.item_total:,.2f}", right=True))
        count = self.cart_table.rowCount()
        self.cart_count_label.setText(f"{count} item{'s' if count != 1 else ''}")
        self.cart_stack.setCurrentIndex(1 if count else 0)

    def _edit_cart_quantity(self, item, _column) -> None:
        item_id = item.data(Qt.ItemDataRole.UserRole)
        if not item_id:
            return
        current = self.session.query(SalesOrderItem).filter(SalesOrderItem.id == UUID(item_id)).first()
        if current is None:
            return
        quantity, accepted = QInputDialog.getDouble(
            self, "Edit quantity", "Quantity:", float(current.quantity), 0.01, 999999, 2
        )
        if not accepted:
            return
        try:
            self.sales_service.update_item_quantity(self.order.id, current.id, Decimal(str(quantity)))
            self._refresh_cart()
        except WarehousePOSException as error:
            QMessageBox.warning(self, "Quantity not updated", str(error))

    def _remove_selected_item(self) -> None:
        row = self.cart_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Select an item", "Click a cart line to remove it.")
            return
        items = self.sales_service.get_order_summary(self.order.id)["items"]
        if row >= len(items):
            return
        try:
            self.sales_service.remove_item(self.order.id, items[row].id)
            self._refresh_cart()
        except WarehousePOSException as error:
            QMessageBox.warning(self, "Cannot remove item", str(error))

    def _select_customer(self) -> None:
        customers = self.session.query(Customer).filter(Customer.is_active.is_(True)).order_by(Customer.name.asc()).all()
        choices = ["Walk-in customer"] + [f"{customer.name} | {customer.phone or 'No phone'}" for customer in customers]
        choice, accepted = QInputDialog.getItem(self, "Customer", "Select customer:", choices, 0, False)
        if not accepted:
            return
        self.session.rollback()
        customer_id = None
        if choice != "Walk-in customer":
            customer_id = customers[choices.index(choice) - 1].id
            self._selected_customer = customers[choices.index(choice) - 1]
            self.customer_label.setText(self._selected_customer.name)
        else:
            self._selected_customer = None
            self.customer_label.setText("Walk-in customer")
        self.order = self.sales_service.start_new_order(self._context.user_id, customer_id)
        self._refresh_cart()

    def _checkout_payment(self, method: PaymentMethod) -> None:
        summary = self.sales_service.get_order_summary(self.order.id)
        if not summary["items"]:
            QMessageBox.information(self, "Empty cart", "Add at least one product before checkout.")
            return
        if method == PaymentMethod.CREDIT and self._selected_customer is None:
            QMessageBox.warning(self, "Customer required", "Select a customer before using credit account.")
            return
        amount = summary["total"]
        reference = None
        if method == PaymentMethod.CASH:
            amount, accepted = QInputDialog.getDouble(
                self, "Cash payment", "Amount received (NGN):",
                float(summary["total"]), 0, 999999999, 2
            )
            if not accepted:
                return
        elif method in (PaymentMethod.TRANSFER, PaymentMethod.POS):
            reference, accepted = QInputDialog.getText(
                self, f"{method.value.title()} payment", "Reference number:"
            )
            if not accepted or not reference.strip():
                return
        try:
            completed = self.sales_service.checkout(
                self.order.id,
                method,
                Decimal(str(amount)),
                self._context.user_id,
                reference_number=reference,
            )
            invoice = self.invoice_service.get_order_invoice(completed.id)
            invoice_path = "Unavailable"
            receipt_path = "Unavailable"
            document_error = ""
            if invoice:
                try:
                    invoice_path = self.invoice_service.generate_pdf(invoice.id)
                    receipt_path = self.invoice_service.generate_receipt(invoice.id)
                except WarehousePOSException as error:
                    document_error = f"\nDocuments unavailable: {error}"
            QMessageBox.information(
                self,
                "Sale completed",
                f"{completed.order_number} completed.\n"
                f"Change: NGN {completed.change_amount:,.2f}\n\n"
                f"Invoice: {invoice_path}\nReceipt: {receipt_path}{document_error}",
            )
            self._start_new_order()
            self._load_products()
        except WarehousePOSException as error:
            QMessageBox.warning(self, "Checkout failed", str(error))

    def _checkout_split(self) -> None:
        """Collect a cash portion and settle the remainder by transfer."""
        summary = self.sales_service.get_order_summary(self.order.id)
        if not summary["items"]:
            QMessageBox.information(self, "Empty cart", "Add at least one product before checkout.")
            return
        cash_amount, accepted = QInputDialog.getDouble(
            self, "Split payment", "Cash portion (NGN):",
            float(summary["total"] / 2), 0, float(summary["total"]), 2
        )
        if not accepted or cash_amount <= 0 or cash_amount >= float(summary["total"]):
            QMessageBox.information(self, "Split payment", "Enter a positive cash portion smaller than the total.")
            return
        reference, accepted = QInputDialog.getText(self, "Transfer portion", "Transfer reference number:")
        if not accepted or not reference.strip():
            return
        try:
            completed = self.sales_service.checkout_mixed(
                self.order.id,
                [
                    (PaymentMethod.CASH, Decimal(str(cash_amount)), None),
                    (PaymentMethod.TRANSFER, summary["total"] - Decimal(str(cash_amount)), reference.strip()),
                ],
                self._context.user_id,
            )
            QMessageBox.information(self, "Sale completed", f"{completed.order_number} completed with split payment.")
            self._start_new_order()
            self._load_products()
        except WarehousePOSException as error:
            QMessageBox.warning(self, "Checkout failed", str(error))

    def _start_new_order(self) -> None:
        if self.order.status.value == "draft":
            self.session.rollback()
        self._selected_customer = None
        self.customer_label.setText("Walk-in customer")
        self.order = self.sales_service.start_new_order(self._context.user_id)
        self._refresh_cart()

    def closeEvent(self, event) -> None:
        self.session.rollback()
        self.session.close()
        super().closeEvent(event)