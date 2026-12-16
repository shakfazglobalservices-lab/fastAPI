"""Cashier POS terminal for the Phase 4 sales workflow."""

from decimal import Decimal
from typing import Dict, Optional
from uuid import UUID

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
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
from app.ui.styles.theme import theme


class POSTerminalWindow(QMainWindow):
    """Fast, keyboard-friendly sales terminal for authenticated sales staff."""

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

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(theme.spacing.LG, theme.spacing.LG, theme.spacing.LG, theme.spacing.LG)
        root.setSpacing(theme.spacing.MD)

        header = QHBoxLayout()
        title = QLabel("Sales Terminal")
        title.setStyleSheet(f"font-size: 24px; font-weight: 700; color: {theme.colors.TEXT_PRIMARY};")
        header.addWidget(title)
        header.addStretch()
        self.order_label = QLabel()
        header.addWidget(self.order_label)
        self.customer_label = QLabel("Walk-in customer")
        header.addWidget(self.customer_label)
        customer_button = QPushButton("Select Customer")
        customer_button.clicked.connect(self._select_customer)
        header.addWidget(customer_button)
        new_order = QPushButton("New Order")
        new_order.clicked.connect(self._start_new_order)
        header.addWidget(new_order)
        root.addLayout(header)

        content = QGridLayout()
        content.setHorizontalSpacing(theme.spacing.MD)
        content.setColumnStretch(0, 3)
        content.setColumnStretch(1, 4)

        product_panel = QVBoxLayout()
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search product name, SKU, or barcode")
        self.search_input.textChanged.connect(self._load_products)
        search_row.addWidget(self.search_input)
        product_panel.addLayout(search_row)

        self.products_table = QTableWidget(0, 3)
        self.products_table.setHorizontalHeaderLabels(["Product", "Price", "Stock"])
        self.products_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.products_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.products_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.products_table.doubleClicked.connect(self._add_selected_product)
        product_panel.addWidget(self.products_table)

        cart_panel = QVBoxLayout()
        cart_title = QLabel("Current cart")
        cart_title.setStyleSheet("font-size: 18px; font-weight: 600;")
        cart_panel.addWidget(cart_title)
        self.cart_table = QTableWidget(0, 5)
        self.cart_table.setHorizontalHeaderLabels(["Product", "Qty", "Unit", "Price", "Total"])
        self.cart_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.cart_table.itemDoubleClicked.connect(self._edit_cart_quantity)
        cart_panel.addWidget(self.cart_table)

        totals = QVBoxLayout()
        self.subtotal_label = QLabel()
        self.total_label = QLabel()
        self.total_label.setStyleSheet(f"font-size: 22px; font-weight: 700; color: {theme.colors.TEAL_DARK};")
        totals.addWidget(self.subtotal_label)
        totals.addWidget(self.total_label)
        cart_panel.addLayout(totals)

        actions = QHBoxLayout()
        add_button = QPushButton("Add Selected")
        add_button.clicked.connect(self._add_selected_product)
        actions.addWidget(add_button)
        remove_button = QPushButton("Remove Item")
        remove_button.clicked.connect(self._remove_selected_item)
        actions.addWidget(remove_button)
        for label, method in (
            ("Cash", PaymentMethod.CASH),
            ("Transfer", PaymentMethod.TRANSFER),
            ("POS", PaymentMethod.POS),
            ("Credit", PaymentMethod.CREDIT),
        ):
            payment_button = QPushButton(label)
            payment_button.clicked.connect(lambda _checked=False, value=method: self._checkout_payment(value))
            actions.addWidget(payment_button)
        split_button = QPushButton("Split Cash + Transfer")
        split_button.clicked.connect(self._checkout_split)
        actions.addWidget(split_button)
        cart_panel.addLayout(actions)

        content.addLayout(product_panel, 0, 0)
        content.addLayout(cart_panel, 0, 1)
        root.addLayout(content)
        self._refresh_cart()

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
            name_item = QTableWidgetItem(product.name)
            name_item.setData(Qt.ItemDataRole.UserRole, str(product.id))
            self.products_table.setItem(row, 0, name_item)
            self.products_table.setItem(row, 1, QTableWidgetItem(f"NGN {Decimal(str(price.selling_price)):,.2f}"))
            stock = self.inventory_service.get_stock_level(product.id)
            self.products_table.setItem(row, 2, QTableWidgetItem(f"{stock:,.2f}"))
        self.products_table.resizeColumnsToContents()
        self.products_table.setColumnWidth(0, max(180, self.products_table.columnWidth(0)))
        self.products_table.setColumnWidth(1, max(130, self.products_table.columnWidth(1)))
        self.products_table.setColumnWidth(2, max(110, self.products_table.columnWidth(2)))

    def refresh(self) -> None:
        """Refresh the POS product list after admin changes."""
        self._load_products()

    def _selected_product(self) -> Optional[Product]:
        row = self.products_table.currentRow()
        if row < 0 or self.products_table.item(row, 0) is None:
            return None
        product_id = UUID(self.products_table.item(row, 0).data(Qt.ItemDataRole.UserRole))
        return self._product_cache.get(product_id)

    def _add_selected_product(self) -> None:
        product = self._selected_product()
        if product is None:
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
        self.subtotal_label.setText(f"Subtotal: NGN {summary['subtotal']:,.2f}")
        self.total_label.setText(f"TOTAL: NGN {summary['total']:,.2f}")
        self.cart_table.setRowCount(0)
        for item in summary["items"]:
            row = self.cart_table.rowCount()
            self.cart_table.insertRow(row)
            product_item = QTableWidgetItem(item.product.name)
            product_item.setData(Qt.ItemDataRole.UserRole, str(item.id))
            self.cart_table.setItem(row, 0, product_item)
            quantity_item = QTableWidgetItem(f"{item.quantity:,.2f}")
            quantity_item.setData(Qt.ItemDataRole.UserRole, str(item.id))
            self.cart_table.setItem(row, 1, quantity_item)
            self.cart_table.setItem(row, 2, QTableWidgetItem(item.unit.code))
            self.cart_table.setItem(row, 3, QTableWidgetItem(f"NGN {item.unit_price:,.2f}"))
            self.cart_table.setItem(row, 4, QTableWidgetItem(f"NGN {item.item_total:,.2f}"))
        self.cart_table.resizeColumnsToContents()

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
