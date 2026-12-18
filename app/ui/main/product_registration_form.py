"""
Multi-step product registration form.

Implements a 7-step wizard for complete product registration including
units, prices, and opening stock.

Styled to match the Sales History, Products, Orders, Finance and Users pages.
"""

from html import escape
from typing import Optional, List, Dict, Any
from uuid import UUID
from decimal import Decimal
from PySide6.QtWidgets import (
    QAbstractSpinBox, QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QHeaderView,
    QInputDialog, QLabel, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
    QTextEdit, QVBoxLayout, QWidget, QWizard, QWizardPage,
)
from PySide6.QtCore import Qt, Signal

from app.core.logger import get_logger
from app.database.connection import get_session
from app.services.product_service import ProductService
from app.services.converters import Converter
from app.services.inventory_service import InventoryService
from app.services.session_service import SessionService
from app.ui.components.cards import add_soft_shadow
from app.ui.components.inputs import ValidatedLineEdit
from app.ui.components.dialogs import ErrorDialog, SuccessDialog
from app.ui.main.sales_history_window import HISTORY_QSS, _combo_arrow_path

logger = get_logger(__name__)

# Page ids (order of the steps).
PAGE_INFO, PAGE_BASE_UNIT, PAGE_PURCHASE, PAGE_SELLING, PAGE_PRICES, PAGE_STOCK, PAGE_REVIEW = range(7)
TOTAL_STEPS = 7

# Only what Sales History's stylesheet does not already provide.
WIZARD_QSS = """
QWizard, QWizardPage { background-color: #F4F7FC; }

QLabel#stepChip {
    background-color: #EAF1FF; color: #1D4ED8; border-radius: 11px;
    padding: 4px 12px; font-size: 12px; font-weight: 700; letter-spacing: 0.5px;
}
QLabel#wizTitle { font-size: 24px; font-weight: 800; color: #0B1534; }
QLabel#infoText { font-size: 14px; color: #5B6B8C; }
QLabel#totalValue { font-size: 24px; font-weight: 800; color: #0A8F77; }

QLineEdit#wizInput, QDoubleSpinBox#wizSpin {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 0px 14px; min-height: 44px; font-size: 15px; color: #0B1534;
}
QLineEdit#wizInput:hover, QDoubleSpinBox#wizSpin:hover { border: 1px solid #9FB3D9; }
QLineEdit#wizInput:focus, QDoubleSpinBox#wizSpin:focus { border: 2px solid #2563EB; }
QTextEdit#wizText {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 8px 12px; font-size: 15px; color: #0B1534;
}
QTextEdit#wizText:focus { border: 2px solid #2563EB; }
QTextEdit#reviewText { background-color: transparent; border: none; font-size: 15px; color: #0B1534; }

QDoubleSpinBox#cellSpin {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 8px;
    padding: 0px 8px; min-height: 34px; font-size: 14px; color: #0B1534;
}
QDoubleSpinBox#cellSpin:focus { border: 2px solid #2563EB; }
QComboBox#cellCombo {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 8px;
    padding: 0px 10px; min-height: 34px; font-size: 14px; color: #0B1534;
}
QComboBox#cellCombo:focus { border: 2px solid #2563EB; }
QComboBox#cellCombo::drop-down { border: none; width: 28px; }
QComboBox#cellCombo::down-arrow { image: url(__ARROW__); width: 12px; height: 12px; margin-right: 8px; }
QComboBox#cellCombo QAbstractItemView {
    background-color: #FFFFFF; color: #0B1534; border: 1px solid #DCE4F3;
    selection-background-color: #DCE9FF; selection-color: #0B1534; outline: none;
}

QPushButton#wizRemove {
    min-height: 32px; border-radius: 9px; padding: 0px 12px; font-size: 13px; font-weight: 600;
    background-color: #FFF1F2; color: #BE123C; border: 1px solid #FECDD3;
}
QPushButton#wizRemove:hover { background-color: #FFE4E6; }
QPushButton#wizAdd {
    min-height: 40px; border-radius: 10px; padding: 0px 16px; font-size: 14px; font-weight: 600;
    background-color: #EAF1FF; color: #1D4ED8; border: 1px solid #C9DAFF;
}
QPushButton#wizAdd:hover { background-color: #DCE9FF; border: 1px solid #9FB8F5; }
"""


