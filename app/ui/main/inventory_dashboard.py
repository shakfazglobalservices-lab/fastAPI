"""
Inventory dashboard.

Shows inventory status, low stock items, stock movements, and key metrics.
"""

from decimal import Decimal
from typing import List

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QGridLayout
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QColor

from app.core.logger import get_logger
from app.services.inventory_service import InventoryService
from app.database.connection import get_session

logger = get_logger(__name__)


class InventoryDashboard(QMainWindow):
    """
    Inventory dashboard.
    
    Displays inventory health, low stock items, and key metrics.
    """

    def __init__(self):
        """Initialize inventory dashboard."""
        super().__init__()
        self.setWindowTitle("Inventory Dashboard")
        self.setGeometry(100, 100, 1200, 800)
        
        self.session = get_session()
        self.inventory_service = InventoryService(self.session)
        
        # Auto-refresh every 30 seconds
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_dashboard)
        self.refresh_timer.start(30000)
        
        self.setup_ui()
        self.refresh_dashboard()

    def setup_ui(self):
        """Setup UI components."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Top metrics
        metrics_layout = QHBoxLayout()
        
        # Total products
        self.total_products_label = QLabel("Total Products: 0")
        self.total_products_label.setFont(QFont("Arial", 12, QFont.Bold))
        metrics_layout.addWidget(self.total_products_label)
        
        # Total stock value
        self.total_value_label = QLabel("Stock Value: ₦0.00")
        self.total_value_label.setFont(QFont("Arial", 12, QFont.Bold))
        metrics_layout.addWidget(self.total_value_label)
        
        # Low stock count
        self.low_stock_label = QLabel("Low Stock: 0")
        self.low_stock_label.setFont(QFont("Arial", 12, QFont.Bold))
        self.low_stock_label.setStyleSheet("color: red;")
        metrics_layout.addWidget(self.low_stock_label)
        
        # Health status
        self.health_label = QLabel("Status: Healthy")
        self.health_label.setFont(QFont("Arial", 12, QFont.Bold))
        self.health_label.setStyleSheet("color: green;")
        metrics_layout.addWidget(self.health_label)
        
        metrics_layout.addStretch()
        main_layout.addLayout(metrics_layout)
        
        # Low stock items
        low_stock_group = QGroupBox("Low Stock Items")
        low_stock_layout = QVBoxLayout()
        
        self.low_stock_table = QTableWidget()
        self.low_stock_table.setColumnCount(5)
        self.low_stock_table.setHorizontalHeaderLabels([
            "Product", "Current Stock", "Reorder Level", "Shortage", "Status"
        ])
        self.low_stock_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        low_stock_layout.addWidget(self.low_stock_table)
        
        low_stock_group.setLayout(low_stock_layout)
        main_layout.addWidget(low_stock_group)
        
        # Recent movements
        movements_group = QGroupBox("Recent Stock Movements")
        movements_layout = QVBoxLayout()
        
        self.movements_table = QTableWidget()
        self.movements_table.setColumnCount(5)
        self.movements_table.setHorizontalHeaderLabels([
            "Product", "Type", "Quantity", "Date", "Notes"
        ])
        self.movements_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        movements_layout.addWidget(self.movements_table)
        
        movements_group.setLayout(movements_layout)
        main_layout.addWidget(movements_group)

    def refresh_dashboard(self):
        """Refresh dashboard data."""
        try:
            # Get summary
            summary = self.inventory_service.get_stock_summary()
            self.total_products_label.setText(f"Total Products: {summary['total_products']}")
            self.total_value_label.setText(f"Stock Value: ₦{summary['total_stock_value']:,.2f}")
            
            # Get low stock
            low_stock = self.inventory_service.get_low_stock_products()
            self.low_stock_label.setText(f"Low Stock: {len(low_stock)}")
            
            # Update health status
            health = self.inventory_service.get_inventory_health_check()
            status = health['health_status']
            status_text = "Critical" if status == "critical" else "Warning" if status == "warning" else "Healthy"
            status_color = "red" if status == "critical" else "orange" if status == "warning" else "green"
            self.health_label.setText(f"Status: {status_text}")
            self.health_label.setStyleSheet(f"color: {status_color};")
            
            # Populate low stock table
            self.populate_low_stock_table(low_stock)
            
            # Populate movements table (would load from service)
            self.populate_movements_table()
            
        except Exception as e:
            logger.error(f"Error refreshing dashboard: {e}")

    def populate_low_stock_table(self, low_stock_items: List):
        """Populate low stock table."""
        self.low_stock_table.setRowCount(len(low_stock_items))
        
        for row, item in enumerate(low_stock_items):
            product = item['product']
            self.low_stock_table.setItem(row, 0, QTableWidgetItem(product.name))
            self.low_stock_table.setItem(row, 1, QTableWidgetItem(str(item['current_level'])))
            self.low_stock_table.setItem(row, 2, QTableWidgetItem(str(item['reorder_level'])))
            self.low_stock_table.setItem(row, 3, QTableWidgetItem(str(item['shortage'])))
            
            status = "Critical" if item['shortage'] > item['reorder_level'] else "Warning"
            status_item = QTableWidgetItem(status)
            status_item.setForeground(QColor("red") if status == "Critical" else QColor("orange"))
            self.low_stock_table.setItem(row, 4, status_item)

    def populate_movements_table(self):
        """Populate recent movements table."""
        try:
            # Would load recent movements from service
            self.movements_table.setRowCount(0)
        except Exception as e:
            logger.error(f"Error populating movements: {e}")

    def closeEvent(self, event):
        """Handle window close."""
        self.refresh_timer.stop()
        super().closeEvent(event)
