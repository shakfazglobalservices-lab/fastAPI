"""
Price management dialog for products.

Displays price history and allows updating selling prices with effective dates.
"""

from typing import Optional
from uuid import UUID
from decimal import Decimal
from datetime import datetime, timedelta

from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTableWidget, QTableWidgetItem, QDoubleSpinBox, QDateTimeEdit,
    QPushButton, QComboBox, QMessageBox, QHeaderView
)
from PySide6.QtCore import Qt, Signal, QDateTime
from PySide6.QtGui import QColor

from app.core.logger import get_logger
from app.database.connection import get_session
from app.services.product_service import ProductService
from app.ui.styles.theme import theme
from app.ui.styles.icons import StandardIcons
from app.ui.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from app.ui.components.labels import Heading2, Heading3, SecondaryLabel
from app.ui.components.dialogs import SuccessDialog, ErrorDialog, ConfirmDialog

logger = get_logger(__name__)


class PriceManagementDialog(QDialog):
    """
    Dialog for managing product prices.
    
    Displays price history and allows updating current and future prices.
    
    Signals:
        price_updated: Emitted when price is updated
    """

    price_updated = Signal(UUID)

    def __init__(self, product_id: UUID, parent: Optional[QWidget] = None):
        """
        Initialize price management dialog.
        
        Args:
            product_id: Product ID
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.product_id = product_id
        self.session = get_session()
        self.product_service = ProductService(self.session)
        
        self.setWindowTitle("Price Management")
        self.setMinimumWidth(800)
        self.setMinimumHeight(600)
        
        self._setup_ui()
        self._load_product_data()

    def _setup_ui(self) -> None:
        """Setup dialog UI."""
        layout = QVBoxLayout()
        layout.setSpacing(theme.spacing.MD)
        layout.setContentsMargins(theme.spacing.LG, theme.spacing.LG, theme.spacing.LG, theme.spacing.LG)
        
        # Header
        header_layout = QHBoxLayout()
        title = Heading2("Price Management")
        header_layout.addWidget(title)
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Product info
        info_layout = QHBoxLayout()
        
        sku_label = QLabel("SKU:")
        self.sku_display = QLabel()
        info_layout.addWidget(sku_label)
        info_layout.addWidget(self.sku_display)
        
        info_layout.addSpacing(theme.spacing.LG)
        
        name_label = QLabel("Product:")
        self.name_display = QLabel()
        info_layout.addWidget(name_label)
        info_layout.addWidget(self.name_display)
        
        info_layout.addStretch()
        layout.addLayout(info_layout)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Price history section
        history_title = Heading3("Price History")
        layout.addWidget(history_title)
        
        # Price history table
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(5)
        self.history_table.setHorizontalHeaderLabels([
            "Effective From", "Effective To", "Selling Price", "Minimum Price", "Status"
        ])
        self.history_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.history_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        layout.addWidget(self.history_table)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Update price section
        update_title = Heading3("Update Price")
        layout.addWidget(update_title)
        
        # Selling price
        price_layout = QHBoxLayout()
        
        price_label = QLabel("Selling Price:")
        self.price_input = QDoubleSpinBox()
        self.price_input.setMinimum(0.01)
        self.price_input.setMaximum(999999999)
        self.price_input.setDecimals(2)
        self.price_input.setValue(0)
        price_layout.addWidget(price_label)
        price_layout.addWidget(self.price_input)
        
        price_layout.addSpacing(theme.spacing.LG)
        
        min_price_label = QLabel("Minimum Price (Optional):")
        self.min_price_input = QDoubleSpinBox()
        self.min_price_input.setMinimum(0)
        self.min_price_input.setMaximum(999999999)
        self.min_price_input.setDecimals(2)
        self.min_price_input.setValue(0)
        price_layout.addWidget(min_price_label)
        price_layout.addWidget(self.min_price_input)
        
        price_layout.addStretch()
        layout.addLayout(price_layout)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Effective date
        date_layout = QHBoxLayout()
        
        date_label = QLabel("Effective From:")
        self.effective_from_input = QDateTimeEdit()
        self.effective_from_input.setDateTime(QDateTime.currentDateTime())
        self.effective_from_input.setCalendarPopup(True)
        date_layout.addWidget(date_label)
        date_layout.addWidget(self.effective_from_input)
        
        date_layout.addSpacing(theme.spacing.LG)
        
        end_label = QLabel("Effective To (Optional):")
        self.effective_to_input = QDateTimeEdit()
        self.effective_to_input.setDateTime(QDateTime.currentDateTime().addDays(365))
        self.effective_to_input.setCalendarPopup(True)
        date_layout.addWidget(end_label)
        date_layout.addWidget(self.effective_to_input)
        
        date_layout.addStretch()
        layout.addLayout(date_layout)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Notes
        notes_label = QLabel("Notes (Optional):")
        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText("e.g., Promotional price, End of season discount...")
        layout.addWidget(notes_label)
        layout.addWidget(self.notes_input)
        
        layout.addStretch()
        
        # Button layout
        button_layout = QHBoxLayout()
        
        close_button = SecondaryButton("Close")
        close_button.clicked.connect(self.reject)
        button_layout.addWidget(close_button)
        
        button_layout.addStretch()
        
        update_button = PrimaryButton("Update Price")
        update_button.clicked.connect(self._on_update_price)
        button_layout.addWidget(update_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)

    def _load_product_data(self) -> None:
        """Load product and price history."""
        try:
            # Load product
            product = self.product_service.get_product(self.product_id)
            self.sku_display.setText(product.sku)
            self.name_display.setText(product.name)
            
            # Load price history
            self._load_price_history()
            
            # Set current price as default
            current_price = self.product_service.get_active_price(self.product_id)
            if current_price:
                self.price_input.setValue(float(current_price.selling_price))
                if current_price.minimum_price:
                    self.min_price_input.setValue(float(current_price.minimum_price))
        
        except Exception as e:
            logger.error(f"Error loading product: {e}")
            ErrorDialog("Error", f"Failed to load product: {str(e)}", self).exec()

    def _load_price_history(self) -> None:
        """Load price history table."""
        try:
            prices = self.product_service.get_price_history(self.product_id)
            
            self.history_table.setRowCount(len(prices))
            
            for row, price in enumerate(prices):
                # Effective from
                from_text = price.effective_from.strftime("%Y-%m-%d %H:%M") if price.effective_from else "—"
                from_item = QTableWidgetItem(from_text)
                self.history_table.setItem(row, 0, from_item)
                
                # Effective to
                to_text = price.effective_to.strftime("%Y-%m-%d %H:%M") if price.effective_to else "—"
                to_item = QTableWidgetItem(to_text)
                self.history_table.setItem(row, 1, to_item)
                
                # Selling price
                price_item = QTableWidgetItem(str(price.selling_price))
                self.history_table.setItem(row, 2, price_item)
                
                # Minimum price
                min_text = str(price.minimum_price) if price.minimum_price else "—"
                min_item = QTableWidgetItem(min_text)
                self.history_table.setItem(row, 3, min_item)
                
                # Status
                if price.is_active:
                    status_item = QTableWidgetItem("Active")
                    status_item.setBackground(QColor(theme.colors.SUCCESS))
                else:
                    status_item = QTableWidgetItem("Inactive")
                    status_item.setBackground(QColor(theme.colors.LIGHT_GRAY))
                
                self.history_table.setItem(row, 4, status_item)

        except Exception as e:
            logger.error(f"Error loading price history: {e}")

    def _on_update_price(self) -> None:
        """Handle update price button click."""
        try:
            # Validate input
            selling_price = Decimal(str(self.price_input.value()))
            
            if selling_price <= 0:
                ErrorDialog(
                    "Invalid Price",
                    "Selling price must be greater than 0",
                    self
                ).exec()
                return
            
            minimum_price = None
            if self.min_price_input.value() > 0:
                minimum_price = Decimal(str(self.min_price_input.value()))
                
                if minimum_price >= selling_price:
                    ErrorDialog(
                        "Invalid Price",
                        "Minimum price must be less than selling price",
                        self
                    ).exec()
                    return
            
            # Update price
            self.product_service.set_selling_price(
                product_id=self.product_id,
                selling_price=selling_price,
                minimum_price=minimum_price,
                product_unit_id=None
            )
            
            self.session.commit()
            
            # Reload history
            self._load_price_history()
            
            # Show success
            SuccessDialog(
                "Price Updated",
                f"Price has been updated to {selling_price}",
                self
            ).exec()
            
            # Emit signal
            self.price_updated.emit(self.product_id)
            
            logger.info(f"Updated price for product {self.product_id}: {selling_price}")
        
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error updating price: {e}")
            ErrorDialog("Error", f"Failed to update price: {str(e)}", self).exec()

    def closeEvent(self, event):
        """Handle dialog close."""
        self.session.close()
        super().closeEvent(event)


class PriceHistoryDialog(QDialog):
    """
    Dialog showing detailed price history for a product.
    """

    def __init__(self, product_id: UUID, parent: Optional[QWidget] = None):
        """
        Initialize price history dialog.
        
        Args:
            product_id: Product ID
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.product_id = product_id
        self.session = get_session()
        self.product_service = ProductService(self.session)
        
        self.setWindowTitle("Price History")
        self.setMinimumWidth(900)
        self.setMinimumHeight(500)
        
        self._setup_ui()
        self._load_data()

    def _setup_ui(self) -> None:
        """Setup dialog UI."""
        layout = QVBoxLayout()
        layout.setSpacing(theme.spacing.MD)
        layout.setContentsMargins(theme.spacing.LG, theme.spacing.LG, theme.spacing.LG, theme.spacing.LG)
        
        # Header
        title = Heading2("Price History")
        layout.addWidget(title)
        
        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Effective From", "Effective To", "Selling Price", "Minimum Price", 
            "Duration", "Status"
        ])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        layout.addWidget(self.table)
        
        # Statistics section
        stats_layout = QHBoxLayout()
        
        stats_layout.addWidget(QLabel("Average Price:"))
        self.avg_price_label = QLabel("0.00")
        self.avg_price_label.setStyleSheet(f"font-weight: bold; color: {theme.colors.TEAL};")
        stats_layout.addWidget(self.avg_price_label)
        
        stats_layout.addSpacing(theme.spacing.LG)
        
        stats_layout.addWidget(QLabel("Highest Price:"))
        self.max_price_label = QLabel("0.00")
        self.max_price_label.setStyleSheet(f"font-weight: bold; color: {theme.colors.SUCCESS};")
        stats_layout.addWidget(self.max_price_label)
        
        stats_layout.addSpacing(theme.spacing.LG)
        
        stats_layout.addWidget(QLabel("Lowest Price:"))
        self.min_price_label = QLabel("0.00")
        self.min_price_label.setStyleSheet(f"font-weight: bold; color: {theme.colors.WARNING};")
        stats_layout.addWidget(self.min_price_label)
        
        stats_layout.addStretch()
        layout.addLayout(stats_layout)
        
        layout.addSpacing(theme.spacing.MD)
        
        # Button layout
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_button = SecondaryButton("Close")
        close_button.clicked.connect(self.accept)
        button_layout.addWidget(close_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)

    def _load_data(self) -> None:
        """Load price history."""
        try:
            prices = self.product_service.get_price_history(self.product_id)
            
            self.table.setRowCount(len(prices))
            
            prices_list = []
            
            for row, price in enumerate(prices):
                # Effective from
                from_text = price.effective_from.strftime("%Y-%m-%d %H:%M") if price.effective_from else "—"
                from_item = QTableWidgetItem(from_text)
                self.table.setItem(row, 0, from_item)
                
                # Effective to
                to_text = price.effective_to.strftime("%Y-%m-%d %H:%M") if price.effective_to else "—"
                to_item = QTableWidgetItem(to_text)
                self.table.setItem(row, 1, to_item)
                
                # Selling price
                price_item = QTableWidgetItem(str(price.selling_price))
                self.table.setItem(row, 2, price_item)
                prices_list.append(Decimal(str(price.selling_price)))
                
                # Minimum price
                min_text = str(price.minimum_price) if price.minimum_price else "—"
                min_item = QTableWidgetItem(min_text)
                self.table.setItem(row, 3, min_item)
                
                # Duration
                if price.effective_from and price.effective_to:
                    duration = price.effective_to - price.effective_from
                    days = duration.days
                    duration_text = f"{days} days"
                else:
                    duration_text = "Ongoing"
                
                duration_item = QTableWidgetItem(duration_text)
                self.table.setItem(row, 4, duration_item)
                
                # Status
                if price.is_active:
                    status_item = QTableWidgetItem("Active")
                    status_item.setBackground(QColor(theme.colors.SUCCESS))
                else:
                    status_item = QTableWidgetItem("Inactive")
                    status_item.setBackground(QColor(theme.colors.LIGHT_GRAY))
                
                self.table.setItem(row, 5, status_item)
            
            # Calculate statistics
            if prices_list:
                avg_price = sum(prices_list) / len(prices_list)
                max_price = max(prices_list)
                min_price = min(prices_list)
                
                self.avg_price_label.setText(f"{avg_price:.2f}")
                self.max_price_label.setText(f"{max_price:.2f}")
                self.min_price_label.setText(f"{min_price:.2f}")
        
        except Exception as e:
            logger.error(f"Error loading price history: {e}")

    def closeEvent(self, event):
        """Handle dialog close."""
        self.session.close()
        super().closeEvent(event)