# --------------------------------------------------------------- helpers --

def _label(text: str, object_name: str, wrap: bool = False) -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    label.setWordWrap(wrap)
    return label


def _button(text: str, object_name: str) -> QPushButton:
    button = QPushButton(text)
    button.setObjectName(object_name)
    button.setCursor(Qt.PointingHandCursor)
    return button


def _combo(object_name: str = "historyCombo") -> QComboBox:
    combo = QComboBox()
    combo.setObjectName(object_name)
    return combo


def _money_spin(minimum: float = 0.0, maximum: float = 999999999, prefix: str = "NGN ",
                object_name: str = "wizSpin") -> QDoubleSpinBox:
    spin = QDoubleSpinBox()
    spin.setObjectName(object_name)
    spin.setDecimals(2)
    spin.setRange(minimum, maximum)
    spin.setPrefix(prefix)
    spin.setGroupSeparatorShown(True)
    spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
    spin.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    return spin


def _make_table(headers, fixed_widths: dict, stretch_col: int) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setObjectName("historyTable")
    table.setHorizontalHeaderLabels(headers)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    table.setWordWrap(False)
    table.setFrameShape(QFrame.NoFrame)
    table.setFocusPolicy(Qt.NoFocus)
    table.setSelectionMode(QTableWidget.NoSelection)
    table.setEditTriggers(QTableWidget.NoEditTriggers)
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(56)
    header = table.horizontalHeader()
    header.setHighlightSections(False)
    header.setSectionResizeMode(stretch_col, QHeaderView.Stretch)
    for column, width in fixed_widths.items():
        header.setSectionResizeMode(column, QHeaderView.Fixed)
        table.setColumnWidth(column, width)
    return table


class WizardStepPage(QWizardPage):
    """Base page: step chip, title, subtitle and a white card to hold the form."""

    def __init__(self, step: int, title: str, subtitle: str):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 4, 8, 4)
        outer.setSpacing(12)

        chip_row = QHBoxLayout()
        chip_row.addWidget(_label(f"STEP {step} OF {TOTAL_STEPS}", "stepChip"))
        chip_row.addStretch()
        outer.addLayout(chip_row)
        outer.addWidget(_label(title, "wizTitle"))
        outer.addWidget(_label(subtitle, "pageSubtitle"))

        card = QFrame()
        card.setObjectName("panel")
        add_soft_shadow(card, 22, 5, 26)
        self.body = QVBoxLayout(card)
        self.body.setContentsMargins(22, 20, 22, 20)
        self.body.setSpacing(8)
        outer.addWidget(card, 1)

    def add_field(self, caption: str, widget: QWidget, hint: Optional[str] = None) -> None:
        self.body.addWidget(_label(caption, "fieldCaption"))
        self.body.addWidget(widget)
        if hint:
            self.body.addWidget(_label(hint, "hint", wrap=True))
        self.body.addSpacing(8)


# ---------------------------------------------------------------- step 1 --

class ProductInfoPage(WizardStepPage):
    """Step 1: Product basic information."""

    add_category_requested = Signal()

    def __init__(self):
        super().__init__(1, "Product Information", "Enter basic product details")

        self.name_input = ValidatedLineEdit()
        self.name_input.setObjectName("wizInput")
        self.name_input.setPlaceholderText("e.g., Basmati Rice")
        self.registerField("productName*", self.name_input)
        self.add_field("Product name", self.name_input)

        self.sku_input = ValidatedLineEdit()
        self.sku_input.setObjectName("wizInput")
        self.sku_input.setPlaceholderText("e.g., RICE-001")
        self.registerField("productSKU*", self.sku_input)
        self.add_field("SKU (Stock Keeping Unit)", self.sku_input)

        self.barcode_input = ValidatedLineEdit()
        self.barcode_input.setObjectName("wizInput")
        self.barcode_input.setPlaceholderText("e.g., 123456789")
        self.registerField("productBarcode", self.barcode_input)
        self.add_field("Barcode (optional)", self.barcode_input)

        self.category_combo = _combo()
        self.registerField("productCategory*", self.category_combo)
        self.body.addWidget(_label("Category", "fieldCaption"))
        self.body.addWidget(self.category_combo)
        self.add_category_button = _button("+ Add category", "linkButton")
        self.add_category_button.clicked.connect(lambda: self.add_category_requested.emit())
        self.body.addWidget(self.add_category_button, 0, Qt.AlignLeft)
        self.body.addSpacing(8)

        self.description_input = QTextEdit()
        self.description_input.setObjectName("wizText")
        self.description_input.setPlaceholderText("Product description...")
        self.description_input.setMaximumHeight(90)
        self.registerField("productDescription", self.description_input, "plainText")
        self.add_field("Description (optional)", self.description_input)

        self.body.addStretch()

    def set_categories(self, categories):
        """Set available categories."""
        self.category_combo.clear()
        for category in categories:
            self.category_combo.addItem(category.name, category.id)
        self.category_combo.setPlaceholderText("Select a category")
        self.add_category_button.setText("+ Add category" if categories else "+ Create the first category")
        self.add_category_button.setToolTip("Create a category and refresh this list")


