"""
Multi-step product registration form.

Implements a 7-step wizard for complete product registration including
units, prices, and opening stock.
"""

from typing import Optional, List, Dict, Any
from uuid import UUID
from decimal import Decimal
from PySide6.QtWidgets import (
    QWidget, QWizard, QWizardPage, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QComboBox, QTableWidget, QTableWidgetItem, QPushButton,
    QSpinBox, QDoubleSpinBox, QTextEdit, QCheckBox, QHeaderView, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon

from app.core.logger import get_logger
from app.database.connection import get_session
from app.services.product_service import ProductService
from app.services.converters import Converter
from app.services.inventory_service import InventoryService
from app.services.session_service import SessionService
from app.ui.styles.theme import theme
from app.ui.styles.icons import StandardIcons
from app.ui.components.buttons import PrimaryButton, SecondaryButton
from app.ui.components.inputs import ValidatedLineEdit
from app.ui.components.labels import Heading2, Heading3, SecondaryLabel
from app.ui.components.dialogs import ErrorDialog, SuccessDialog

logger = get_logger(__name__)


class ProductInfoPage(QWizardPage):
    """Step 1: Product basic information."""

    def __init__(self):
        """Initialize product info page."""
        super().__init__()
        self.setTitle("Product Information")
        self.setSubTitle("Enter basic product details")
        
        layout = QVBoxLayout()
        
        # Product Name
        name_label = QLabel("Product Name:")
        self.name_input = ValidatedLineEdit()
        self.name_input.setPlaceholderText("e.g., Basmati Rice")
        self.registerField("productName*", self.name_input)
        layout.addWidget(name_label)
        layout.addWidget(self.name_input)
        
        layout.addSpacing(theme.spacing.MD)
        
        # SKU
        sku_label = QLabel("SKU (Stock Keeping Unit):")
        self.sku_input = ValidatedLineEdit()
        self.sku_input.setPlaceholderText("e.g., RICE-001")
        self.registerField("productSKU*", self.sku_input)
        layout.addWidget(sku_label)
        layout.addWidget(self.sku_input)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Barcode
        barcode_label = QLabel("Barcode (Optional):")
        self.barcode_input = ValidatedLineEdit()
        self.barcode_input.setPlaceholderText("e.g., 123456789")
        self.registerField("productBarcode", self.barcode_input)
        layout.addWidget(barcode_label)
        layout.addWidget(self.barcode_input)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Category
        category_label = QLabel("Category:")
        self.category_combo = QComboBox()
        self.registerField("productCategory*", self.category_combo)
        layout.addWidget(category_label)
        layout.addWidget(self.category_combo)
        self.add_category_button = QPushButton("+ Add category")
        self.add_category_button.clicked.connect(lambda: self.add_category_requested.emit())
        layout.addWidget(self.add_category_button)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Description
        desc_label = QLabel("Description (Optional):")
        self.description_input = QTextEdit()
        self.description_input.setPlaceholderText("Product description...")
        self.description_input.setMaximumHeight(80)
        self.registerField("productDescription", self.description_input, "plainText")
        layout.addWidget(desc_label)
        layout.addWidget(self.description_input)
        
        layout.addStretch()
        self.setLayout(layout)

    add_category_requested = Signal()

    def set_categories(self, categories):
        """Set available categories."""
        self.category_combo.clear()
        for category in categories:
            self.category_combo.addItem(category.name, category.id)
        self.category_combo.setPlaceholderText("Select a category")
        self.add_category_button.setText("+ Add category" if categories else "+ Create the first category")
        self.add_category_button.setToolTip("Create a category and refresh this list")


class BaseUnitPage(QWizardPage):
    """Step 2: Select base unit."""

    def __init__(self):
        """Initialize base unit page."""
        super().__init__()
        self.setTitle("Base Unit")
        self.setSubTitle("Select the primary unit for inventory tracking")
        
        layout = QVBoxLayout()
        
        info = SecondaryLabel(
            "The base unit is used for internal inventory tracking and conversions. "
            "All other units will be converted relative to this base unit."
        )
        layout.addWidget(info)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Unit selection
        unit_label = QLabel("Base Unit:")
        self.unit_combo = QComboBox()
        self.registerField("baseUnit*", self.unit_combo)
        layout.addWidget(unit_label)
        layout.addWidget(self.unit_combo)
        
        layout.addStretch()
        self.setLayout(layout)

    def set_units(self, units):
        """Set available units."""
        self.unit_combo.clear()
        for unit in units:
            self.unit_combo.addItem(f"{unit.name} ({unit.code})", unit.id)


class PurchaseUnitsPage(QWizardPage):
    """Step 3: Add purchase units (optional)."""

    def __init__(self):
        """Initialize purchase units page."""
        super().__init__()
        self.setTitle("Purchase Units")
        self.setSubTitle("Add units you use for purchasing (e.g., Carton, Box)")
        
        layout = QVBoxLayout()
        
        info = SecondaryLabel(
            "Define any additional units you use when purchasing this product. "
            "For example, you might buy rice in cartons of 10kg each."
        )
        layout.addWidget(info)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Units table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Unit", "Conversion Ratio", "Remove"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        layout.addWidget(self.table)
        
        # Add button
        add_button = SecondaryButton("+ Add Unit")
        add_button.clicked.connect(self._add_unit_row)
        layout.addWidget(add_button)
        
        layout.addStretch()
        self.setLayout(layout)
        self.units = []

    def _add_unit_row(self):
        """Add a new unit row."""
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        # Unit combo
        unit_combo = QComboBox()
        for unit in self.units:
            unit_combo.addItem(f"{unit.name} ({unit.code})", unit.id)
        self.table.setCellWidget(row, 0, unit_combo)
        
        # Ratio input
        ratio_spin = QDoubleSpinBox()
        ratio_spin.setMinimum(0.001)
        ratio_spin.setMaximum(1000000)
        ratio_spin.setValue(1.0)
        ratio_spin.setDecimals(6)
        self.table.setCellWidget(row, 1, ratio_spin)
        
        # Remove button
        remove_button = SecondaryButton("Remove")
        remove_button.clicked.connect(lambda: self._remove_unit_row(row))
        self.table.setCellWidget(row, 2, remove_button)

    def _remove_unit_row(self, row):
        """Remove a unit row."""
        self.table.removeRow(row)

    def set_units(self, units):
        """Set available units."""
        # Store for adding to rows
        self.units = units

    def get_purchase_units(self) -> List[Dict[str, Any]]:
        """Get purchase units data."""
        result = []
        for row in range(self.table.rowCount()):
            unit_combo = self.table.cellWidget(row, 0)
            ratio_spin = self.table.cellWidget(row, 1)
            
            if unit_combo and ratio_spin:
                unit_id = unit_combo.currentData()
                ratio = Decimal(str(ratio_spin.value()))
                if unit_id and ratio > 0:
                    result.append({"unit_id": unit_id, "ratio": ratio})
        
        return result


class SellingUnitsPage(QWizardPage):
    """Step 4: Add selling units (optional)."""

    def __init__(self):
        """Initialize selling units page."""
        super().__init__()
        self.setTitle("Selling Units")
        self.setSubTitle("Add units you use for selling (e.g., Pack, Bag)")
        
        layout = QVBoxLayout()
        
        info = SecondaryLabel(
            "Define units for selling to customers. "
            "For example, rice might be sold in 1kg packs or 500g bags."
        )
        layout.addWidget(info)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Units table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Unit", "Conversion Ratio", "Remove"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        layout.addWidget(self.table)
        
        # Add button
        add_button = SecondaryButton("+ Add Unit")
        add_button.clicked.connect(self._add_unit_row)
        layout.addWidget(add_button)
        
        layout.addStretch()
        self.setLayout(layout)
        self.units = []

    def _add_unit_row(self):
        """Add a new unit row."""
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        # Unit combo
        unit_combo = QComboBox()
        for unit in self.units:
            unit_combo.addItem(f"{unit.name} ({unit.code})", unit.id)
        self.table.setCellWidget(row, 0, unit_combo)
        
        # Ratio input
        ratio_spin = QDoubleSpinBox()
        ratio_spin.setMinimum(0.001)
        ratio_spin.setMaximum(1000000)
        ratio_spin.setValue(1.0)
        ratio_spin.setDecimals(6)
        self.table.setCellWidget(row, 1, ratio_spin)
        
        # Remove button
        remove_button = SecondaryButton("Remove")
        remove_button.clicked.connect(lambda: self._remove_unit_row(row))
        self.table.setCellWidget(row, 2, remove_button)

    def _remove_unit_row(self, row):
        """Remove a unit row."""
        self.table.removeRow(row)

    def set_units(self, units):
        """Set available units."""
        self.units = units

    def get_selling_units(self) -> List[Dict[str, Any]]:
        """Get selling units data."""
        result = []
        for row in range(self.table.rowCount()):
            unit_combo = self.table.cellWidget(row, 0)
            ratio_spin = self.table.cellWidget(row, 1)
            
            if unit_combo and ratio_spin:
                unit_id = unit_combo.currentData()
                ratio = Decimal(str(ratio_spin.value()))
                if unit_id and ratio > 0:
                    result.append({"unit_id": unit_id, "ratio": ratio})
        
        return result


class UnitPricesPage(QWizardPage):
    """Step 5: Set selling prices for each unit."""

    def __init__(self):
        """Initialize unit prices page."""
        super().__init__()
        self.setTitle("Unit Prices")
        self.setSubTitle("Set selling prices for each unit")
        
        layout = QVBoxLayout()
        
        # Prices table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Unit", "Selling Price", "Minimum Price", "Remove"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        layout.addWidget(self.table)
        
        layout.addStretch()
        self.setLayout(layout)

    def set_units(self, all_units, selected_unit_ids):
        """Set units to show prices for."""
        # Create mapping of unit IDs to unit objects
        self.unit_map = {u.id: u for u in all_units}
        self.selected_unit_ids = list(dict.fromkeys(selected_unit_ids))
        
        # Add rows for each selected unit
        self.table.setRowCount(len(self.selected_unit_ids))
        
        for row, unit_id in enumerate(self.selected_unit_ids):
            unit = self.unit_map.get(unit_id)
            if unit:
                # Unit name
                unit_item = QTableWidgetItem(f"{unit.name} ({unit.code})")
                unit_item.setData(Qt.UserRole, unit_id)
                self.table.setItem(row, 0, unit_item)
                
                # Selling price
                price_spin = QDoubleSpinBox()
                price_spin.setMinimum(0.01)
                price_spin.setMaximum(1000000)
                price_spin.setValue(0)
                price_spin.setDecimals(2)
                price_spin.setMinimumHeight(38)
                self.table.setCellWidget(row, 1, price_spin)
                
                # Minimum price
                min_price_spin = QDoubleSpinBox()
                min_price_spin.setMinimum(0)
                min_price_spin.setMaximum(1000000)
                min_price_spin.setValue(0)
                min_price_spin.setDecimals(2)
                min_price_spin.setMinimumHeight(38)
                self.table.setCellWidget(row, 2, min_price_spin)
                
                # Remove button (not needed for prices, just show unit)
                remove_btn = QLabel("—")
                self.table.setCellWidget(row, 3, remove_btn)

    def get_prices(self) -> List[Dict[str, Any]]:
        """Get prices data."""
        result = []
        for row in range(self.table.rowCount()):
            unit_item = self.table.item(row, 0)
            price_spin = self.table.cellWidget(row, 1)
            
            if unit_item and price_spin:
                unit_id = unit_item.data(Qt.UserRole)
                price = Decimal(str(price_spin.value()))
                if price > 0:
                    result.append({"unit_id": unit_id, "selling_price": price})
        
        return result


class OpeningStockPage(QWizardPage):
    """Step 6: Record opening stock."""

    def __init__(self):
        """Initialize opening stock page."""
        super().__init__()
        self.setTitle("Opening Stock")
        self.setSubTitle("Enter initial inventory")
        
        layout = QVBoxLayout()
        
        info = SecondaryLabel(
            "Enter the starting quantity and cost for inventory valuation."
        )
        layout.addWidget(info)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Quantity
        qty_label = QLabel("Quantity (in base unit):")
        self.quantity_input = QDoubleSpinBox()
        self.quantity_input.setMinimum(0)
        self.quantity_input.setMaximum(999999999)
        self.quantity_input.setDecimals(2)
        self.registerField("openingQuantity", self.quantity_input)
        layout.addWidget(qty_label)
        layout.addWidget(self.quantity_input)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Cost per unit
        cost_label = QLabel("Cost per Base Unit:")
        self.cost_input = QDoubleSpinBox()
        self.cost_input.setMinimum(0.01)
        self.cost_input.setMaximum(999999999)
        self.cost_input.setDecimals(2)
        self.registerField("openingCost", self.cost_input)
        layout.addWidget(cost_label)
        layout.addWidget(self.cost_input)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Total value (calculated)
        total_label = QLabel("Total Value:")
        self.total_value_label = QLabel("0.00")
        self.total_value_label.setStyleSheet(f"font-weight: bold; color: {theme.colors.TEAL};")
        layout.addWidget(total_label)
        layout.addWidget(self.total_value_label)
        
        # Connect signals
        self.quantity_input.valueChanged.connect(self._update_total)
        self.cost_input.valueChanged.connect(self._update_total)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Notes
        notes_label = QLabel("Notes (Optional):")
        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Any notes about opening stock...")
        self.notes_input.setMaximumHeight(80)
        self.registerField("openingNotes", self.notes_input, "plainText")
        layout.addWidget(notes_label)
        layout.addWidget(self.notes_input)
        
        layout.addStretch()
        self.setLayout(layout)

    def _update_total(self):
        """Update total value calculation."""
        qty = Decimal(str(self.quantity_input.value()))
        cost = Decimal(str(self.cost_input.value()))
        total = qty * cost
        self.total_value_label.setText(f"{total:.2f}")


class ReviewPage(QWizardPage):
    """Step 7: Review and confirm."""

    def __init__(self):
        """Initialize review page."""
        super().__init__()
        self.setTitle("Review")
        self.setSubTitle("Review all information before saving")
        
        layout = QVBoxLayout()
        
        # Summary text
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        layout.addWidget(self.summary_text)
        
        layout.addStretch()
        self.setLayout(layout)

    def update_summary(self, data: Dict[str, Any]):
        """Update review summary."""
        summary = f"""
<b>Product Information</b>
Name: {data.get('productName', '—')}
SKU: {data.get('productSKU', '—')}
Barcode: {data.get('productBarcode', '—')}
Category: {data.get('categoryName', '—')}
Description: {data.get('productDescription', '—')}

<b>Units</b>
Base Unit: {data.get('baseUnitName', '—')}
Purchase Units: {data.get('purchaseUnitsCount', 0)}
Selling Units: {data.get('sellingUnitsCount', 0)}

<b>Opening Stock</b>
Quantity: {data.get('openingQuantity', 0)} {data.get('baseUnitCode', '')}
Cost per Unit: {data.get('openingCost', 0)}
Total Value: {data.get('openingTotal', 0)}
        """
        self.summary_text.setHtml(summary)


class ProductRegistrationWizard(QWizard):
    """
    Multi-step product registration wizard.
    
    Signals:
        product_registered: Emitted when product is successfully registered
    """

    product_registered = Signal(UUID)

    def __init__(self, parent: Optional[QWidget] = None):
        """
        Initialize product registration wizard.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.setWindowTitle("Register New Product")
        self.setMinimumWidth(600)
        self.setMinimumHeight(500)
        
        # Services
        self.session = get_session()
        self.product_service = ProductService(self.session)
        self.converter = Converter(self.session)
        
        # Pages
        self.info_page = ProductInfoPage()
        self.addPage(self.info_page)
        self.info_page.add_category_requested.connect(self._create_category)
        
        self.base_unit_page = BaseUnitPage()
        self.addPage(self.base_unit_page)
        
        self.purchase_units_page = PurchaseUnitsPage()
        self.addPage(self.purchase_units_page)
        
        self.selling_units_page = SellingUnitsPage()
        self.addPage(self.selling_units_page)
        
        self.unit_prices_page = UnitPricesPage()
        self.addPage(self.unit_prices_page)
        
        self.opening_stock_page = OpeningStockPage()
        self.addPage(self.opening_stock_page)
        
        self.review_page = ReviewPage()
        self.addPage(self.review_page)
        
        # Load data
        self._load_data()
        
        # Connect signals
        self.finished.connect(self._on_finished)

    def _load_data(self):
        """Load categories and units."""
        try:
            categories = self.product_service.get_categories()
            self.info_page.set_categories(categories)
            
            units = self.product_service.get_units()
            self.base_unit_page.set_units(units)
            self.purchase_units_page.set_units(units)
            self.selling_units_page.set_units(units)
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            self.info_page.category_combo.clear()
            self.info_page.category_combo.addItem("Unable to load categories")
            self.info_page.category_combo.setEnabled(False)

    def _create_category(self):
        """Create a category without leaving the product wizard."""
        from PySide6.QtWidgets import QInputDialog, QMessageBox
        name, accepted = QInputDialog.getText(self, "Create category", "Category name:")
        if not accepted or not name.strip():
            return
        description, accepted = QInputDialog.getText(self, "Create category", "Description (optional):")
        if not accepted:
            return
        try:
            category = self.product_service.create_category(name.strip(), description.strip() or None)
            self._load_data()
            index = self.info_page.category_combo.findData(category.id)
            if index >= 0:
                self.info_page.category_combo.setCurrentIndex(index)
        except Exception as error:
            QMessageBox.warning(self, "Category not saved", str(error))

    def validateCurrentPage(self) -> bool:
        """Validate current page before proceeding."""
        if self.currentId() == 3:  # Leaving selling units: prepare price page
            # Update unit prices page with selected units
            base_unit_id = self.base_unit_page.unit_combo.currentData()
            purchase_units = self.purchase_units_page.get_purchase_units()
            selling_units = self.selling_units_page.get_selling_units()
            
            all_units_data = [{"unit_id": base_unit_id}] + purchase_units + selling_units
            unit_ids = [u["unit_id"] for u in all_units_data]
            
            units = [self.product_service.get_unit(uid) for uid in unit_ids]
            units = [u for u in units if u]
            
            self.unit_prices_page.set_units(units, unit_ids)

        elif self.currentId() == 4:  # Leaving unit prices: require base price
            base_unit_id = self.base_unit_page.unit_combo.currentData()
            prices = self.unit_prices_page.get_prices()
            if not any(price["unit_id"] == base_unit_id for price in prices):
                QMessageBox.warning(self, "Selling price required", "Enter a selling price for the base unit before continuing.")
                return False
        
        elif self.currentId() == 6:  # Review page
            self._update_review_page()
        
        return super().validateCurrentPage()

    def _update_review_page(self):
        """Update review page with all data."""
        base_unit_id = self.base_unit_page.unit_combo.currentData()
        base_unit = self.product_service.get_unit(base_unit_id)
        
        category_id = self.info_page.category_combo.currentData()
        category = self.product_service.get_category(category_id) if category_id else None
        
        purchase_units = self.purchase_units_page.get_purchase_units()
        selling_units = self.selling_units_page.get_selling_units()
        
        qty = Decimal(str(self.opening_stock_page.quantity_input.value()))
        cost = Decimal(str(self.opening_stock_page.cost_input.value()))
        total = qty * cost
        
        data = {
            "productName": self.field("productName"),
            "productSKU": self.field("productSKU"),
            "productBarcode": self.field("productBarcode"),
            "categoryName": category.name if category else "—",
            "productDescription": self.field("productDescription"),
            "baseUnitName": base_unit.name if base_unit else "—",
            "baseUnitCode": base_unit.code if base_unit else "—",
            "purchaseUnitsCount": len(purchase_units),
            "sellingUnitsCount": len(selling_units),
            "openingQuantity": qty,
            "openingCost": cost,
            "openingTotal": total,
        }
        
        self.review_page.update_summary(data)

    def _on_finished(self):
        """Handle wizard finish."""
        if self.result() == QWizard.Accepted:
            try:
                # Create product
                category_id = self.info_page.category_combo.currentData()
                base_unit_id = self.base_unit_page.unit_combo.currentData()
                
                product = self.product_service.register_product(
                    name=self.field("productName"),
                    sku=self.field("productSKU"),
                    category_id=category_id,
                    base_unit_id=base_unit_id,
                    barcode=self.field("productBarcode") or None,
                    description=self.field("productDescription") or None,
                )
                
                # Every sellable product must have at least its base unit.
                purchase_units = self.purchase_units_page.get_purchase_units()
                selling_units = self.selling_units_page.get_selling_units()
                configured_units = purchase_units + selling_units
                unique_units = {}
                for item in configured_units:
                    unique_units[item["unit_id"]] = item
                if base_unit_id not in unique_units:
                    unique_units[base_unit_id] = {"unit_id": base_unit_id, "ratio": Decimal("1")}
                configured_units = list(unique_units.values())

                for unit_data in configured_units:
                    self.product_service.add_unit_to_product(
                        product_id=product.id,
                        unit_id=unit_data["unit_id"],
                        conversion_ratio=unit_data["ratio"],
                    )
                
                # Set prices
                prices = self.unit_prices_page.get_prices()
                product_units = {
                    item.unit_id: item
                    for item in self.product_service.get_product_units(product.id)
                }
                for price_data in prices:
                    self.product_service.set_selling_price(
                        product_id=product.id,
                        selling_price=price_data["selling_price"],
                        product_unit_id=product_units[price_data["unit_id"]].id,
                        minimum_price=price_data.get("minimum_price"),
                    )
                
                # Record opening stock
                qty = Decimal(str(self.opening_stock_page.quantity_input.value()))
                cost = Decimal(str(self.opening_stock_page.cost_input.value()))
                
                if qty > 0:
                    self.product_service.record_opening_stock(
                        product_id=product.id,
                        quantity_base_unit=qty,
                        cost_per_base_unit=cost,
                        notes=self.field("openingNotes") or None,
                    )
                    # Keep the stock ledger in sync with the valuation record
                    # so the product is immediately sellable in POS.
                    InventoryService(self.session).record_opening_stock(
                        product_id=product.id,
                        quantity=qty,
                        unit_id=base_unit_id,
                        notes=self.field("openingNotes") or None,
                        created_by=SessionService.get_current_user_id(),
                    )
                
                self.session.commit()
                
                # Emit signal
                self.product_registered.emit(product.id)
                
                # Show success
                SuccessDialog(
                    "Product Registered",
                    f"Product '{product.name}' (SKU: {product.sku}) has been successfully registered.",
                    self
                ).exec()
                
                logger.info(f"Registered product: {product.sku}")
            
            except Exception as e:
                self.session.rollback()
                logger.error(f"Error registering product: {e}")
                ErrorDialog("Error", f"Failed to register product: {str(e)}", self).exec()

    def closeEvent(self, event):
        """Handle wizard close."""
        self.session.close()
        super().closeEvent(event)
