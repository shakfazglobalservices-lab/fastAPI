"""
Purchase order creation and management form.

Handles PO creation, item addition, receipt recording, and status workflow.
"""

from decimal import Decimal
from datetime import datetime
from typing import Optional
from uuid import UUID

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QLineEdit, QLabel, QMessageBox,
    QDialog, QFormLayout, QTextEdit, QComboBox, QSpinBox, QDateEdit,
    QDoubleSpinBox, QHeaderView, QListWidget
)
from PySide6.QtCore import Qt, Signal, QDate
from PySide6.QtGui import QFont

from app.core.logger import get_logger
from app.services.purchase_order_service import PurchaseOrderService
from app.services.supplier_service import SupplierService
from app.services.product_service import ProductService
from app.database.connection import get_session
from app.database.models.inventory import PurchaseOrderStatus, PurchaseOrder
from app.database.models.product import Product, ProductUnit
from app.services.session_service import SessionService
from app.core.exceptions import ValidationError, RecordNotFound
from app.ui.main.sales_history_window import HISTORY_QSS

logger = get_logger(__name__)


class PurchaseOrderWindow(QMainWindow):
    """
    Purchase order main window.
    
    Displays list of purchase orders with create, view, edit, receive operations.
    """
    
    po_created = Signal()
    po_updated = Signal()

    def __init__(self):
        """Initialize purchase order window."""
        super().__init__()
        self.setWindowTitle("Supplies")
        self.setGeometry(100, 100, 1200, 700)
        
        self.session = get_session()
        self.po_service = PurchaseOrderService(self.session)
        self.supplier_service = SupplierService(self.session)
        self.product_service = ProductService(self.session)
        
        self.user_id = SessionService.get_current_user_id()
        self.setup_ui()
        self.load_purchase_orders()

    def setup_ui(self):
        """Setup UI components."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        central_widget.setStyleSheet(HISTORY_QSS)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(24, 20, 24, 24)
        title = QLabel("Supplies")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Record supplier orders and track received stock")
        subtitle.setObjectName("pageSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        central_widget.setLayout(layout)
        
        # Filter bar
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Status:"))
        
        self.status_filter = QComboBox()
        self.status_filter.addItem("All", None)
        self.status_filter.addItem("Draft", "draft")
        self.status_filter.addItem("Submitted", "submitted")
        self.status_filter.addItem("Confirmed", "confirmed")
        self.status_filter.addItem("Partially Received", "partially_received")
        self.status_filter.addItem("Received", "received")
        self.status_filter.currentIndexChanged.connect(self.load_purchase_orders)
        filter_layout.addWidget(self.status_filter)
        
        filter_layout.addStretch()
        
        btn_new = QPushButton("New PO")
        btn_new.setObjectName("btnPrimary")
        btn_new.clicked.connect(self.on_new_po)
        filter_layout.addWidget(btn_new)
        
        layout.addLayout(filter_layout)
        
        # PO table
        self.table = QTableWidget()
        self.table.setObjectName("historyTable")
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "PO Number", "Supplier", "Status", "Order Date", "Total", "Received", "Actions"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        layout.addWidget(self.table)

        # Buttons
        button_layout = QHBoxLayout()
        
        self.btn_view = QPushButton("View")
        self.btn_view.setObjectName("btnOutline")
        self.btn_view.clicked.connect(self.on_view_po)
        self.btn_view.setEnabled(False)
        button_layout.addWidget(self.btn_view)
        
        self.btn_edit = QPushButton("Edit")
        self.btn_edit.setObjectName("btnOutline")
        self.btn_edit.clicked.connect(self.on_edit_po)
        self.btn_edit.setEnabled(False)
        button_layout.addWidget(self.btn_edit)
        
        self.btn_receive = QPushButton("Record Receipt")
        self.btn_receive.setObjectName("btnSuccess")
        self.btn_receive.clicked.connect(self.on_receive_po)
        self.btn_receive.setEnabled(False)
        button_layout.addWidget(self.btn_receive)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)

    def load_purchase_orders(self):
        """Load purchase orders."""
        try:
            query = self.session.query(PurchaseOrder).order_by(PurchaseOrder.order_date.desc())
            selected = self.status_filter.currentData()
            if selected:
                query = query.filter(PurchaseOrder.status == PurchaseOrderStatus(selected))
            pos = query.limit(500).all()
            self.populate_table(pos)
        except Exception as e:
            logger.error(f"Error loading POs: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load POs: {str(e)}")

    def populate_table(self, pos_list):
        """Populate table with POs."""
        self.table.setRowCount(len(pos_list))
        
        for row, po in enumerate(pos_list):
            self.table.setItem(row, 0, QTableWidgetItem(po.po_number))
            self.table.setItem(row, 1, QTableWidgetItem(po.supplier.name if po.supplier else ""))
            self.table.setItem(row, 2, QTableWidgetItem(po.status.value if po.status else ""))
            self.table.setItem(row, 3, QTableWidgetItem(po.order_date.strftime("%Y-%m-%d")))
            self.table.setItem(row, 4, QTableWidgetItem(str(po.total_amount or 0)))
            received = sum((item.quantity_received or 0) for item in (po.items or []))
            self.table.setItem(row, 5, QTableWidgetItem(f"{received:,.2f}"))
            self.table.item(row, 5).setData(Qt.UserRole, str(po.id))
            self.table.setItem(row, 6, QTableWidgetItem("Select row for actions"))


    def on_selection_changed(self):
        """Handle table selection change."""
        selected = len(self.table.selectedIndexes()) > 0
        self.btn_view.setEnabled(selected)
        self.btn_edit.setEnabled(selected)
        self.btn_receive.setEnabled(selected)

    def on_new_po(self):
        """Handle new PO button."""
        dialog = PurchaseOrderFormDialog(self, self.po_service, self.supplier_service, self.product_service)
        if dialog.exec() == QDialog.Accepted:
            self.load_purchase_orders()

    def on_view_po(self):
        """Handle view PO button."""
        row = self.table.currentRow()
        if row >= 0:
            po_id = UUID(self.table.item(row, 5).data(Qt.UserRole))
            po = self.session.get(PurchaseOrder, po_id)
            lines = [f"{i.product.name} · {i.quantity_ordered:g} {i.unit.code} · received {i.quantity_received:g}" for i in po.items]
            QMessageBox.information(self, "Supply details", f"{po.po_number}\nSupplier: {po.supplier.name}\n\n" + ("\n".join(lines) or "No items recorded."))

    def on_edit_po(self):
        """Handle edit PO button."""
        row = self.table.currentRow()
        if row >= 0:
            QMessageBox.information(self, "Supply editing", "Only draft supplies can be edited. Create a new supply if this one has already been received.")

    def on_receive_po(self):
        """Handle receive PO button."""
        row = self.table.currentRow()
        if row >= 0:
            po_id = UUID(self.table.item(row, 5).data(Qt.UserRole))
            po = self.session.get(PurchaseOrder, po_id)
            dialog = SupplyReceiptDialog(self, self.po_service, po, self.user_id)
            if dialog.exec() == QDialog.Accepted:
                self.load_purchase_orders()


class PurchaseOrderFormDialog(QDialog):
    """Dialog for creating/editing purchase orders."""

    def __init__(self, parent, po_service, supplier_service, product_service):
        """Initialize dialog."""
        super().__init__(parent)
        self.po_service = po_service
        self.supplier_service = supplier_service
        self.product_service = product_service
        
        self.setWindowTitle("Create Purchase Order")
        self.setGeometry(200, 200, 700, 500)
        
        self.setup_ui()

    def setup_ui(self):
        """Setup dialog UI."""
        layout = QFormLayout()
        
        # PO number
        self.po_number_input = QLineEdit()
        layout.addRow("PO Number *", self.po_number_input)
        
        # Supplier selection
        self.supplier_combo = QComboBox()
        suppliers = self.supplier_service.get_all_active_suppliers()
        for supplier in suppliers:
            self.supplier_combo.addItem(supplier.name, supplier.id)
        layout.addRow("Supplier *", self.supplier_combo)
        
        # Order date
        self.order_date = QDateEdit()
        self.order_date.setDate(QDate.currentDate())
        layout.addRow("Order Date", self.order_date)
        
        # Expected delivery
        self.delivery_date = QDateEdit()
        self.delivery_date.setDate(QDate.currentDate())
        layout.addRow("Expected Delivery", self.delivery_date)
        
        # Notes
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(100)
        layout.addRow("Notes", self.notes_input)

        self.product_combo = QComboBox()
        for product in self.product_service.get_all_active_products():
            self.product_combo.addItem(f"{product.name} ({product.sku})", product.id)
        self.quantity_input = QDoubleSpinBox(); self.quantity_input.setRange(0.01, 999999999); self.quantity_input.setDecimals(3); self.quantity_input.setValue(1)
        self.unit_price_input = QDoubleSpinBox(); self.unit_price_input.setRange(0.01, 999999999); self.unit_price_input.setDecimals(2)
        add_row = QHBoxLayout(); add_row.addWidget(self.product_combo); add_row.addWidget(self.quantity_input); add_row.addWidget(self.unit_price_input)
        add_button = QPushButton("Add item"); add_button.clicked.connect(self._add_item); add_row.addWidget(add_button)
        layout.addRow("Supply item", add_row)
        self.items_list = QListWidget(); layout.addRow("Items", self.items_list)
        self._items = []
        
        # Buttons
        button_layout = QHBoxLayout()
        
        btn_save = QPushButton("Create")
        btn_save.clicked.connect(self.on_save)
        button_layout.addWidget(btn_save)
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        button_layout.addWidget(btn_cancel)
        
        layout.addRow(button_layout)
        self.setLayout(layout)

    def on_save(self):
        """Handle save button."""
        po_number = self.po_number_input.text().strip()
        
        if not po_number:
            QMessageBox.warning(self, "Validation Error", "PO number is required")
            return
        
        try:
            supplier_id = self.supplier_combo.currentData()
            
            # Create PO
            po = self.po_service.create_purchase_order(
                po_number=po_number,
                supplier_id=supplier_id,
                created_by=SessionService.get_current_user_id(),
                notes=self.notes_input.toPlainText() or None
            )
            for item in self._items:
                self.po_service.add_item_to_po(po.id, item[0], item[1], item[2], item[3])
            
            QMessageBox.information(self, "Success", "Purchase order created successfully")
            self.accept()
        except ValidationError as e:
            QMessageBox.warning(self, "Validation Error", str(e))
        except Exception as e:
            logger.error(f"Error creating PO: {e}")
            QMessageBox.critical(self, "Error", f"Failed to create PO: {str(e)}")

    def _add_item(self):
        product_id = self.product_combo.currentData()
        product = self.product_service.session.get(Product, product_id)
        unit = self.product_service.session.query(ProductUnit).filter(ProductUnit.product_id == product_id, ProductUnit.is_enabled.is_(True)).order_by(ProductUnit.display_order.asc()).first()
        if not product or not unit:
            QMessageBox.warning(self, "Supply item", "Select a product with an enabled unit."); return
        qty = Decimal(str(self.quantity_input.value())); price = Decimal(str(self.unit_price_input.value()))
        self._items.append((product_id, unit.unit_id, qty, price))
        self.items_list.addItem(f"{product.name} · {qty:g} {unit.unit.code} · NGN {price:,.2f}")


class SupplyReceiptDialog(QDialog):
    """Record received quantities and post them as purchase-in stock."""
    def __init__(self, parent, service, po, user_id):
        super().__init__(parent); self.service = service; self.po = po; self.user_id = user_id
        self.setWindowTitle(f"Receive supply · {po.po_number}"); self.resize(760, 420)
        root = QVBoxLayout(self); root.addWidget(QLabel("Enter the quantity physically received. The difference is posted to available stock."))
        self.table = QTableWidget(len(po.items), 4); self.table.setHorizontalHeaderLabels(["Product", "Ordered", "Already received", "This receipt"]); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); root.addWidget(self.table)
        for row, item in enumerate(po.items):
            self.table.setItem(row, 0, QTableWidgetItem(item.product.name)); self.table.setItem(row, 1, QTableWidgetItem(str(item.quantity_ordered))); self.table.setItem(row, 2, QTableWidgetItem(str(item.quantity_received or 0)))
            edit = QDoubleSpinBox(); edit.setRange(float(item.quantity_received or 0), float(item.quantity_ordered)); edit.setDecimals(3); edit.setValue(float(item.quantity_received or 0)); self.table.setCellWidget(row, 3, edit)
        buttons = QHBoxLayout(); save = QPushButton("Post receipt to stock"); save.setObjectName("btnSuccess"); save.clicked.connect(self._save); buttons.addWidget(save); cancel = QPushButton("Cancel"); cancel.clicked.connect(self.reject); buttons.addWidget(cancel); root.addLayout(buttons)

    def _save(self):
        try:
            for row, item in enumerate(self.po.items):
                value = Decimal(str(self.table.cellWidget(row, 3).value()))
                if value > Decimal(str(item.quantity_received or 0)):
                    self.service.record_receipt(item.id, value, self.user_id)
            self.accept()
        except Exception as error:
            QMessageBox.critical(self, "Receipt failed", str(error))