# ---------------------------------------------------------------- step 2 --

class BaseUnitPage(WizardStepPage):
    """Step 2: Select base unit."""

    def __init__(self):
        super().__init__(2, "Base Unit", "Select the primary unit for inventory tracking")

        self.body.addWidget(_label(
            "The base unit is used for internal inventory tracking and conversions. "
            "All other units will be converted relative to this base unit.",
            "infoText", wrap=True,
        ))
        self.body.addSpacing(10)

        self.unit_combo = _combo()
        self.registerField("baseUnit*", self.unit_combo)
        self.add_field("Base unit", self.unit_combo)
        self.body.addStretch()

    def set_units(self, units):
        """Set available units."""
        self.unit_combo.clear()
        for unit in units:
            self.unit_combo.addItem(f"{unit.name} ({unit.code})", unit.id)


# ------------------------------------------------------------- steps 3-4 --

class UnitsTablePage(WizardStepPage):
    """Shared page for optional extra units (purchase or selling)."""

    def __init__(self, step: int, title: str, subtitle: str, info: str):
        super().__init__(step, title, subtitle)
        self.units = []

        self.body.addWidget(_label(info, "infoText", wrap=True))
        self.body.addWidget(_label(
            "Ratio = how many base units are in one of this unit "
            "(for example, 1 carton = 10 kg, so the ratio is 10).",
            "hint", wrap=True,
        ))
        self.body.addSpacing(6)

        self.table = _make_table(["UNIT", "CONVERSION RATIO", ""], {1: 220, 2: 110}, 0)
        self.body.addWidget(self.table, 1)

        self.empty_hint = _label("No extra units added. This step is optional.", "hint")
        self.body.addWidget(self.empty_hint)

        add_button = _button("+ Add Unit", "wizAdd")
        add_button.clicked.connect(self._add_unit_row)
        self.body.addWidget(add_button, 0, Qt.AlignLeft)

    def set_units(self, units):
        """Set available units."""
        self.units = units

    def _add_unit_row(self):
        if not self.units:
            QMessageBox.information(self, "No units available", "Create a unit first (+ Unit on the Products page).")
            return
        row = self.table.rowCount()
        self.table.insertRow(row)

        unit_combo = _combo("cellCombo")
        for unit in self.units:
            unit_combo.addItem(f"{unit.name} ({unit.code})", unit.id)
        self.table.setCellWidget(row, 0, unit_combo)

        ratio_spin = _money_spin(0.001, 1000000, prefix="", object_name="cellSpin")
        ratio_spin.setDecimals(6)
        ratio_spin.setValue(1.0)
        self.table.setCellWidget(row, 1, ratio_spin)

        remove_button = _button("Remove", "wizRemove")
        remove_button.clicked.connect(self._remove_clicked)
        self.table.setCellWidget(row, 2, remove_button)
        self._refresh_hint()

    def _remove_clicked(self):
        """Remove the row whose Remove button was clicked (row numbers shift after removals)."""
        button = self.sender()
        for row in range(self.table.rowCount()):
            if self.table.cellWidget(row, 2) is button:
                self.table.removeRow(row)
                break
        self._refresh_hint()

    def _refresh_hint(self):
        self.empty_hint.setVisible(self.table.rowCount() == 0)

    def get_units(self) -> List[Dict[str, Any]]:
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


