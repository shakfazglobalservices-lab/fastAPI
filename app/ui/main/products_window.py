"""
Product list and management window.

Displays products in a searchable, filterable table with pagination.
Styled to match the Sales History page.
"""

from typing import Optional
from uuid import UUID
from decimal import Decimal
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QHeaderView, QInputDialog,
    QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QStyle, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt, Signal

from app.core.logger import get_logger
from app.database.connection import get_session
from app.services.product_service import ProductService
from app.services.inventory_service import InventoryService
from app.ui.components.cards import add_soft_shadow
from app.ui.main.sales_history_window import HISTORY_QSS, _combo_arrow_path

logger = get_logger(__name__)

ITEMS_PER_PAGE = 25

# Only what Sales History's stylesheet does not already provide.
PRODUCTS_QSS = """
QLineEdit#searchInput {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 0px 14px; min-height: 44px; font-size: 15px; color: #0B1534;
}
QLineEdit#searchInput:hover { border: 1px solid #9FB3D9; }
QLineEdit#searchInput:focus { border: 2px solid #2563EB; }
QLabel#pageInfo { font-size: 14px; font-weight: 600; color: #43557A; }

/* Row action buttons */
QPushButton#rowBtn, QPushButton#rowBtnPrimary {
    min-height: 34px; border-radius: 10px; padding: 0px 14px;
    font-size: 13px; font-weight: 600;
}
QPushButton#rowBtn { background-color: #FFFFFF; color: #1F2A44; border: 1px solid #CBD6EA; }
QPushButton#rowBtn:hover { background-color: #F1F5FB; border: 1px solid #9FB3D9; }
QPushButton#rowBtnPrimary {
    background-color: #EAF1FF; color: #1D4ED8; border: 1px solid #C9DAFF;
}
QPushButton#rowBtnPrimary:hover { background-color: #DCE9FF; border: 1px solid #9FB8F5; }
QPushButton#rowMore {
    min-height: 34px; min-width: 38px; max-width: 38px; border-radius: 10px; padding: 0px;
    font-size: 18px; font-weight: 700; color: #43557A;
    background-color: #FFFFFF; border: 1px solid #CBD6EA;
}
QPushButton#rowMore:hover { background-color: #F1F5FB; border: 1px solid #9FB3D9; }
QPushButton#rowMore::menu-indicator { image: none; width: 0px; }

/* Overflow menu */
QMenu {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 10px;
    padding: 6px; font-size: 14px; color: #0B1534;
}
QMenu::item { padding: 8px 22px 8px 14px; border-radius: 6px; }
QMenu::item:selected { background-color: #EAF1FF; color: #0B1534; }
QMenu::separator { height: 1px; background: #EDF1F8; margin: 5px 8px; }
"""


def _format_quantity(value) -> str:
    """600.000 -> 600, 12.500 -> 12.5 (no noisy trailing zeros, thousands separators)."""
    number = Decimal(str(value))
    text = f"{number:,.3f}".rstrip("0").rstrip(".")
    return text or "0"


