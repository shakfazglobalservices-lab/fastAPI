"""
Main application window for Shakfaz Store.

Provides the core application shell with sidebar navigation,
top bar with user info, and main content area.
"""

from pathlib import Path
from typing import Optional, List, Dict, Callable
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QStackedWidget, QScrollArea, QGridLayout, QMessageBox, QProgressDialog
)
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtGui import QIcon, QPixmap

from app.core.logger import get_logger
from app.services.session_service import SessionService
from app.ui.styles.theme import theme
from app.ui.styles.stylesheet import get_stylesheet
from app.ui.styles.icons import StandardIcons, IconFactory
from app.ui.components.buttons import PrimaryButton, SecondaryButton, GhostButton
from app.ui.components.labels import Heading2, Heading3, SecondaryLabel
from app.ui.components.cards import SidePanel, TopBar, Card
from app.database.connection import get_session
from app.database.models.sales import SalesOrder, SalesOrderStatus
from app.database.models.inventory import StockMovement
from app.services.sales_service import money
from app.services.sync_service import SyncService
from app.ui.components.sync_worker import SyncWorker
from datetime import datetime, timedelta
from sqlalchemy import func

logger = get_logger(__name__)


class SidebarMenu(SidePanel):
    """Sidebar navigation menu."""

    item_clicked = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize sidebar menu."""
        super().__init__(width=theme.components.SIDEBAR_WIDTH, parent=parent)
        self._buttons: Dict[str, QPushButton] = {}
        self._more_button: Optional[QPushButton] = None
        self._more_children: List[str] = []
        self._more_expanded = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Setup sidebar UI."""
        # Store logo and name. Keep the full supplied mark visible by scaling
        # it proportionally instead of cropping it into a small icon.
        logo_image = QLabel()
        logo_image.setAlignment(Qt.AlignCenter)
        logo_image.setMinimumHeight(170)
        logo_path = Path(__file__).resolve().parents[2] / "assets" / "shakfaz_logo.png"
        logo_pixmap = QPixmap(str(logo_path))
        if not logo_pixmap.isNull():
            logo_image.setPixmap(logo_pixmap.scaled(190, 190, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.add_widget(logo_image)

        # Add spacing
        self.layout().addSpacing(theme.spacing.LG)
        
        # Menu items will be added dynamically
        self.layout().addStretch()

    def add_menu_item(self, label: str, item_id: str, icon_name: Optional[str] = None) -> None:
        """
        Add menu item to sidebar.
        
        Args:
            label: Item label
            item_id: Unique item identifier
            icon_name: Optional icon name
        """
        button = GhostButton(label, icon_name=icon_name)
        button.setStyleSheet(f"""
            QPushButton#ghost {{
                background-color: transparent;
                color: {theme.colors.TEXT_INVERSE};
                border: none;
                text-align: left;
                padding: {theme.spacing.MD}px {theme.spacing.SM}px;
                font-size: {theme.typography.BODY}px;
                border-radius: 0px;
            }}
            QPushButton#ghost:hover {{
                background-color: rgba(0, 212, 212, 0.1);
            }}
            QPushButton#ghost:pressed {{
                background-color: rgba(0, 212, 212, 0.2);
            }}
        """)
        
        def on_click():
            self.item_clicked.emit(item_id)
        
        button.clicked.connect(on_click)
        
        # Insert before stretch
        self.layout().insertWidget(self.layout().count() - 1, button)
        self._buttons[item_id] = button

    def add_collapsible_menu(self, items: List[tuple[str, str, Optional[str]]]) -> None:
        """Add an in-panel expandable group for secondary admin navigation."""
        self._more_children = [item_id for _, item_id, _ in items]
        self._more_button = GhostButton("More  ▸")
        self._more_button.setStyleSheet(self._menu_style())
        self._more_button.clicked.connect(self._toggle_more)
        self.layout().insertWidget(self.layout().count() - 1, self._more_button)

        for label, item_id, icon_name in items:
            self.add_menu_item(label, item_id, icon_name)
            child = self._buttons[item_id]
            child.setVisible(False)
            child.setStyleSheet(self._menu_style(indent=True))

    def _menu_style(self, indent: bool = False) -> str:
        left_padding = theme.spacing.MD + theme.spacing.LG if indent else theme.spacing.SM
        return f"""
            QPushButton#ghost {{
                background-color: transparent;
                color: {theme.colors.TEXT_INVERSE};
                border: none;
                text-align: left;
                padding: {theme.spacing.MD}px {left_padding}px;
                font-size: {theme.typography.BODY}px;
                border-radius: 0px;
            }}
            QPushButton#ghost:hover {{ background-color: rgba(0, 212, 212, 0.1); }}
        """

    def _toggle_more(self) -> None:
        self._more_expanded = not self._more_expanded
        if self._more_button:
            self._more_button.setText(f"More  {'▾' if self._more_expanded else '▸'}")
        for item_id in self._more_children:
            self._buttons[item_id].setVisible(self._more_expanded)

    def _expand_more_for(self, item_id: str) -> None:
        if item_id in self._more_children and not self._more_expanded:
            self._toggle_more()

    def set_active_item(self, item_id: str) -> None:
        """Set active menu item."""
        self._expand_more_for(item_id)
        for bid, button in self._buttons.items():
            if bid == item_id:
                button.setStyleSheet(f"""
                    QPushButton#ghost {{
                        background-color: rgba(0, 168, 168, 0.3);
                        color: {theme.colors.TEXT_INVERSE};
                        border: none;
                        text-align: left;
                        padding: {theme.spacing.MD}px {theme.spacing.SM}px;
                        font-size: {theme.typography.BODY}px;
                        border-left: 3px solid {theme.colors.TEAL};
                    }}
                """)
            else:
                button.setStyleSheet(f"""
                    QPushButton#ghost {{
                        background-color: transparent;
                        color: {theme.colors.TEXT_INVERSE};
                        border: none;
                        text-align: left;
                        padding: {theme.spacing.MD}px {theme.spacing.SM}px;
                        font-size: {theme.typography.BODY}px;
                        border-radius: 0px;
                    }}
                    QPushButton#ghost:hover {{
                        background-color: rgba(0, 212, 212, 0.1);
                    }}
                """)


class MainWindow(QMainWindow):
    """
    Main application window.
    
    Signals:
        logout: Emitted when user logs out
    """

    logout = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        """
        Initialize main window.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.setWindowTitle("Shakfaz Store")
        self.setWindowIcon(IconFactory.get_app_icon())
        self.setMinimumSize(1200, 800)
        self._module_windows: Dict[str, QWidget] = {}
        self._module_pages: Dict[str, QWidget] = {}
        self._dashboard_session = None
        self._dashboard_values = {}
        self._sync_thread = None
        self._sync_worker = None
        self._sync_dialog = None
        self._dashboard_sync_button = None
        
        # Apply stylesheet
        self.setStyleSheet(get_stylesheet())
        
        # Setup UI
        self._setup_ui()
        
        logger.info("Main window initialized")

    def _setup_ui(self) -> None:
        """Setup main window UI."""
        # Main container
        main_widget = QWidget()
        main_widget.setObjectName("mainContent")
        self.setCentralWidget(main_widget)
        
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_widget.setLayout(main_layout)
        
        # Sidebar
        self.sidebar = SidebarMenu()
        self.sidebar.item_clicked.connect(self._on_sidebar_item_clicked)
        main_layout.addWidget(self.sidebar)
        
        # Right panel (top bar + content)
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        
        # Top bar
        self.top_bar = TopBar(height=60)
        self._setup_top_bar()
        right_layout.addWidget(self.top_bar)
        
        # Content area
        self.content_stack = QStackedWidget()
        self.content_stack.setStyleSheet(f"""
            QStackedWidget {{
                background-color: {theme.colors.OFF_WHITE};
            }}
        """)
        right_layout.addWidget(self.content_stack)
        
        # Add right panel to main
        right_widget = QWidget()
        right_widget.setLayout(right_layout)
        main_layout.addWidget(right_widget, 1)
        
        # Setup sidebar menu items (role-based)
        self._setup_menu_items()
        
        # Setup content pages
        self._setup_content_pages()

    def _setup_top_bar(self) -> None:
        """Setup top bar with user info and logout."""
        auth_context = SessionService.get_current_context()
        
        if auth_context:
            # User info
            user_label = SecondaryLabel(f"User: {auth_context.username}")
            user_label.setStyleSheet(f"""
                QLabel {{
                    color: {theme.colors.WHITE};
                    font-size: {theme.typography.BODY}px;
                }}
            """)
            self.top_bar.add_widget(user_label)
            
            # Role badge
            role_label = SecondaryLabel(f"({auth_context.role})")
            role_label.setStyleSheet(f"""
                QLabel {{
                    color: {theme.colors.TEAL_LIGHT};
                    font-size: {theme.typography.BODY_SMALL}px;
                }}
            """)
            self.top_bar.add_widget(role_label)
            
            # Stretch
            self.top_bar.add_stretch()
            
            # Logout button
            logout_button = GhostButton("Logout", icon_name="logout")
            logout_button.setStyleSheet(f"""
                QPushButton#ghost {{
                    color: {theme.colors.TEXT_INVERSE};
                }}
            """)
            logout_button.clicked.connect(self._on_logout_clicked)
            self.top_bar.add_widget(logout_button)

    def _setup_menu_items(self) -> None:
        """Setup sidebar menu items based on user role."""
        auth_context = SessionService.get_current_context()
        
        if not auth_context:
            logger.warning("No auth context available for menu setup")
            return
        
        # Always available
        self.sidebar.add_menu_item("Dashboard", "dashboard", "home")
        
        # Role-based items
        if auth_context.role == "Owner":
            self.sidebar.add_menu_item("Products", "products", "folder")
            self.sidebar.add_menu_item("Inventory", "inventory", "folder")
            self.sidebar.add_menu_item("Suppliers", "suppliers", "folder")
            self.sidebar.add_collapsible_menu([
                ("Orders", "orders", "document"),
                ("Users", "users", "users"),
                ("Reports", "reports", "document"),
                ("Audit Logs", "audit", "document"),
                ("Customers", "customers", "users"),
                ("Finance", "finance", "document"),
            ])
        
        elif auth_context.role == "Manager":
            self.sidebar.add_menu_item("Products", "products", "folder")
            self.sidebar.add_menu_item("Inventory", "inventory", "folder")
            self.sidebar.add_menu_item("Suppliers", "suppliers", "folder")
            self.sidebar.add_menu_item("Orders", "orders", "document")
            self.sidebar.add_menu_item("Reports", "reports", "document")
            self.sidebar.add_menu_item("Sales History", "sales_history", "document")
        
        elif auth_context.role == "Salesperson":
            self.sidebar.add_menu_item("POS Terminal", "pos", "plus")
            self.sidebar.add_menu_item("My Sales", "my_sales", "document")

        if auth_context.role == "Owner":
            self.sidebar.add_menu_item("Sales History", "sales_history", "document")
        elif auth_context.role == "Manager":
            self.sidebar.add_menu_item("Customers", "customers", "users")
            self.sidebar.add_menu_item("Finance", "finance", "document")
        
        # Always at bottom
        self.sidebar.add_menu_item("Settings", "settings", "cog")

    def _setup_content_pages(self) -> None:
        """Setup content area pages."""
        dashboard_page = self._create_dashboard_page()
        self.content_stack.addWidget(dashboard_page)
        
        # Users page (Owner)
        users_page = self._create_placeholder_page("Users", "User management interface")
        self.content_stack.addWidget(users_page)
        
        # Reports page
        reports_page = self._create_placeholder_page("Reports", "Sales and inventory reports")
        self.content_stack.addWidget(reports_page)
        
        # Settings page
        settings_page = self._create_placeholder_page("Settings", "Application settings")
        self.content_stack.addWidget(settings_page)
        
        # Set default
        self.content_stack.setCurrentIndex(0)

    def _create_dashboard_page(self) -> QWidget:
        """Create the role-aware operational dashboard."""
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(
            theme.spacing.XL,
            theme.spacing.LG,
            theme.spacing.XL,
            theme.spacing.LG,
        )
        layout.setSpacing(theme.spacing.MD)

        title_label = Heading2("Dashboard")
        layout.addWidget(title_label)

        context = SessionService.get_current_context()
        role = context.role if context else "User"
        subtitle = SecondaryLabel(f"Operational overview for {role} - Shakfaz Store")
        layout.addWidget(subtitle)

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(theme.spacing.MD)
        metrics.setVerticalSpacing(theme.spacing.MD)
        metric_data = [
            ("Sales today", "—", "Completed sales total"),
            ("Transactions", "—", "Completed orders today"),
            ("Inventory units", "—", "Current movement balance"),
            ("Cloud sync", "Offline-first", "Local data remains available without internet."),
        ]
        for index, (label, value, detail) in enumerate(metric_data):
            card = Card()
            card.setMinimumHeight(118)
            card.add_widget(SecondaryLabel(label.upper()))
            value_label = Heading3(value)
            self._dashboard_values[label] = value_label
            card.add_widget(value_label)
            card.add_widget(SecondaryLabel(detail))
            metrics.addWidget(card, index // 2, index % 2)
        layout.addLayout(metrics)

        activity_card = Card()
        activity_card.add_widget(Heading3("Recent activity"))
        self._dashboard_activity = SecondaryLabel("Loading activity…")
        activity_card.add_widget(self._dashboard_activity)
        layout.addWidget(activity_card)
        dashboard_actions = QHBoxLayout()
        refresh = SecondaryButton("Refresh dashboard")
        refresh.clicked.connect(self._refresh_dashboard)
        dashboard_actions.addWidget(refresh)
        sync = SecondaryButton("Sync now", icon_name="sync")
        sync.clicked.connect(self._sync_now)
        dashboard_actions.addWidget(sync)
        self._dashboard_sync_button = sync
        self._dashboard_sync_status = SecondaryLabel("Sync ready")
        dashboard_actions.addWidget(self._dashboard_sync_status)
        dashboard_actions.addStretch()
        layout.addLayout(dashboard_actions)
        layout.addStretch()
        page.setLayout(layout)
        self._dashboard_session = get_session()
        self._refresh_dashboard()
        return page

    def _refresh_dashboard(self) -> None:
        if self._dashboard_session is None:
            return
        start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        orders = self._dashboard_session.query(SalesOrder).filter(
            SalesOrder.status == SalesOrderStatus.COMPLETED,
            SalesOrder.completed_at >= start,
        ).order_by(SalesOrder.completed_at.desc()).all()
        total = money(sum((money(order.total_amount) for order in orders), 0))
        movement_total = self._dashboard_session.query(func.sum(StockMovement.quantity_base_unit)).scalar() or 0
        self._dashboard_values.get("Sales today", QLabel()).setText(f"NGN {total:,.2f}")
        self._dashboard_values.get("Transactions", QLabel()).setText(str(len(orders)))
        self._dashboard_values.get("Inventory units", QLabel()).setText(f"{movement_total:,.2f}")
        if orders:
            recent = "\n".join(
                f"{order.order_number} • NGN {money(order.total_amount):,.2f} • {order.completed_at:%H:%M}"
                for order in orders[:5]
            )
        else:
            recent = "No completed transactions today."
        self._dashboard_activity.setText(recent)

    def _sync_now(self) -> None:
        """Synchronize without blocking the Qt UI thread."""
        if self._sync_thread is not None:
            return
        self._dashboard_sync_button.setEnabled(False)
        self._dashboard_sync_status.setText("Syncing local records…")
        self._sync_dialog = QProgressDialog("Syncing local records with the cloud…", "", 0, 0, self)
        self._sync_dialog.setWindowTitle("Cloud synchronization")
        self._sync_dialog.setCancelButton(None)
        self._sync_dialog.setMinimumDuration(0)
        self._sync_dialog.setModal(False)
        self._sync_dialog.show()
        self._sync_thread = QThread(self)
        self._sync_worker = SyncWorker()
        self._sync_worker.moveToThread(self._sync_thread)
        self._sync_thread.started.connect(self._sync_worker.run)
        self._sync_worker.finished.connect(self._sync_succeeded)
        self._sync_worker.failed.connect(self._sync_failed)
        self._sync_worker.finished.connect(self._sync_thread.quit)
        self._sync_worker.failed.connect(self._sync_thread.quit)
        self._sync_worker.finished.connect(self._sync_worker.deleteLater)
        self._sync_worker.failed.connect(self._sync_worker.deleteLater)
        self._sync_thread.finished.connect(self._sync_thread_finished)
        self._sync_thread.finished.connect(self._sync_thread.deleteLater)
        self._sync_thread.start()

    def _sync_succeeded(self, result: dict) -> None:
        if result.get("status") == "disabled":
            message = "Cloud sync disabled — local data is safe"
        else:
            errors = result.get("errors") or []
            detail = f" — {errors[0]}" if errors else ""
            message = (
                f"Sync complete: {result.get('reconciled', 0)} found, "
                f"{result.get('sent', 0)} sent, "
                f"{result.get('failed', 0)} failed, "
                f"{result.get('pull_received', 0)} received{detail}"
            )
        self._dashboard_sync_status.setText(message)
        if self._sync_dialog:
            self._sync_dialog.setLabelText(message)
            self._sync_dialog.close()
        self._refresh_dashboard()

    def _sync_failed(self, error: str) -> None:
        logger.error("Dashboard sync failed: %s", error)
        self._dashboard_sync_status.setText(f"Sync failed: {error}")
        if self._sync_dialog:
            self._sync_dialog.setLabelText(f"Sync failed: {error}")
            self._sync_dialog.close()

    def _sync_thread_finished(self) -> None:
        self._sync_thread = None
        self._sync_worker = None
        if self._dashboard_sync_button:
            self._dashboard_sync_button.setEnabled(True)

    def _create_placeholder_page(self, title: str, description: str) -> QWidget:
        """
        Create placeholder content page.
        
        Args:
            title: Page title
            description: Page description
            
        Returns:
            QWidget page
        """
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(theme.spacing.LG, theme.spacing.LG, theme.spacing.LG, theme.spacing.LG)
        layout.setSpacing(theme.spacing.MD)
        
        title_label = Heading2(title)
        layout.addWidget(title_label)
        
        desc_label = SecondaryLabel(description)
        layout.addWidget(desc_label)
        
        layout.addStretch()
        
        page.setLayout(layout)
        return page

    def _on_sidebar_item_clicked(self, item_id: str) -> None:
        """Handle sidebar menu click."""
        self.sidebar.set_active_item(item_id)

        if item_id in {"products", "inventory", "suppliers", "orders", "pos", "sales_history", "my_sales", "customers", "finance", "reports", "users"}:
            self._open_module_window(item_id)
            logger.debug(f"Module window opened: {item_id}")
            return
        
        # Update content page (placeholder mapping)
        page_map = {
            "dashboard": 0,
            "users": 1,
            "reports": 2,
            "settings": 3,
        }
        
        if item_id in page_map:
            self.content_stack.setCurrentIndex(page_map[item_id])
            if item_id == "dashboard":
                self._refresh_dashboard()
        
        logger.debug(f"Menu item clicked: {item_id}")

    def _open_module_window(self, module_id: str) -> None:
        """Display an operational module inside the main application shell."""
        if module_id in self._module_pages:
            self.content_stack.setCurrentWidget(self._module_pages[module_id])
            # The admin may have changed prices or stock while this embedded
            # POS page was not visible. Refresh it every time it is opened.
            module = self._module_windows.get(module_id)
            if module_id == "pos" and module is not None and hasattr(module, "refresh"):
                module.refresh()
            return

        window = self._module_windows.get(module_id)
        if window is None:
            if module_id == "products":
                from app.ui.main.products_window import ProductListWindow
                window = ProductListWindow()
                window.add_product_clicked.connect(self._open_product_wizard)
                window.edit_product_clicked.connect(self._open_price_manager)
                window.product_edit_requested.connect(self._open_product_editor)
                window.delete_product_clicked.connect(self._deactivate_product)
            elif module_id == "inventory":
                from app.ui.main.inventory_dashboard import InventoryDashboard
                window = InventoryDashboard()
            elif module_id == "suppliers":
                from app.ui.main.supplier_window import SupplierWindow
                window = SupplierWindow()
            elif module_id == "pos":
                from app.ui.main.pos_terminal import POSTerminalWindow
                window = POSTerminalWindow()
            elif module_id in {"sales_history", "my_sales"}:
                from app.ui.main.sales_history_window import SalesHistoryWindow
                window = SalesHistoryWindow()
            elif module_id == "customers":
                from app.ui.main.customer_window import CustomerWindow
                window = CustomerWindow()
            elif module_id == "finance":
                from app.ui.main.finance_window import FinanceWindow
                window = FinanceWindow()
            elif module_id == "reports":
                from app.ui.main.reports_window import ReportsWindow
                window = ReportsWindow()
            elif module_id == "users":
                from app.ui.main.user_management_window import UserManagementWindow
                window = UserManagementWindow()
            else:
                from app.ui.main.purchase_order_form import PurchaseOrderWindow
                window = PurchaseOrderWindow()
            self._module_windows[module_id] = window
        self._embed_module(module_id, window)

    def _embed_module(self, module_id: str, window: QWidget) -> None:
        """Reparent a legacy module window into the central stacked workspace."""
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(theme.spacing.MD, theme.spacing.MD, theme.spacing.MD, theme.spacing.MD)
        back_button = GhostButton("← Back to Dashboard")
        back_button.clicked.connect(lambda: self._on_sidebar_item_clicked("dashboard"))
        page_layout.addWidget(back_button, 0, Qt.AlignLeft)

        if isinstance(window, QMainWindow):
            central = window.takeCentralWidget()
            if central is None:
                central = QWidget()
            page_layout.addWidget(central, 1)
            window.hide()
        else:
            page_layout.addWidget(window, 1)

        self._module_pages[module_id] = page
        self.content_stack.addWidget(page)
        self.content_stack.setCurrentWidget(page)

    def _open_product_wizard(self) -> None:
        from app.ui.main.product_registration_form import ProductRegistrationWizard
        wizard = ProductRegistrationWizard(self)
        self._product_wizard = wizard
        wizard.setWindowFlags(Qt.Widget)
        wizard.product_registered.connect(lambda _product_id: self._module_windows["products"].refresh())
        wizard.finished.connect(lambda _result: self._close_product_wizard(wizard))
        wizard_page = QWidget()
        layout = QVBoxLayout(wizard_page)
        layout.setContentsMargins(theme.spacing.MD, theme.spacing.MD, theme.spacing.MD, theme.spacing.MD)
        back_button = GhostButton("← Back to Products")
        back_button.clicked.connect(lambda: self._close_product_wizard(wizard))
        layout.addWidget(back_button, 0, Qt.AlignLeft)
        layout.addWidget(wizard, 1)
        self._product_wizard_page = wizard_page
        self.content_stack.addWidget(wizard_page)
        self.content_stack.setCurrentWidget(wizard_page)

    def _close_product_wizard(self, wizard) -> None:
        if hasattr(self, "_product_wizard_page"):
            self.content_stack.removeWidget(self._product_wizard_page)
            self._product_wizard_page.deleteLater()
            self._product_wizard_page = None
        wizard.deleteLater()
        self._on_sidebar_item_clicked("products")

    def _open_price_manager(self, product_id) -> None:
        """Open price management inside the main workspace."""
        from app.ui.main.price_management_dialog import PriceManagementDialog
        dialog = PriceManagementDialog(product_id, self)
        dialog.setWindowFlags(Qt.Widget)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(theme.spacing.MD, theme.spacing.MD, theme.spacing.MD, theme.spacing.MD)
        back = GhostButton("← Back to Products")
        back.clicked.connect(lambda: self._close_price_manager(dialog, page))
        layout.addWidget(back, 0, Qt.AlignLeft)
        layout.addWidget(dialog, 1)
        dialog.price_updated.connect(lambda _id: self._module_windows["products"].refresh())
        dialog.finished.connect(lambda _result: self._close_price_manager(dialog, page))
        self._price_manager_page = page
        self.content_stack.addWidget(page)
        self.content_stack.setCurrentWidget(page)

    def _open_product_editor(self, product_id) -> None:
        from app.ui.main.product_editor import ProductEditor
        editor = ProductEditor(product_id, self)
        editor.setWindowFlags(Qt.Widget)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(theme.spacing.MD, theme.spacing.MD, theme.spacing.MD, theme.spacing.MD)
        back = GhostButton("← Back to Products")
        back.clicked.connect(lambda: self._close_product_editor(editor, page))
        layout.addWidget(back, 0, Qt.AlignLeft)
        layout.addWidget(editor, 1)
        editor.saved.connect(lambda _id: self._module_windows["products"].refresh())
        editor.finished.connect(lambda _result: self._close_product_editor(editor, page))
        self._product_editor_page = page
        self.content_stack.addWidget(page)
        self.content_stack.setCurrentWidget(page)

    def _deactivate_product(self, product_id) -> None:
        from app.database.connection import get_session
        from app.services.product_service import ProductService
        session = get_session()
        try:
            product = ProductService(session).get_product(product_id)
            answer = QMessageBox.question(
                self, "Deactivate product",
                f"Deactivate '{product.name}'? It will no longer appear in POS.",
                QMessageBox.Yes | QMessageBox.No,
            )
            if answer == QMessageBox.Yes:
                ProductService(session).update_product(product_id, is_active=False)
                self._module_windows["products"].refresh()
        except Exception as error:
            QMessageBox.warning(self, "Product not updated", str(error))
        finally:
            session.close()

    def _close_product_editor(self, editor, page) -> None:
        self.content_stack.removeWidget(page)
        page.deleteLater()
        editor.deleteLater()
        self._on_sidebar_item_clicked("products")

    def _close_price_manager(self, dialog, page) -> None:
        self.content_stack.removeWidget(page)
        page.deleteLater()
        dialog.deleteLater()
        self._on_sidebar_item_clicked("products")

    def _on_logout_clicked(self) -> None:
        """Handle logout button click."""
        from app.ui.components.dialogs import ConfirmDialog
        
        def do_logout():
            try:
                auth_service = SessionService.get_current_context()
                if auth_service:
                    logger.info("User logging out")
                    SessionService.clear_current_context()
                self.logout.emit()
            except Exception as e:
                logger.error(f"Logout error: {str(e)}")
        
        dialog = ConfirmDialog(
            title="Logout",
            message="Are you sure you want to logout?",
            parent=self,
            on_yes=do_logout,
        )
        dialog.exec()

    def closeEvent(self, event) -> None:
        """Handle window close event."""
        logger.info("Main window closed")
        if self._dashboard_session is not None:
            self._dashboard_session.close()
        super().closeEvent(event)