class PurchaseUnitsPage(UnitsTablePage):
    """Step 3: Add purchase units (optional)."""

    def __init__(self):
        super().__init__(
            3, "Purchase Units", "Add units you use for purchasing (e.g., Carton, Box)",
            "Define any additional units you use when purchasing this product. "
            "For example, you might buy rice in cartons of 10kg each.",
        )

    def get_purchase_units(self) -> List[Dict[str, Any]]:
        return self.get_units()


class SellingUnitsPage(UnitsTablePage):
    """Step 4: Add selling units (optional)."""

    def __init__(self):
        super().__init__(
            4, "Selling Units", "Add units you use for selling (e.g., Pack, Bag)",
            "Define units for selling to customers. "
            "For example, rice might be sold in 1kg packs or 500g bags.",
        )

    def get_selling_units(self) -> List[Dict[str, Any]]:
        return self.get_units()


# ---------------------------------------------------------------- step 5 --

class UnitPricesPage(WizardStepPage):
    """Step 5: Set selling prices for each unit."""

    def __init__(self):
        super().__init__(5, "Unit Prices", "Set selling prices for each unit")
        self.unit_map = {}
        self.selected_unit_ids = []

        self.body.addWidget(_label(
            "A selling price for the base unit is required. "
            "Leave other units at 0 if you do not sell by them. "
            "The minimum price is optional.",
            "infoText", wrap=True,
        ))
        self.body.addSpacing(6)

        self.table = _make_table(["UNIT", "SELLING PRICE", "MINIMUM PRICE"], {1: 210, 2: 210}, 0)
        self.body.addWidget(self.table, 1)

    def set_units(self, all_units, selected_unit_ids, base_unit_id=None):
        """Set units to show prices for (keeps prices already typed for units still listed)."""
        previous = {}
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            selling = self.table.cellWidget(row, 1)
            minimum = self.table.cellWidget(row, 2)
            if item and selling and minimum:
                previous[item.data(Qt.UserRole)] = (selling.value(), minimum.value())

        self.unit_map = {u.id: u for u in all_units}
        self.selected_unit_ids = list(dict.fromkeys(selected_unit_ids))
        self.table.setRowCount(len(self.selected_unit_ids))

        for row, unit_id in enumerate(self.selected_unit_ids):
            unit = self.unit_map.get(unit_id)
            if not unit:
                continue
            suffix = "   · base unit" if unit_id == base_unit_id else ""
            unit_item = QTableWidgetItem(f"{unit.name} ({unit.code}){suffix}")
            unit_item.setData(Qt.UserRole, unit_id)
            unit_item.setTextAlignment(int(Qt.AlignLeft | Qt.AlignVCenter))
            self.table.setItem(row, 0, unit_item)

            price_spin = _money_spin(0, 1000000, object_name="cellSpin")
            min_price_spin = _money_spin(0, 1000000, object_name="cellSpin")
            if unit_id in previous:
                price_spin.setValue(previous[unit_id][0])
                min_price_spin.setValue(previous[unit_id][1])
            self.table.setCellWidget(row, 1, price_spin)
            self.table.setCellWidget(row, 2, min_price_spin)

    def get_prices(self) -> List[Dict[str, Any]]:
        """Get prices data (rows left at 0 are ignored)."""
        result = []
        for row in range(self.table.rowCount()):
            unit_item = self.table.item(row, 0)
            price_spin = self.table.cellWidget(row, 1)
            min_spin = self.table.cellWidget(row, 2)
            if unit_item and price_spin:
                price = Decimal(str(price_spin.value()))
                if price > 0:
                    minimum = Decimal(str(min_spin.value())) if min_spin else Decimal("0")
                    result.append({
                        "unit_id": unit_item.data(Qt.UserRole),
                        "selling_price": price,
                        "minimum_price": minimum if minimum > 0 else None,
                    })
        return result


# ---------------------------------------------------------------- step 6 --

