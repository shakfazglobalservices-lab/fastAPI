"""
Product list and management window.

Displays products in a searchable, filterable table with pagination.
"""

from typing import Optional, List
from uuid import UUID
from decimal import Decimal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QComboBox, QLabel, QSpinBox, QHeaderView,
    QDialog, QInputDialog, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QIcon, QColor

from app.core.logger import get_logger
from app.database.connection import get_session
from app.services.product_service import ProductService
from app.ui.styles.theme import theme
from app.ui.styles.icons import StandardIcons
from app.ui.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from app.ui.components.inputs import ValidatedLineEdit
from app.ui.components.labels import Heading2, Heading3, SecondaryLabel
from app.ui.components.cards import Card

logger = get_logger(__name__)

ITEMS_PER_PAGE = 25


class ProductListWindow(QWidget):
    """
    Product list and management window.
    
    Signals:
        product_selected: Emitted when a product is selected
        add_product_clicked: Emitted when add product is clicked
        edit_product_clicked: Emitted when edit is clicked for a product
        delete_product_clicked: Emitted when delete is clicked for a product
    """

    product_selected = Signal(UUID)
    add_product_clicked = Signal()
    edit_product_clicked = Signal(UUID)
    product_edit_requested = Signal(UUID)
    delete_product_clicked = Signal(UUID)

    def __init__(self, parent: Optional[QWidget] = None):
        """
        Initialize product list window.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.session = get_session()
        self.product_service = ProductService(self.session)
        
        # Data
        self._all_products = []
        self._filtered_products = []
        self._current_page = 0
        self._search_query = ""
        self._selected_category = None
        
        self._setup_ui()
        self._load_products()

    def _setup_ui(self) -> None:
        """Setup UI components."""
        layout = QVBoxLayout()
        layout.setSpacing(theme.spacing.MD)
        layout.setContentsMargins(theme.spacing.LG, theme.spacing.LG, theme.spacing.LG, theme.spacing.LG)
        
        # Header
        header_layout = QHBoxLayout()
        
        title = Heading2("Products")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        # Add button
        add_button = PrimaryButton("+ Add Product", icon_name="add")
        add_button.clicked.connect(self.add_product_clicked.emit)
        header_layout.addWidget(add_button)
        category_button = SecondaryButton("+ Category")
        category_button.clicked.connect(self._add_category)
        header_layout.addWidget(category_button)
        unit_button = SecondaryButton("+ Unit")
        unit_button.clicked.connect(self._add_unit)
        header_layout.addWidget(unit_button)
        
        layout.addLayout(header_layout)
        
        # Search and filter
        filter_layout = QHBoxLayout()
        
        # Search box
        search_label = QLabel("Search:")
        filter_layout.addWidget(search_label)
        
        self.search_input = ValidatedLineEdit()
        self.search_input.setPlaceholderText("Search by name, SKU, or barcode...")
        self.search_input.textChanged.connect(self._on_search_changed)
        filter_layout.addWidget(self.search_input)
        
        # Category filter
        category_label = QLabel("Category:")
        filter_layout.addWidget(category_label)
        
        self.category_combo = QComboBox()
        self.category_combo.addItem("All Categories", None)
        self.category_combo.currentIndexChanged.connect(self._on_category_changed)
        filter_layout.addWidget(self.category_combo)
        
        # Refresh button
        refresh_button = SecondaryButton("Refresh", icon_name="refresh")
        refresh_button.clicked.connect(self._load_products)
        filter_layout.addWidget(refresh_button)
        
        layout.addLayout(filter_layout)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "SKU", "Name", "Category", "Base Unit", "Price", "Stock", "Actions"
        ])
        
        # Configure table
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setMinimumSectionSize(90)
        # Keep enough horizontal room for three readable action buttons.  The
        # table is intentionally wider than the minimum button widths so the
        # labels remain visible when the window is resized.
        self.table.setColumnWidth(6, 390)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(54)
        self.table.itemSelectionChanged.connect(self._on_row_selected)
        
        layout.addWidget(self.table)
        
        # Pagination
        pagination_layout = QHBoxLayout()
        
        # Items info
        self.items_info_label = QLabel()
        pagination_layout.addWidget(self.items_info_label)
        
        pagination_layout.addStretch()
        
        # Previous button
        self.prev_button = SecondaryButton("← Previous")
        self.prev_button.clicked.connect(self._prev_page)
        pagination_layout.addWidget(self.prev_button)
        
        # Page info
        self.page_label = QLabel()
        self.page_label.setMinimumWidth(80)
        pagination_layout.addWidget(self.page_label)
        
        # Next button
        self.next_button = SecondaryButton("Next →")
        self.next_button.clicked.connect(self._next_page)
        pagination_layout.addWidget(self.next_button)
        
        layout.addLayout(pagination_layout)
        
        self.setLayout(layout)

    def _load_products(self) -> None:
        """Load products from database."""
        try:
            self._all_products = self.product_service.get_all_active_products()
            self._load_categories()
            self._apply_filters()
        except Exception as e:
            logger.error(f"Error loading products: {e}")
            # TODO: Show error dialog

    def _load_categories(self) -> None:
        """Load categories into combo box."""
        try:
            categories = self.product_service.get_categories()
            
            self.category_combo.blockSignals(True)
            self.category_combo.clear()
            self.category_combo.addItem("All Categories", None)
            
            for category in categories:
                self.category_combo.addItem(category.name, category.id)
            
            self.category_combo.blockSignals(False)
        except Exception as e:
            logger.error(f"Error loading categories: {e}")

    def _apply_filters(self) -> None:
        """Apply search and category filters."""
        self._filtered_products = self._all_products
        
        # Apply search filter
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
        
        # Apply category filter
        if self._selected_category:
            self._filtered_products = [
                p for p in self._filtered_products
                if p.category_id == self._selected_category
            ]
        
        # Reset to first page
        self._current_page = 0
        self._update_table()

    def _update_table(self) -> None:
        """Update table with current page data."""
        # Calculate pagination
        total_items = len(self._filtered_products)
        total_pages = (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
        
        if total_pages == 0:
            total_pages = 1
        
        # Clamp current page
        if self._current_page >= total_pages:
            self._current_page = total_pages - 1
        
        # Get page data
        start_idx = self._current_page * ITEMS_PER_PAGE
        end_idx = start_idx + ITEMS_PER_PAGE
        page_products = self._filtered_products[start_idx:end_idx]
        
        # Update table
        self.table.setRowCount(len(page_products))
        
        for row_idx, product in enumerate(page_products):
            # SKU
            sku_item = QTableWidgetItem(product.sku)
            self.table.setItem(row_idx, 0, sku_item)
            
            # Name
            name_item = QTableWidgetItem(product.name)
            self.table.setItem(row_idx, 1, name_item)
            
            # Category
            category_name = product.category.name if product.category else "—"
            category_item = QTableWidgetItem(category_name)
            self.table.setItem(row_idx, 2, category_item)
            
            # Base Unit
            base_unit_code = product.base_unit.code if product.base_unit else "—"
            unit_item = QTableWidgetItem(base_unit_code)
            self.table.setItem(row_idx, 3, unit_item)
            
            # Price
            price = self.product_service.get_active_price(product.id)
            price_text = f"NGN {Decimal(str(price.selling_price)):,.2f}" if price else "—"
            price_item = QTableWidgetItem(price_text)
            self.table.setItem(row_idx, 4, price_item)
            
            # Stock
            opening_stock = self.product_service.get_opening_stock(product.id)
            stock_text = f"{opening_stock.quantity_base_unit}" if opening_stock else "—"
            stock_item = QTableWidgetItem(stock_text)
            self.table.setItem(row_idx, 5, stock_item)
            
            # Actions
            actions_widget = self._create_actions_widget(product.id)
            self.table.setCellWidget(row_idx, 6, actions_widget)
        
        # Update pagination info
        self.items_info_label.setText(
            f"Showing {start_idx + 1} to {min(end_idx, total_items)} of {total_items} products"
        )
        
        self.page_label.setText(f"Page {self._current_page + 1} of {total_pages}")
        
        # Update button states
        self.prev_button.setEnabled(self._current_page > 0)
        self.next_button.setEnabled(self._current_page < total_pages - 1)

    def _create_actions_widget(self, product_id: UUID) -> QWidget:
        """Create actions widget for a product row."""
        widget = QWidget()
        widget.setFixedHeight(52)
        layout = QHBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        def make_action(text: str, background: str, width: int) -> QPushButton:
            button = QPushButton(text, widget)
            button.setFixedSize(width, 40)
            button.setCursor(Qt.PointingHandCursor)
            button.setStyleSheet(f"""
                QPushButton {{
                    color: #FFFFFF;
                    background-color: {background};
                    border: none;
                    border-radius: 6px;
                    padding: 4px 8px;
                    font-size: 12px;
                    font-weight: 600;
                }}
                QPushButton:hover {{ background-color: #00A8A8; }}
                QPushButton:pressed {{ background-color: #007F7F; }}
            """)
            return button
        
        # Product details button
        edit_button = make_action("Edit details", "#2D4054", 112)
        edit_button.clicked.connect(lambda: self.product_edit_requested.emit(product_id))
        layout.addWidget(edit_button)

        price_button = make_action("Set price", "#2D4054", 92)
        price_button.clicked.connect(lambda: self.edit_product_clicked.emit(product_id))
        layout.addWidget(price_button)
        
        # Delete button
        delete_button = make_action("Deactivate", "#EF4444", 104)
        delete_button.clicked.connect(lambda: self.delete_product_clicked.emit(product_id))
        layout.addWidget(delete_button)
        
        widget.setLayout(layout)
        return widget

    def _on_search_changed(self, text: str) -> None:
        """Handle search input changed."""
        self._search_query = text
        self._apply_filters()

    def _on_category_changed(self, index: int) -> None:
        """Handle category filter changed."""
        self._selected_category = self.category_combo.currentData()
        self._apply_filters()

    def _on_row_selected(self) -> None:
        """Handle row selection."""
        selected_rows = self.table.selectionModel().selectedRows()
        if selected_rows:
            row = selected_rows[0].row()
            start_idx = self._current_page * ITEMS_PER_PAGE
            product = self._filtered_products[start_idx + row]
            self.product_selected.emit(product.id)

    def _prev_page(self) -> None:
        """Go to previous page."""
        if self._current_page > 0:
            self._current_page -= 1
            self._update_table()

    def _next_page(self) -> None:
        """Go to next page."""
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
