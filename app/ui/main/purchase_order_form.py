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
    QDoubleSpinBox, QHeaderView
)
from PySide6.QtCore import Qt, Signal, QDate
from PySide6.QtGui import QFont

from app.core.logger import get_logger
from app.services.purchase_order_service import PurchaseOrderService
from app.services.supplier_service import SupplierService
from app.services.product_service import ProductService
from app.database.connection import get_session
from app.database.models.inventory import PurchaseOrderStatus, PurchaseOrder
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
            self.table.setItem(row, 5, QTableWidgetItem(str(po.id)))
            self.table.item(row, 5).setHidden(True)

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
            po_id = UUID(self.table.item(row, 5).text())
            # Show PO details
            pass

    def on_edit_po(self):
        """Handle edit PO button."""
        row = self.table.currentRow()
        if row >= 0:
            po_id = UUID(self.table.item(row, 5).text())
            # Open edit dialog
            pass

    def on_receive_po(self):
        """Handle receive PO button."""
        row = self.table.currentRow()
        if row >= 0:
            po_id = UUID(self.table.item(row, 5).text())
            # Open receive dialog
            pass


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
                created_by=None,  # Would get from current user
                notes=self.notes_input.toPlainText() or None
            )
            
            QMessageBox.information(self, "Success", "Purchase order created successfully")
            self.accept()
        except ValidationError as e:
            QMessageBox.warning(self, "Validation Error", str(e))
        except Exception as e:
            logger.error(f"Error creating PO: {e}")
            QMessageBox.critical(self, "Error", f"Failed to create PO: {str(e)}")