class OpeningStockPage(WizardStepPage):
    """Step 6: Record opening stock."""

    def __init__(self):
        super().__init__(6, "Opening Stock", "Enter initial inventory")

        self.body.addWidget(_label(
            "Enter the starting quantity and cost for inventory valuation. "
            "Leave the quantity at 0 if you have no stock yet.",
            "infoText", wrap=True,
        ))
        self.body.addSpacing(10)

        self.quantity_input = _money_spin(0, 999999999, prefix="")
        self.registerField("openingQuantity", self.quantity_input)
        self.add_field("Quantity (in base unit)", self.quantity_input)

        self.cost_input = _money_spin(0.01, 999999999)
        self.registerField("openingCost", self.cost_input)
        self.add_field("Cost per base unit", self.cost_input)

        self.body.addWidget(_label("Total value", "fieldCaption"))
        self.total_value_label = _label("NGN 0.00", "totalValue")
        self.body.addWidget(self.total_value_label)
        self.body.addSpacing(8)

        self.quantity_input.valueChanged.connect(self._update_total)
        self.cost_input.valueChanged.connect(self._update_total)
        self._update_total()

        self.notes_input = QTextEdit()
        self.notes_input.setObjectName("wizText")
        self.notes_input.setPlaceholderText("Any notes about opening stock...")
        self.notes_input.setMaximumHeight(80)
        self.registerField("openingNotes", self.notes_input, "plainText")
        self.add_field("Notes (optional)", self.notes_input)

        self.body.addStretch()

    def _update_total(self):
        qty = Decimal(str(self.quantity_input.value()))
        cost = Decimal(str(self.cost_input.value()))
        self.total_value_label.setText(f"NGN {qty * cost:,.2f}")


# ---------------------------------------------------------------- step 7 --

class ReviewPage(WizardStepPage):
    """Step 7: Review and confirm."""

    def __init__(self):
        super().__init__(7, "Review", "Review all information before saving")
        self.summary_text = QTextEdit()
        self.summary_text.setObjectName("reviewText")
        self.summary_text.setReadOnly(True)
        self.summary_text.setFrameShape(QFrame.NoFrame)
        self.body.addWidget(self.summary_text, 1)

    @staticmethod
    def _section(title: str, rows) -> str:
        lines = "".join(
            f"<tr><td style='color:#5B6B8C; padding:3px 28px 3px 0;'>{escape(str(label))}</td>"
            f"<td style='font-weight:600; color:#0B1534;'>{escape(str(value)).replace(chr(10), '<br>')}</td></tr>"
            for label, value in rows
        )
        return (
            f"<p style='font-size:12px; font-weight:700; color:#1D4ED8; margin:14px 0 2px 0;'>"
            f"{escape(title.upper())}</p><table>{lines}</table>"
        )

    def update_summary(self, data: Dict[str, Any]):
        """Update review summary."""
        qty = data.get("openingQuantity", 0)
        cost = data.get("openingCost", 0)
        total = data.get("openingTotal", 0)
        price_rows = [
            (name, f"NGN {selling:,.2f}" + (f"   (min NGN {minimum:,.2f})" if minimum else ""))
            for name, selling, minimum in data.get("prices", [])
        ] or [("No prices set", "—")]

        html = (
            self._section("Product information", [
                ("Name", data.get("productName") or "—"),
                ("SKU", data.get("productSKU") or "—"),
                ("Barcode", data.get("productBarcode") or "—"),
                ("Category", data.get("categoryName") or "—"),
                ("Description", data.get("productDescription") or "—"),
            ])
            + self._section("Units", [
                ("Base unit", data.get("baseUnitName", "—")),
                ("Purchase units", data.get("purchaseUnitsCount", 0)),
                ("Selling units", data.get("sellingUnitsCount", 0)),
            ])
            + self._section("Selling prices", price_rows)
            + self._section("Opening stock", [
                ("Quantity", f"{qty:,.2f} {data.get('baseUnitCode', '')}".strip()),
                ("Cost per unit", f"NGN {cost:,.2f}"),
                ("Total value", f"NGN {total:,.2f}"),
            ])
        )
        self.summary_text.setHtml(html)


