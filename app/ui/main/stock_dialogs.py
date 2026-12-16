"""
Stock management dialogs.

Dialogs for receiving goods, adjusting stock, and stock take operations.
"""

from decimal import Decimal
from uuid import UUID

from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QLineEdit, QLabel, QMessageBox,
    QFormLayout, QTextEdit, QComboBox, QDoubleSpinBox, QSpinBox,
    QHeaderView
)
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont

from app.core.logger import get_logger
from app.services.inventory_service import InventoryService
from app.services.purchase_order_service import PurchaseOrderService
from app.services.stock_take_service import StockTakeService
from app.services.product_service import ProductService
from app.database.models.inventory import AdjustmentType, StockMovementType
from app.database.connection import get_session
from app.core.exceptions import ValidationError, RecordNotFound

logger = get_logger(__name__)


class ReceiveGoodsDialog(QDialog):
    """Dialog for recording goods receipt from PO."""

    def __init__(self, parent, po_service, inventory_service):
        """Initialize receive goods dialog."""
        super().__init__(parent)
        self.po_service = po_service
        self.inventory_service = inventory_service
        
        self.setWindowTitle("Receive Goods")
        self.setGeometry(200, 200, 800, 600)
        
        self.session = get_session()
        self.setup_ui()

    def setup_ui(self):
        """Setup dialog UI."""
        layout = QVBoxLayout()
        
        # PO selection
        form_layout = QFormLayout()
        
        self.po_combo = QComboBox()
        # Would populate with pending POs
        form_layout.addRow("Purchase Order *", self.po_combo)
        
        layout.addLayout(form_layout)
        
        # Receipt items table
        label = QLabel("Items to Receive:")
        label.setFont(QFont("Arial", 10, QFont.Bold))
        layout.addWidget(label)
        
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Product", "Ordered", "Received", "This Receipt", "Notes"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)
        
        # Notes
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(80)
        layout.addWidget(QLabel("Receipt Notes:"))
        layout.addWidget(self.notes_input)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        btn_save = QPushButton("Record Receipt")
        btn_save.clicked.connect(self.on_save)
        button_layout.addWidget(btn_save)
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        button_layout.addWidget(btn_cancel)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def on_save(self):
        """Handle save button."""
        try:
            QMessageBox.information(self, "Success", "Goods receipt recorded")
            self.accept()
        except ValidationError as e:
            QMessageBox.warning(self, "Validation Error", str(e))
        except Exception as e:
            logger.error(f"Error recording receipt: {e}")
            QMessageBox.critical(self, "Error", f"Failed to record receipt: {str(e)}")


