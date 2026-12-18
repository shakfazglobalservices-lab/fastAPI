"""
Supplier management window.

Displays suppliers with search, add, edit, delete, and view operations.
"""

from typing import Optional
from uuid import UUID

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QLineEdit, QLabel, QMessageBox,
    QDialog, QFormLayout, QTextEdit, QComboBox, QHeaderView, QFrame
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QIcon

from app.core.logger import get_logger
from app.services.supplier_service import SupplierService
from app.database.connection import get_session
from app.core.exceptions import ValidationError, RecordNotFound
from app.ui.main.sales_history_window import HISTORY_QSS
from app.ui.components.cards import add_soft_shadow

logger = get_logger(__name__)


class SupplierWindow(QMainWindow):
    """
    Supplier management main window.
    
    Displays list of suppliers with search, add, edit, delete capabilities.
    """
    
    # Signals
    supplier_selected = Signal(UUID)
    add_supplier_clicked = Signal()
    edit_supplier_clicked = Signal(UUID)
    delete_supplier_clicked = Signal(UUID)

    def __init__(self):
        """Initialize supplier window."""
        super().__init__()
        self.setWindowTitle("Supplier Management")
        self.setGeometry(100, 100, 1000, 600)
        
        self.session = get_session()
        self.supplier_service = SupplierService(self.session)
        
        self.setup_ui()
        self.load_suppliers()

    def setup_ui(self):
        """Setup UI components."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        central_widget.setStyleSheet(HISTORY_QSS)
        
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        # Page heading and supply actions
        heading = QVBoxLayout()
        title = QLabel("Supplies")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Record supplier purchase orders, receipts, and supply commitments")
        subtitle.setObjectName("pageSubtitle")
        heading.addWidget(title)
        heading.addWidget(subtitle)
        layout.addLayout(heading)

        # Search bar
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Search:"))
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Enter supplier name, email, or city...")
        self.search_input.textChanged.connect(self.on_search)
        search_layout.addWidget(self.search_input)
        
        btn_add = QPushButton("Add Supplier")
        btn_add.setObjectName("btnPrimary")
        btn_add.clicked.connect(self.on_add_supplier)
        search_layout.addWidget(btn_add)
        
        layout.addLayout(search_layout)
        
        # Suppliers table
        table_panel = QFrame()
        table_panel.setObjectName("panel")
        add_soft_shadow(table_panel, 22, 5, 26)
        table_layout = QVBoxLayout(table_panel)
        table_layout.setContentsMargins(18, 16, 18, 18)
        self.table = QTableWidget()
        self.table.setObjectName("historyTable")
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Name", "Email", "Phone", "City", "Country", "Actions"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        table_layout.addWidget(self.table)
        layout.addWidget(table_panel, 1)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.btn_edit = QPushButton("Edit")
        self.btn_edit.setObjectName("btnOutline")
        self.btn_edit.clicked.connect(self.on_edit_supplier)
        self.btn_edit.setEnabled(False)
        button_layout.addWidget(self.btn_edit)
        
        self.btn_delete = QPushButton("Delete")
        self.btn_delete.setObjectName("btnDanger")
        self.btn_delete.clicked.connect(self.on_delete_supplier)
        self.btn_delete.setEnabled(False)
        button_layout.addWidget(self.btn_delete)
        
        self.btn_view_orders = QPushButton("View Orders")
        self.btn_view_orders.setObjectName("btnPrimary")
        self.btn_view_orders.clicked.connect(self.on_view_orders)
        self.btn_view_orders.setEnabled(False)
        button_layout.addWidget(self.btn_view_orders)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)

    def load_suppliers(self):
        """Load suppliers from database."""
        try:
            suppliers = self.supplier_service.get_all_active_suppliers()
            self.populate_table(suppliers)
        except Exception as e:
            logger.error(f"Error loading suppliers: {e}")
            QMessageBox.critical(self, "Error", f"Failed to load suppliers: {str(e)}")

    def populate_table(self, suppliers):
        """Populate table with suppliers."""
        self.table.setRowCount(len(suppliers))
        
        for row, supplier in enumerate(suppliers):
            self.table.setItem(row, 0, QTableWidgetItem(supplier.name))
            self.table.setItem(row, 1, QTableWidgetItem(supplier.email or ""))
            self.table.setItem(row, 2, QTableWidgetItem(supplier.phone or ""))
            self.table.setItem(row, 3, QTableWidgetItem(supplier.city or ""))
            self.table.setItem(row, 4, QTableWidgetItem(supplier.country or ""))
            
            # Store supplier ID in row
            self.table.setItem(row, 5, QTableWidgetItem(str(supplier.id)))
            self.table.item(row, 5).setHidden(True)

    def on_search(self):
        """Handle search text change."""
        query = self.search_input.text().strip()
        
        try:
            if query:
                suppliers = self.supplier_service.search_suppliers(query)
            else:
                suppliers = self.supplier_service.get_all_active_suppliers()
            
            self.populate_table(suppliers)
        except Exception as e:
            logger.error(f"Error searching suppliers: {e}")

    def on_selection_changed(self):
        """Handle table selection change."""
        selected = len(self.table.selectedIndexes()) > 0
        self.btn_edit.setEnabled(selected)
        self.btn_delete.setEnabled(selected)
        self.btn_view_orders.setEnabled(selected)

    def on_add_supplier(self):
        """Handle add supplier button."""
        dialog = SupplierDialog(self, mode="add")
        if dialog.exec() == QDialog.Accepted:
            self.load_suppliers()

    def on_edit_supplier(self):
        """Handle edit supplier button."""
        row = self.table.currentRow()
        if row < 0:
            return
        
        supplier_id = UUID(self.table.item(row, 5).text())
        
        try:
            supplier = self.supplier_service.get_supplier(supplier_id)
            dialog = SupplierDialog(self, mode="edit", supplier=supplier)
            if dialog.exec() == QDialog.Accepted:
                self.load_suppliers()
        except RecordNotFound:
            QMessageBox.warning(self, "Error", "Supplier not found")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load supplier: {str(e)}")

    def on_delete_supplier(self):
        """Handle delete supplier button."""
        row = self.table.currentRow()
        if row < 0:
            return
        
        supplier_name = self.table.item(row, 0).text()
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete '{supplier_name}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            supplier_id = UUID(self.table.item(row, 5).text())
            try:
                self.supplier_service.deactivate_supplier(supplier_id)
                self.load_suppliers()
                QMessageBox.information(self, "Success", "Supplier deactivated")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to delete supplier: {str(e)}")

    def on_view_orders(self):
        """Handle view orders button."""
        row = self.table.currentRow()
        if row < 0:
            return
        
        supplier_id = UUID(self.table.item(row, 5).text())
        
        try:
            supplier = self.supplier_service.get_supplier(supplier_id)
            orders = self.supplier_service.get_supplier_purchase_orders(supplier_id)
            
            message = f"Purchase Orders for {supplier.name}\n\n"
            message += f"Total Orders: {len(orders)}\n\n"
            
            if orders:
                message += "Recent Orders:\n"
                for order in orders[-5:]:
                    message += f"- {order.po_number} ({order.status.value})\n"
            else:
                message += "No purchase orders found."
            
            QMessageBox.information(self, "Purchase Orders", message)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load orders: {str(e)}")


class SupplierDialog(QDialog):
    """Dialog for adding/editing suppliers."""

    def __init__(self, parent=None, mode="add", supplier=None):
        """
        Initialize supplier dialog.
        
        Args:
            parent: Parent widget
            mode: "add" or "edit"
            supplier: Supplier object (for edit mode)
        """
        super().__init__(parent)
        self.mode = mode
        self.supplier = supplier
        
        self.session = get_session()
        self.supplier_service = SupplierService(self.session)
        
        self.setWindowTitle(f"{'Add' if mode == 'add' else 'Edit'} Supplier")
        self.setGeometry(200, 200, 500, 600)
        
        self.setup_ui()
        
        if mode == "edit" and supplier:
            self.load_supplier_data()

    def setup_ui(self):
        """Setup dialog UI."""
        layout = QFormLayout()
        
        self.name_input = QLineEdit()
        layout.addRow("Name *", self.name_input)
        
        self.contact_input = QLineEdit()
        layout.addRow("Contact Person", self.contact_input)
        
        self.email_input = QLineEdit()
        layout.addRow("Email", self.email_input)
        
        self.phone_input = QLineEdit()
        layout.addRow("Phone", self.phone_input)
        
        self.address_input = QLineEdit()
        layout.addRow("Address", self.address_input)
        
        self.city_input = QLineEdit()
        layout.addRow("City", self.city_input)
        
        self.state_input = QLineEdit()
        layout.addRow("State", self.state_input)
        
        self.country_input = QLineEdit()
        layout.addRow("Country", self.country_input)
        
        self.postal_code_input = QLineEdit()
        layout.addRow("Postal Code", self.postal_code_input)
        
        self.payment_terms_input = QLineEdit()
        layout.addRow("Payment Terms", self.payment_terms_input)
        
        self.tax_id_input = QLineEdit()
        layout.addRow("Tax ID", self.tax_id_input)
        
        self.website_input = QLineEdit()
        layout.addRow("Website", self.website_input)
        
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(80)
        layout.addRow("Notes", self.notes_input)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        btn_save = QPushButton("Save")
        btn_save.clicked.connect(self.on_save)
        button_layout.addWidget(btn_save)
        
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        button_layout.addWidget(btn_cancel)
        
        layout.addRow(button_layout)
        
        self.setLayout(layout)

    def load_supplier_data(self):
        """Load supplier data into form."""
        if not self.supplier:
            return
        
        self.name_input.setText(self.supplier.name or "")
        self.contact_input.setText(self.supplier.contact_person or "")
        self.email_input.setText(self.supplier.email or "")
        self.phone_input.setText(self.supplier.phone or "")
        self.address_input.setText(self.supplier.address or "")
        self.city_input.setText(self.supplier.city or "")
        self.state_input.setText(self.supplier.state or "")
        self.country_input.setText(self.supplier.country or "")
        self.postal_code_input.setText(self.supplier.postal_code or "")
        self.payment_terms_input.setText(self.supplier.payment_terms or "")
        self.tax_id_input.setText(self.supplier.tax_id or "")
        self.website_input.setText(self.supplier.website or "")
        self.notes_input.setText(self.supplier.notes or "")

    def on_save(self):
        """Handle save button."""
        name = self.name_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Validation Error", "Supplier name is required")
            return
        
        try:
            if self.mode == "add":
                self.supplier_service.create_supplier(
                    name=name,
                    contact_person=self.contact_input.text() or None,
                    email=self.email_input.text() or None,
                    phone=self.phone_input.text() or None,
                    address=self.address_input.text() or None,
                    city=self.city_input.text() or None,
                    state=self.state_input.text() or None,
                    country=self.country_input.text() or None,
                    postal_code=self.postal_code_input.text() or None,
                    payment_terms=self.payment_terms_input.text() or None,
                    tax_id=self.tax_id_input.text() or None,
                    website=self.website_input.text() or None,
                    notes=self.notes_input.toPlainText() or None
                )
                QMessageBox.information(self, "Success", "Supplier created successfully")
            else:
                self.supplier_service.update_supplier(
                    self.supplier.id,
                    name=name,
                    contact_person=self.contact_input.text() or None,
                    email=self.email_input.text() or None,
                    phone=self.phone_input.text() or None,
                    address=self.address_input.text() or None,
                    city=self.city_input.text() or None,
                    state=self.state_input.text() or None,
                    country=self.country_input.text() or None,
                    postal_code=self.postal_code_input.text() or None,
                    payment_terms=self.payment_terms_input.text() or None,
                    tax_id=self.tax_id_input.text() or None,
                    website=self.website_input.text() or None,
                    notes=self.notes_input.toPlainText() or None
                )
                QMessageBox.information(self, "Success", "Supplier updated successfully")
            
            self.accept()
        except ValidationError as e:
            QMessageBox.warning(self, "Validation Error", str(e))
        except Exception as e:
            logger.error(f"Error saving supplier: {e}")
            QMessageBox.critical(self, "Error", f"Failed to save supplier: {str(e)}")