# ---------------------------------------------------------------- wizard --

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
        self.setMinimumSize(760, 680)
        self.setWizardStyle(QWizard.ClassicStyle)
        self.setStyleSheet(
            HISTORY_QSS.replace("__ARROW__", _combo_arrow_path())
            + WIZARD_QSS.replace("__ARROW__", _combo_arrow_path())
        )

        # Services
        self.session = get_session()
        self.product_service = ProductService(self.session)
        self.converter = Converter(self.session)

        # Pages
        self.info_page = ProductInfoPage()
        self.info_page.add_category_requested.connect(self._create_category)
        self.base_unit_page = BaseUnitPage()
        self.purchase_units_page = PurchaseUnitsPage()
        self.selling_units_page = SellingUnitsPage()
        self.unit_prices_page = UnitPricesPage()
        self.opening_stock_page = OpeningStockPage()
        self.review_page = ReviewPage()
        for page_id, page in (
            (PAGE_INFO, self.info_page), (PAGE_BASE_UNIT, self.base_unit_page),
            (PAGE_PURCHASE, self.purchase_units_page), (PAGE_SELLING, self.selling_units_page),
            (PAGE_PRICES, self.unit_prices_page), (PAGE_STOCK, self.opening_stock_page),
            (PAGE_REVIEW, self.review_page),
        ):
            self.setPage(page_id, page)

        self._style_buttons()

        # Load data
        self._load_data()

        # Connect signals
        self.currentIdChanged.connect(self._on_page_changed)
        self.finished.connect(self._on_finished)

    def _style_buttons(self) -> None:
        """Give the wizard's navigation buttons the same look as the rest of the app."""
        self.setButtonText(QWizard.BackButton, "← Back")
        self.setButtonText(QWizard.NextButton, "Next →")
        self.setButtonText(QWizard.FinishButton, "Save Product")
        self.setButtonText(QWizard.CancelButton, "Cancel")
        for which, name in (
            (QWizard.BackButton, "btnOutline"), (QWizard.NextButton, "btnPrimary"),
            (QWizard.FinishButton, "btnSuccess"), (QWizard.CancelButton, "btnOutline"),
        ):
            button = self.button(which)
            button.setObjectName(name)
            button.setCursor(Qt.PointingHandCursor)
            button.setMinimumWidth(120)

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

    # ------------------------------------------------------------ navigation --

    def _on_page_changed(self, page_id: int) -> None:
        """Prepare pages that depend on earlier answers as they are shown."""
        if page_id == PAGE_PRICES:
            self._prepare_prices_page()
        elif page_id == PAGE_REVIEW:
            self._update_review_page()

    def _prepare_prices_page(self) -> None:
        base_unit_id = self.base_unit_page.unit_combo.currentData()
        purchase_units = self.purchase_units_page.get_purchase_units()
        selling_units = self.selling_units_page.get_selling_units()

        unit_ids = [base_unit_id] + [u["unit_id"] for u in purchase_units + selling_units]
        units = [self.product_service.get_unit(uid) for uid in unit_ids]
        units = [u for u in units if u]
        self.unit_prices_page.set_units(units, unit_ids, base_unit_id)

    def validateCurrentPage(self) -> bool:
        """Validate current page before proceeding."""
        if self.currentId() == PAGE_PRICES:  # Leaving unit prices: require base price
            base_unit_id = self.base_unit_page.unit_combo.currentData()
            prices = self.unit_prices_page.get_prices()
            if not any(price["unit_id"] == base_unit_id for price in prices):
                QMessageBox.warning(
                    self, "Selling price required",
                    "Enter a selling price for the base unit before continuing.",
                )
                return False
            for price in prices:
                minimum = price.get("minimum_price")
                if minimum is not None and minimum > price["selling_price"]:
                    QMessageBox.warning(
                        self, "Minimum price too high",
                        "A minimum price cannot be higher than its selling price.",
                    )
                    return False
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

        prices = []
        for price in self.unit_prices_page.get_prices():
            unit = self.unit_prices_page.unit_map.get(price["unit_id"])
            name = f"{unit.name} ({unit.code})" if unit else "Unit"
            prices.append((name, price["selling_price"], price.get("minimum_price")))

        data = {
            "productName": self.field("productName"),
            "productSKU": self.field("productSKU"),
            "productBarcode": self.field("productBarcode"),
            "categoryName": category.name if category else "—",
            "productDescription": self.field("productDescription"),
            "baseUnitName": base_unit.name if base_unit else "—",
            "baseUnitCode": base_unit.code if base_unit else "",
            "purchaseUnitsCount": len(purchase_units),
            "sellingUnitsCount": len(selling_units),
            "prices": prices,
            "openingQuantity": qty,
            "openingCost": cost,
            "openingTotal": total,
        }

        self.review_page.update_summary(data)

    # ----------------------------------------------------------------- save --

    def _on_finished(self, *_args):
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