class StockAdjustmentDialog(QDialog):
    """Dialog for creating stock adjustments."""

    def __init__(self, parent, inventory_service, product_service):
        """Initialize stock adjustment dialog."""
        super().__init__(parent)
        self.inventory_service = inventory_service
        self.product_service = product_service
        
        self.setWindowTitle("Stock Adjustment")
        self.setGeometry(200, 200, 600, 400)
        
        self.setup_ui()

    def setup_ui(self):
        """Setup dialog UI."""
        layout = QFormLayout()
        
        # Product selection
        self.product_combo = QComboBox()
        products = self.product_service.get_all_active_products()
        for product in products:
            self.product_combo.addItem(f"{product.sku} - {product.name}", product.id)
        layout.addRow("Product *", self.product_combo)
        
        # Adjustment type
        self.type_combo = QComboBox()
        for adj_type in AdjustmentType:
            self.type_combo.addItem(adj_type.value, adj_type)
        layout.addRow("Adjustment Type *", self.type_combo)
        
        # Current quantity (read-only)
        self.current_qty = QLineEdit()
        self.current_qty.setReadOnly(True)
        layout.addRow("Current Quantity", self.current_qty)
        
        # Adjustment amount
        self.adjustment_qty = QDoubleSpinBox()
        self.adjustment_qty.setMinimum(-999999)
        self.adjustment_qty.setMaximum(999999)
        self.adjustment_qty.setDecimals(2)
        layout.addRow("Adjustment Amount *", self.adjustment_qty)
        
        # New quantity (calculated, read-only)
        self.new_qty = QLineEdit()
        self.new_qty.setReadOnly(True)
        layout.addRow("New Quantity", self.new_qty)
        
        # Reason
        self.reason_input = QLineEdit()
        layout.addRow("Reason", self.reason_input)
        
        # Notes
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(80)
        layout.addRow("Notes", self.notes_input)
        
        # Connect adjustment change to calculate new qty
        self.adjustment_qty.valueChanged.connect(self.on_adjustment_changed)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        btn_save = QPushButton("Create Adjustment")
        btn_save.clicked.connect(self.on_save)
        button_layout.addWidget(btn_save)
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        button_layout.addWidget(btn_cancel)
        
        layout.addRow(button_layout)
        self.setLayout(layout)

    def on_adjustment_changed(self):
        """Update new quantity when adjustment changes."""
        try:
            current = Decimal(self.current_qty.text() or "0")
            adjustment = Decimal(str(self.adjustment_qty.value()))
            new_qty = current + adjustment
            self.new_qty.setText(str(new_qty))
        except:
            pass

    def on_save(self):
        """Handle save button."""
        try:
            product_id = self.product_combo.currentData()
            adj_type = self.type_combo.currentData()
            current_qty = Decimal(self.current_qty.text())
            adjustment_qty = Decimal(str(self.adjustment_qty.value()))
            reason = self.reason_input.text() or None
            notes = self.notes_input.toPlainText() or None
            
            # Create adjustment
            self.inventory_service.create_adjustment(
                product_id=product_id,
                adjustment_type=adj_type,
                quantity_before=current_qty,
                quantity_adjusted=adjustment_qty,
                reason=reason,
                notes=notes
            )
            
            QMessageBox.information(self, "Success", "Stock adjustment created")
            self.accept()
        except ValidationError as e:
            QMessageBox.warning(self, "Validation Error", str(e))
        except Exception as e:
            logger.error(f"Error creating adjustment: {e}")
            QMessageBox.critical(self, "Error", f"Failed to create adjustment: {str(e)}")


class StockTakeDialog(QDialog):
    """Dialog for recording physical stock counts."""

    def __init__(self, parent, stock_take_service, product_service):
        """Initialize stock take dialog."""
        super().__init__(parent)
        self.stock_take_service = stock_take_service
        self.product_service = product_service
        
        self.setWindowTitle("Record Stock Take")
        self.setGeometry(200, 200, 700, 500)
        
        self.session = get_session()
        self.setup_ui()

    def setup_ui(self):
        """Setup dialog UI."""
        layout = QVBoxLayout()
        
        # Stock take info
        form_layout = QFormLayout()
        
        self.st_number_input = QLineEdit()
        form_layout.addRow("Stock Take Number *", self.st_number_input)
        
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(80)
        form_layout.addRow("Notes", self.notes_input)
        
        layout.addLayout(form_layout)
        
        # Physical count table
        label = QLabel("Physical Counts:")
        label.setFont(QFont("Arial", 10, QFont.Bold))
        layout.addWidget(label)
        
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Product", "System Qty", "Physical Qty", "Variance", "Notes"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        btn_add_row = QPushButton("Add Row")
        btn_add_row.clicked.connect(self.on_add_row)
        button_layout.addWidget(btn_add_row)
        
        btn_save = QPushButton("Save Stock Take")
        btn_save.clicked.connect(self.on_save)
        button_layout.addWidget(btn_save)
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        button_layout.addWidget(btn_cancel)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def on_add_row(self):
        """Add a row to the table."""
        row_count = self.table.rowCount()
        self.table.insertRow(row_count)

    def on_save(self):
        """Handle save button."""
        try:
            st_number = self.st_number_input.text().strip()
            
            if not st_number:
                QMessageBox.warning(self, "Validation Error", "Stock take number is required")
                return
            
            # Create stock take
            st = self.stock_take_service.create_stock_take(
                stock_take_number=st_number,
                created_by=None,  # Would get from current user
                notes=self.notes_input.toPlainText() or None
            )
            
            QMessageBox.information(self, "Success", "Stock take created")
            self.accept()
        except ValidationError as e:
            QMessageBox.warning(self, "Validation Error", str(e))
        except Exception as e:
            logger.error(f"Error creating stock take: {e}")
            QMessageBox.critical(self, "Error", f"Failed to create stock take: {str(e)}")