class ProductListWindow(QWidget):
    """
    Product list and management window.

    Signals:
        product_selected: Emitted when a product is selected
        add_product_clicked: Emitted when add product is clicked
        edit_product_clicked: Emitted when "Set price" is clicked for a product
        product_edit_requested: Emitted when "Edit" is clicked for a product
        delete_product_clicked: Emitted when "Deactivate" is chosen for a product
    """

    product_selected = Signal(UUID)
    add_product_clicked = Signal()
    edit_product_clicked = Signal(UUID)
    product_edit_requested = Signal(UUID)
    delete_product_clicked = Signal(UUID)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)

        self.session = get_session()
        self.product_service = ProductService(self.session)
        self.inventory_service = InventoryService(self.session)

        # Data
        self._all_products = []
        self._filtered_products = []
        self._current_page = 0
        self._search_query = ""
        self._selected_category = None

        self._setup_ui()
        self._load_products()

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

    # ------------------------------------------------------------------ UI --

    def _setup_ui(self) -> None:
        self.setStyleSheet(HISTORY_QSS.replace("__ARROW__", _combo_arrow_path()) + PRODUCTS_QSS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 16)
        layout.setSpacing(18)

        # ---- Header ----
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(self._label("Products", "pageTitle"))
        title_box.addWidget(self._label("Manage your catalogue, pricing, and available stock", "pageSubtitle"))
        header.addLayout(title_box)
        header.addStretch()

        self.count_chip = self._label("0 product(s)", "chip")
        header.addWidget(self.count_chip)
        category_button = self._button("+ Category", "btnOutline")
        category_button.clicked.connect(self._add_category)
        header.addWidget(category_button)
        unit_button = self._button("+ Unit", "btnOutline")
        unit_button.clicked.connect(self._add_unit)
        header.addWidget(unit_button)
        add_button = self._button("+ Add Product", "btnPrimary")
        add_button.clicked.connect(self.add_product_clicked.emit)
        header.addWidget(add_button)
        layout.addLayout(header)

        # ---- Panel: filters + table + pagination ----
        panel = QFrame()
        panel.setObjectName("panel")
        add_soft_shadow(panel, 22, 5, 26)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 18)
        panel_layout.setSpacing(14)

        filters = QHBoxLayout()
        filters.setSpacing(12)
        self.search_input = QLineEdit()
        self.search_input.setObjectName("searchInput")
        self.search_input.setPlaceholderText("Search by name, SKU, or barcode...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._on_search_changed)
        filters.addWidget(self.search_input, 1)
        filters.addWidget(self._label("Category", "fieldCaption"))
        self.category_combo = QComboBox()
        self.category_combo.setObjectName("historyCombo")
        self.category_combo.setMinimumWidth(190)
        self.category_combo.addItem("All Categories", None)
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        filters.addWidget(self.category_combo)
        refresh_button = self._button("Refresh", "btnOutline")
        refresh_button.clicked.connect(self._load_products)
        filters.addWidget(refresh_button)
        panel_layout.addLayout(filters)

        self.table = QTableWidget(0, 6)
        self.table.setObjectName("historyTable")
        self.table.setHorizontalHeaderLabels(["PRODUCT", "CATEGORY", "BASE UNIT", "PRICE", "STOCK", "ACTIONS"])
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)  # keeps "NGN 2,500.00" on one line
        self.table.setTextElideMode(Qt.ElideRight)
        self.table.setFrameShape(QFrame.NoFrame)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.table.verticalHeader().setVisible(False)  # removes the 1, 2, 3 row-number column
        self.table.verticalHeader().setDefaultSectionSize(56)

        header_view = self.table.horizontalHeader()
        header_view.setHighlightSections(False)
        header_view.setSectionResizeMode(0, QHeaderView.Stretch)
        for column, width in {1: 170, 2: 110, 3: 180, 4: 150, 5: 240}.items():
            header_view.setSectionResizeMode(column, QHeaderView.Fixed)
            self.table.setColumnWidth(column, width)
        for column in range(self.table.columnCount()):
            item = self.table.horizontalHeaderItem(column)
            if item is not None:
                align = Qt.AlignRight if column in (3, 4, 5) else Qt.AlignLeft
                item.setTextAlignment(int(align | Qt.AlignVCenter))
        self.table.itemSelectionChanged.connect(self._on_row_selected)
        panel_layout.addWidget(self.table, 1)

        pagination = QHBoxLayout()
        pagination.setSpacing(12)
        self.items_info_label = self._label("", "syncStatus")
        pagination.addWidget(self.items_info_label)
        pagination.addStretch()
        self.prev_button = self._button("← Previous", "btnOutline")
        self.prev_button.clicked.connect(self._prev_page)
        pagination.addWidget(self.prev_button)
        self.page_label = self._label("", "pageInfo")
        self.page_label.setAlignment(Qt.AlignCenter)
        self.page_label.setMinimumWidth(110)
        pagination.addWidget(self.page_label)
        self.next_button = self._button("Next →", "btnOutline")
        self.next_button.clicked.connect(self._next_page)
        pagination.addWidget(self.next_button)
        panel_layout.addLayout(pagination)

        layout.addWidget(panel, 1)

    # ---------------------------------------------------------------- data --

    def _load_products(self) -> None:
        """Load products from database."""
        try:
            self._all_products = self.product_service.get_all_active_products()
            self._load_categories()
            self._apply_filters()
        except Exception as e:
            logger.error(f"Error loading products: {e}")
            QMessageBox.warning(self, "Products unavailable", str(e))

    def _load_categories(self) -> None:
        """Load categories into combo box, keeping the current selection."""
        try:
            categories = self.product_service.get_categories()
            current = self.category_combo.currentData()

            self.category_combo.blockSignals(True)
            self.category_combo.clear()
            self.category_combo.addItem("All Categories", None)
            for category in categories:
                self.category_combo.addItem(category.name, category.id)
            index = self.category_combo.findData(current)
            self.category_combo.setCurrentIndex(index if index >= 0 else 0)
            self.category_combo.blockSignals(False)
            self._selected_category = self.category_combo.currentData()
        except Exception as e:
            logger.error(f"Error loading categories: {e}")

    def _apply_filters(self) -> None:
        """Apply search and category filters."""
        self._filtered_products = self._all_products

        if self._search_query:
            query_lower = self._search_query.lower()
            self._filtered_products = [
                p for p in self._filtered_products
                if any([
                    query_lower in p.name.lower(),
                    query_lower in p.sku.lower(),
                    p.barcode and query_lower in p.barcode.lower()
                ])
            ]

        if self._selected_category:
            self._filtered_products = [
                p for p in self._filtered_products
                if p.category_id == self._selected_category
            ]

        self._current_page = 0
        self._update_table()

    def _update_table(self) -> None:
        """Update table with current page data."""
        total_items = len(self._filtered_products)
        total_pages = max(1, (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)

        if self._current_page >= total_pages:
            self._current_page = total_pages - 1

        start_idx = self._current_page * ITEMS_PER_PAGE
        end_idx = start_idx + ITEMS_PER_PAGE
        page_products = self._filtered_products[start_idx:end_idx]

        self.table.setRowCount(len(page_products))

        for row_idx, product in enumerate(page_products):
            self.table.setItem(row_idx, 0, self._cell(product.name))
            self.table.setItem(row_idx, 1, self._cell(product.category.name if product.category else "—"))
            unit_code = product.base_unit.code if product.base_unit else ""
            self.table.setItem(row_idx, 2, self._cell(unit_code or "—"))

            price = self.product_service.get_active_price(product.id)
            price_text = f"NGN {Decimal(str(price.selling_price)):,.2f}" if price else "—"
            self.table.setItem(row_idx, 3, self._cell(price_text, right=True))

            # Display the current balance, including opening stock, supplies,
            # sales, returns, and adjustments—not only the initial opening row.
            stock = self.inventory_service.get_stock_level(product.id)
            stock_text = f"{_format_quantity(stock)} {unit_code}".strip()
            self.table.setItem(row_idx, 4, self._cell(stock_text, right=True))

            self.table.setCellWidget(row_idx, 5, self._create_actions_widget(product.id))

        if total_items == 0:
            self.items_info_label.setText("No products found")
        else:
            self.items_info_label.setText(
                f"Showing {start_idx + 1} to {min(end_idx, total_items)} of {total_items} products"
            )
        self.count_chip.setText(f"{len(self._all_products)} product(s)")
        self.page_label.setText(f"Page {self._current_page + 1} of {total_pages}")
        self.prev_button.setEnabled(self._current_page > 0)
        self.next_button.setEnabled(self._current_page < total_pages - 1)

    def _create_actions_widget(self, product_id: UUID) -> QWidget:
        """Primary action + secondary action + overflow menu (holds Deactivate)."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(4, 0, 8, 0)
        layout.setSpacing(8)
        layout.addStretch()

        edit_button = self._button("Edit", "rowBtnPrimary")
        edit_button.setToolTip("Edit product details")
        edit_button.clicked.connect(lambda: self.product_edit_requested.emit(product_id))
        layout.addWidget(edit_button)

        price_button = self._button("Set price", "rowBtn")
        price_button.setToolTip("Change the selling price")
        price_button.clicked.connect(lambda: self.edit_product_clicked.emit(product_id))
        layout.addWidget(price_button)

        more_button = self._button("⋯", "rowMore")
        more_button.setToolTip("More actions")
        menu = QMenu(more_button)
        menu.addAction("Edit details", lambda: self.product_edit_requested.emit(product_id))
        menu.addAction("Set price", lambda: self.edit_product_clicked.emit(product_id))
        menu.addSeparator()
        deactivate = menu.addAction(
            "Deactivate product", lambda: self.delete_product_clicked.emit(product_id)
        )
        deactivate.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
        more_button.setMenu(menu)
        layout.addWidget(more_button)
        return widget

    # ------------------------------------------------------------- handlers --

    def _on_search_changed(self, text: str) -> None:
        self._search_query = text
        self._apply_filters()

    def _on_category_changed(self, index: int) -> None:
        self._selected_category = self.category_combo.currentData()
        self._apply_filters()

    def _on_row_selected(self) -> None:
        selected_rows = self.table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            start_idx = self._current_page * ITEMS_PER_PAGE
            product = self._filtered_products[start_idx + row]
            self.product_selected.emit(product.id)

    def _prev_page(self) -> None:
        if self._current_page > 0:
            self._current_page -= 1
            self._update_table()

    def _next_page(self) -> None:
        total_pages = (len(self._filtered_products) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
        if self._current_page < total_pages - 1:
            self._current_page += 1
            self._update_table()

    def refresh(self) -> None:
        """Refresh the product list."""
        self._load_products()

    def _add_category(self) -> None:
        name, accepted = QInputDialog.getText(self, "New category", "Category name:")
        if not accepted or not name.strip():
            return
        description, accepted = QInputDialog.getText(self, "New category", "Description (optional):")
        if not accepted:
            return
        try:
            self.product_service.create_category(name.strip(), description=description.strip() or None)
            self._load_products()
        except Exception as error:
            QMessageBox.warning(self, "Category not saved", str(error))

    def _add_unit(self) -> None:
        name, accepted = QInputDialog.getText(self, "New unit", "Unit name (for example Bag):")
        if not accepted or not name.strip():
            return
        code, accepted = QInputDialog.getText(self, "New unit", "Short code (for example bag):")
        if not accepted or not code.strip():
            return
        unit_type, accepted = QInputDialog.getItem(
            self, "New unit", "Unit type:",
            ["count", "weight", "volume", "length", "area", "time"], 0, False,
        )
        if not accepted:
            return
        try:
            self.product_service.create_unit(name.strip(), code.strip().lower(), unit_type)
            self._load_products()
            QMessageBox.information(self, "Unit saved", f"{name.strip()} is now available in product setup.")
        except Exception as error:
            QMessageBox.warning(self, "Unit not saved", str(error))

    def closeEvent(self, event) -> None:
        """Handle window close."""
        self.session.close()
        super().closeEvent(event)
