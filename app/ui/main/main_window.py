"""
Main application window for Shakfaz Store.

Provides the core application shell with sidebar navigation,
top bar with user info, and main content area.
"""

from pathlib import Path
from typing import Optional, List, Dict, Callable
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QStackedWidget, QScrollArea, QGridLayout, QMessageBox, QProgressDialog,
    QFrame, QGroupBox, QCheckBox, QComboBox, QApplication
)
from PySide6.QtCore import Qt, Signal, QThread, QSize
from PySide6.QtGui import QIcon, QPixmap, QColor

from app.core.logger import get_logger
from app.services.session_service import SessionService
from app.ui.styles.theme import theme
from app.ui.styles.stylesheet import get_stylesheet, compact_stylesheet
from app.ui.styles.icons import StandardIcons, IconFactory
from app.ui.components.buttons import GhostButton, SecondaryButton
from app.ui.components.labels import Heading2, SecondaryLabel
from app.ui.components.cards import (
    SidePanel, TopBar, PageBackground, NavButton, GradientBanner, MetricCard,
    SoftCard, glyph_pixmap, circle_icon_pixmap, add_soft_shadow,
)
from app.database.connection import get_session
from app.database.models.sales import SalesOrder, SalesOrderStatus
from app.database.models.inventory import StockMovement
from app.services.sales_service import money
from app.services.sync_service import SyncService
from app.ui.components.sync_worker import SyncWorker
from app.ui.main.sync_status_dialog import SyncStatusDialog
from app.ui.main.sales_history_window import HISTORY_QSS
from app.ui.main.reports_window import REPORTS_QSS, _combo_arrow_path
from datetime import datetime, timedelta
from sqlalchemy import func

logger = get_logger(__name__)


class SidebarMenu(SidePanel):
    """Sidebar navigation menu."""

    item_clicked = Signal(str)

    # Vector icon used for each menu item id (drawn in cards.draw_glyph).
    _GLYPHS = {
        "dashboard": "grid",
        "products": "cube",
        "inventory": "home",
        "suppliers": "people",
        "orders": "doc",
        "users": "people",
        "reports": "bars",
        "audit": "doc",
        "customers": "people",
        "finance": "doc",
        "sales_history": "bars",
        "my_sales": "bars",
        "pos": "cart",
        "settings": "gear",
    }

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize sidebar menu."""
        super().__init__(width=theme.components.SIDEBAR_WIDTH, parent=parent)
        self._buttons: Dict[str, NavButton] = {}
        self._more_button: Optional[NavButton] = None
        self._more_children: List[str] = []
        self._more_expanded = False
        self._setup_ui()

    def _setup_ui(self) -> None:
        """Setup sidebar UI."""
        lay = self.layout()
        lay.setContentsMargins(16, 22, 16, 22)
        lay.setSpacing(8)

        # Store logo. Keep the full supplied mark visible by scaling it
        # proportionally instead of cropping it into a small icon.
        logo_holder = QWidget()
        logo_holder.setObjectName("sidebarLogo")
        logo_layout = QVBoxLayout(logo_holder)
        logo_layout.setContentsMargins(0, 0, 0, 0)
        logo_layout.setSpacing(0)
        logo_image = QLabel()
        logo_image.setAlignment(Qt.AlignCenter)
        box = max(120, theme.components.SIDEBAR_WIDTH - 40)
        logo_image.setMinimumHeight(min(box, 190))
        logo_path = Path(__file__).resolve().parents[2] / "assets" / "shakfaz_logo.png"
        logo_pixmap = QPixmap(str(logo_path))
        if not logo_pixmap.isNull():
            logo_image.setPixmap(logo_pixmap.scaled(box, 190, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo_layout.addWidget(logo_image)
        lay.addWidget(logo_holder, 0)

        # Keep navigation in its own scrollable viewport. This prevents an
        # expanded More group from pushing menu items over the fixed logo.
        self._nav_scroll = QScrollArea()
        self._nav_scroll.setObjectName("sidebarScroll")
        self._nav_scroll.setWidgetResizable(True)
        self._nav_scroll.setFrameShape(QFrame.NoFrame)
        self._nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._nav_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._nav_scroll.setStyleSheet(
            "QScrollArea#sidebarScroll { background: transparent; border: none; }"
            "QScrollArea#sidebarScroll > QWidget > QWidget { background: transparent; }"
        )

        self._nav_content = QWidget()
        self._nav_content.setObjectName("sidebarNav")
        self._nav_layout = QVBoxLayout(self._nav_content)
        self._nav_layout.setContentsMargins(0, 0, 0, 0)
        self._nav_layout.setSpacing(6)
        self._nav_layout.addStretch()
        self._nav_scroll.setWidget(self._nav_content)
        lay.addWidget(self._nav_scroll, 1)

        # Menu items are added dynamically to _nav_layout.

    def _insert(self, widget: QWidget) -> None:
        """Insert a widget just before the bottom stretch."""
        self._nav_layout.insertWidget(self._nav_layout.count() - 1, widget)

    def add_menu_item(self, label: str, item_id: str, icon_name: Optional[str] = None,
                      sub: bool = False) -> None:
        """
        Add menu item to sidebar.

        Args:
            label: Item label
            item_id: Unique item identifier
            icon_name: Fallback glyph name (the glyph mapped to item_id wins)
            sub: Render as an indented sub-item
        """
        glyph = self._GLYPHS.get(item_id, icon_name or "doc")
        button = NavButton(label, glyph, sub=sub)
        button.clicked.connect(lambda _checked=False, i=item_id: self.item_clicked.emit(i))
        self._insert(button)
        self._buttons[item_id] = button

    def add_separator(self) -> None:
        """Add a thin divider line between menu groups."""
        holder = QWidget()
        holder.setFixedHeight(22)
        holder_layout = QVBoxLayout(holder)
        holder_layout.setContentsMargins(14, 10, 14, 10)
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("background-color: rgba(255, 255, 255, 0.22);")
        holder_layout.addWidget(line)
        self._insert(holder)

    def add_collapsible_menu(self, items: List[tuple[str, str, Optional[str]]]) -> None:
        """Add an in-panel expandable group for secondary admin navigation."""
        self._more_children = [item_id for _, item_id, _ in items]
        self._more_button = NavButton("More", "dots")
        self._more_button.clicked.connect(self._toggle_more)
        self._update_more_label()
        self._insert(self._more_button)

        for label, item_id, icon_name in items:
            self.add_menu_item(label, item_id, icon_name, sub=True)
            self._buttons[item_id].setVisible(False)

    def _update_more_label(self) -> None:
        if self._more_button:
            self._more_button.setText(f"More   {'▴' if self._more_expanded else '▾'}")

    def _toggle_more(self) -> None:
        self._more_expanded = not self._more_expanded
        self._update_more_label()
        for item_id in self._more_children:
            self._buttons[item_id].setVisible(self._more_expanded)

    def _expand_more_for(self, item_id: str) -> None:
        if item_id in self._more_children and not self._more_expanded:
            self._toggle_more()

    def set_active_item(self, item_id: str) -> None:
        """Highlight the active menu item (blue pill with glow)."""
        self._expand_more_for(item_id)
        for bid, button in self._buttons.items():
            button.set_active(bid == item_id)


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
        self.setWindowState(Qt.WindowMaximized)
        self._module_windows: Dict[str, QWidget] = {}
        self._module_pages: Dict[str, QWidget] = {}
        self._dashboard_session = None
        self._dashboard_values = {}
        self._sync_thread = None
        self._sync_worker = None
        self._sync_dialog = None
        self._dashboard_sync_button = None
        
        # Keep the visual theme readable on smaller salesperson laptops too.
        # The adjustment is display-based, never role-based, so users on the
        # same machine always see the same density.
        screen = self.screen() or QApplication.primaryScreen()
        screen_width = screen.availableGeometry().width() if screen else 1920
        self._ui_density = 0.84 if screen_width <= 1440 else (0.92 if screen_width <= 1600 else 1.0)
        self.setStyleSheet(compact_stylesheet(get_stylesheet(), self._ui_density))
        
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

        # Right panel (top bar + content) on a soft lavender gradient
        right_widget = PageBackground()
        self._page_background = right_widget
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # Top bar
        self.top_bar = TopBar(height=76)
        self._setup_top_bar()
        right_layout.addWidget(self.top_bar)

        # Content area (transparent so the gradient shows through)
        self.content_stack = QStackedWidget()
        self.content_stack.setStyleSheet("QStackedWidget { background-color: transparent; }")
        right_layout.addWidget(self.content_stack, 1)

        # Decorative waves only behind the dashboard page
        self.content_stack.currentChanged.connect(
            lambda index: self._page_background.set_waves(index == 0)
        )

        main_layout.addWidget(right_widget, 1)

        # Setup sidebar menu items (role-based)
        self._setup_menu_items()

        # Setup content pages
        self._setup_content_pages()

    def _setup_top_bar(self) -> None:
        """Setup top bar with user info and logout."""
        auth_context = SessionService.get_current_context()

        if auth_context:
            # Avatar
            avatar = QLabel()
            avatar.setFixedSize(40, 40)
            avatar.setPixmap(circle_icon_pixmap("user", "#233669", "#0C1740", 40, glyph_scale=0.6))
            self.top_bar.add_widget(avatar)

            # User info
            user_label = QLabel(f"User: {auth_context.username}")
            user_label.setStyleSheet("font-size: 17px; font-weight: 600; color: #0B1534;")
            self.top_bar.add_widget(user_label)

            # Role badge
            role_label = QLabel(f"({auth_context.role})")
            role_label.setStyleSheet("font-size: 16px; color: #2563EB;")
            self.top_bar.add_widget(role_label)

            # Stretch
            self.top_bar.add_stretch()

            # Logout button
            logout_button = QPushButton("Logout")
            logout_button.setObjectName("navyButton")
            logout_button.setCursor(Qt.PointingHandCursor)
            logout_button.setFixedHeight(46)
            logout_button.setIcon(QIcon(glyph_pixmap("logout", 20, "#FFFFFF", pad_right=8)))
            logout_button.setIconSize(QSize(28, 20))
            add_soft_shadow(logout_button, 18, 4, 70, (10, 30, 90))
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
            self.sidebar.add_separator()
        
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

        # Dashboard is the landing page, so highlight it initially
        self.sidebar.set_active_item("dashboard")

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
        settings_page = self._create_settings_page()
        self.content_stack.addWidget(settings_page)
        
        # Set default
        self.content_stack.setCurrentIndex(0)

    def _create_dashboard_page(self) -> QWidget:
        """Create the role-aware operational dashboard."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 6, 28, 24)
        layout.setSpacing(18)

        context = SessionService.get_current_context()
        role = context.role if context else "User"

        # Hero banner
        banner = GradientBanner(
            "Good day, welcome back 👋",
            f"Here is your operational overview for {role.lower()} • Shakfaz Store",
        )
        layout.addWidget(banner)

        # KPI cards (2 x 2)
        metrics = QGridLayout()
        metrics.setHorizontalSpacing(20)
        metrics.setVerticalSpacing(18)
        metrics.setColumnStretch(0, 1)
        metrics.setColumnStretch(1, 1)
        metric_data = [
            ("Sales today", "—", "Completed sales total",
             "#1479F5", ("#2FA2FF", "#0A5FEF"), "cart",
             [0.12, 0.30, 0.52, 0.38, 0.34, 0.50, 0.74, 0.96, 0.80, 0.90]),
            ("Transactions", "—", "Completed orders today",
             "#10BFA4", ("#2BDCB8", "#0A9E88"), "sync",
             [0.10, 0.34, 0.28, 0.46, 0.38, 0.58, 0.50, 0.76, 0.92, 0.82]),
            ("Inventory units", "—", "Current movement balance",
             "#7B45E8", ("#A173FF", "#6A35DE"), "cube",
             [0.14, 0.30, 0.46, 0.36, 0.40, 0.60, 0.72, 0.94, 0.78, 0.88]),
            ("Cloud sync", "Offline-first", "Local data remains available without internet.",
             "#F59E0B", ("#FFBE42", "#F08300"), "cloud",
             [0.16, 0.30, 0.48, 0.34, 0.40, 0.56, 0.70, 0.92, 0.80, 0.86]),
        ]
        for index, (label, value, detail, accent, icon_colors, glyph, points) in enumerate(metric_data):
            card = MetricCard(label, value, detail, accent, icon_colors, glyph, points)
            self._dashboard_values[label] = card.value_label
            metrics.addWidget(card, index // 2, index % 2)
        layout.addLayout(metrics)

        # Recent activity + action buttons
        activity_card = SoftCard()
        header = QHBoxLayout()
        header.setSpacing(12)
        activity_icon = QLabel()
        activity_icon.setFixedSize(40, 40)
        activity_icon.setPixmap(circle_icon_pixmap("clock", "#9B6BFF", "#6A35DE", 40, glyph_scale=0.6))
        header.addWidget(activity_icon)
        activity_title = QLabel("Recent activity")
        activity_title.setStyleSheet("font-size: 22px; font-weight: 700; color: #0B1534;")
        header.addWidget(activity_title)
        header.addStretch()
        more_dots = QLabel("•••")
        more_dots.setStyleSheet("font-size: 20px; font-weight: 700; color: #1D5BEA;")
        header.addWidget(more_dots)
        activity_card.add_layout(header)

        self._dashboard_activity = QLabel("Loading activity…")
        self._dashboard_activity.setWordWrap(True)
        self._dashboard_activity.setContentsMargins(52, 0, 0, 0)
        self._dashboard_activity.setStyleSheet("font-size: 16px; color: #1F2A44;")
        activity_card.add_widget(self._dashboard_activity)

        dashboard_actions = QHBoxLayout()
        dashboard_actions.setSpacing(16)
        refresh = self._make_dashboard_button("Refresh dashboard", "sync", "greenButton")
        refresh.clicked.connect(self._refresh_dashboard)
        dashboard_actions.addWidget(refresh)
        sync = self._make_dashboard_button("Sync now", "sync", "navyButton")
        sync.clicked.connect(self._sync_now)
        dashboard_actions.addWidget(sync)
        self._dashboard_sync_button = sync
        details = self._make_dashboard_button("Sync details", "broom", "navyButton")
        details.clicked.connect(self._show_sync_details)
        dashboard_actions.addWidget(details)

        divider = QFrame()
        divider.setFixedSize(2, 42)
        divider.setStyleSheet("background-color: #CBD6EA;")
        dashboard_actions.addSpacing(6)
        dashboard_actions.addWidget(divider)
        dashboard_actions.addSpacing(6)

        self._dashboard_sync_dot = QLabel()
        self._dashboard_sync_dot.setFixedSize(12, 12)
        dashboard_actions.addWidget(self._dashboard_sync_dot)
        self._dashboard_sync_status = QLabel("Sync ready")
        self._dashboard_sync_status.setStyleSheet("font-size: 16px; color: #1F2A44;")
        dashboard_actions.addWidget(self._dashboard_sync_status)
        self._set_sync_status("Sync ready", "ready")
        dashboard_actions.addStretch()
        activity_card.add_layout(dashboard_actions)

        layout.addWidget(activity_card)
        layout.addStretch()
        self._dashboard_session = get_session()
        self._refresh_dashboard()
        return page

    def _make_dashboard_button(self, text: str, glyph: str, object_name: str) -> QPushButton:
        """Rounded gradient action button with a vector icon (styled in stylesheet.py)."""
        button = QPushButton(text)
        button.setObjectName(object_name)
        button.setCursor(Qt.PointingHandCursor)
        button.setFixedHeight(54)
        button.setIcon(QIcon(glyph_pixmap(glyph, 22, "#FFFFFF", pad_right=10)))
        button.setIconSize(QSize(32, 22))
        shadow_color = (8, 150, 120) if object_name == "greenButton" else (10, 30, 90)
        add_soft_shadow(button, 16, 4, 60, shadow_color)
        return button

    def _set_sync_status(self, text: str, state: str = "ready") -> None:
        """Update the sync status text and its coloured dot (ready / busy / error)."""
        colors = {"ready": "#12B981", "busy": "#F59E0B", "error": "#EF4444"}
        self._dashboard_sync_status.setText(text)
        self._dashboard_sync_dot.setStyleSheet(
            f"background-color: {colors.get(state, colors['ready'])}; border-radius: 6px;"
        )

    def _set_metric_text(self, key: str, text: str) -> None:
        """Set a KPI value, shrinking the font for long amounts so it never clips."""
        label = self._dashboard_values.get(key)
        if label is None:
            return
        size = 36 if len(text) <= 8 else 32 if len(text) <= 13 else 26 if len(text) <= 17 else 21
        label.setStyleSheet(f"font-size: {size}px; font-weight: 800; color: #0B1534;")
        label.setText(text)


    def _show_sync_details(self) -> None:
        """Open the durable sync monitor for the current installation."""
        dialog = SyncStatusDialog(self)
        dialog.exec()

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
        self._set_metric_text("Sales today", f"NGN {total:,.2f}")
        self._set_metric_text("Transactions", str(len(orders)))
        self._set_metric_text("Inventory units", f"{movement_total:,.2f}")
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
        self._set_sync_status("Syncing local records…", "busy")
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
        self._set_sync_status(message, "ready")
        if self._sync_dialog:
            self._sync_dialog.setLabelText(message)
            self._sync_dialog.close()
        self._refresh_dashboard()
        # Pull projection writes into the shared local database. Refresh any
        # already-open data screens immediately so a salesperson can use a
        # newly synced product/price without reopening the application, and
        # an owner can see newly pulled sales without navigating away first.
        for module in self._module_windows.values():
            if hasattr(module, "refresh"):
                try:
                    module.refresh()
                except Exception:
                    logger.exception("Failed to refresh a module after sync")

    def _sync_failed(self, error: str) -> None:
        logger.error("Dashboard sync failed: %s", error)
        self._set_sync_status(f"Sync failed: {error}", "error")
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

    def _create_settings_page(self) -> QWidget:
        """Create Settings using the same structured panels as Operational Reports."""
        page = QWidget()
        page.setObjectName("settingsRoot")
        page.setStyleSheet(REPORTS_QSS.replace("__ARROW__", _combo_arrow_path()))
        root = QVBoxLayout(page)
        root.setContentsMargins(28, 20, 28, 28)
        root.setSpacing(18)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Configure this workstation, synchronization, and application preferences")
        subtitle.setObjectName("pageSubtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()
        status = QLabel("●  System ready")
        status.setObjectName("syncStatus")
        status.setStyleSheet("color: #0BA783; font-weight: 700;")
        header.addWidget(status)
        root.addLayout(header)

        stats = QHBoxLayout()
        stats.setSpacing(16)
        for caption, value, color in (
            ("APPLICATION", "Shakfaz Store", "#1D4ED8"),
            ("DATA MODE", "Offline-first", "#0B8F8F"),
            ("DATABASE", "SQLite local", "#7C3AED"),
            ("VERSION", "1.0.0", "#BE123C"),
        ):
            card = QFrame()
            card.setObjectName("statCard")
            add_soft_shadow(card, 22, 5, 26)
            card.setMinimumHeight(108)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(22, 18, 22, 18)
            card_layout.addWidget(self._settings_label(caption, "statCaption"))
            value_label = self._settings_label(value, "statValue")
            value_label.setStyleSheet(f"color: {color};")
            card_layout.addWidget(value_label)
            card_layout.addStretch()
            stats.addWidget(card, 1)
        root.addLayout(stats)

        middle = QHBoxLayout()
        middle.setSpacing(16)

        sync_panel = QFrame()
        sync_panel.setObjectName("panel")
        add_soft_shadow(sync_panel, 22, 5, 26)
        sync_layout = QVBoxLayout(sync_panel)
        sync_layout.setContentsMargins(22, 18, 22, 18)
        sync_layout.setSpacing(10)
        sync_layout.addWidget(self._settings_label("Cloud synchronization", "panelTitle"))
        sync_layout.addWidget(self._settings_label("Manage the connection used to push and pull records.", "panelHint"))
        sync_layout.addWidget(self._settings_divider())
        sync_layout.addWidget(self._settings_row("Connection mode", "Offline-first"))
        sync_layout.addWidget(self._settings_row("Device identity", "Automatically assigned for this installation"))
        sync_layout.addWidget(self._settings_row("Local safety", "Records remain available without internet"))
        sync_layout.addStretch()
        details = QPushButton("View sync details")
        details.setObjectName("btnPrimary")
        details.clicked.connect(self._show_sync_details)
        sync_layout.addWidget(details, 0, Qt.AlignLeft)
        middle.addWidget(sync_panel, 1)

        appearance_panel = QFrame()
        appearance_panel.setObjectName("panel")
        add_soft_shadow(appearance_panel, 22, 5, 26)
        appearance_layout = QVBoxLayout(appearance_panel)
        appearance_layout.setContentsMargins(22, 18, 22, 18)
        appearance_layout.setSpacing(12)
        appearance_layout.addWidget(self._settings_label("Appearance", "panelTitle"))
        appearance_layout.addWidget(self._settings_label("Personalize the workspace presentation.", "panelHint"))
        appearance_layout.addWidget(self._settings_divider())
        appearance_layout.addWidget(self._settings_label("Theme", "fieldCaption"))
        theme_combo = QComboBox()
        theme_combo.setObjectName("reportCombo")
        theme_combo.addItems(["Shakfaz modern blue", "System default"])
        theme_combo.setEnabled(False)
        appearance_layout.addWidget(theme_combo)
        compact = QCheckBox("Use compact tables")
        compact.setEnabled(False)
        appearance_layout.addWidget(compact)
        appearance_layout.addWidget(self._settings_label("Theme controls are reserved for a future preference update.", "panelHint"))
        appearance_layout.addStretch()
        middle.addWidget(appearance_panel, 1)
        root.addLayout(middle)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        workstation = self._settings_panel("Workstation", "This installation uses a protected local database for offline operation.", [
            ("Database", "SQLite local store"),
            ("Device", "Automatically identified"),
            ("Security", "Authenticated user session"),
        ])
        about = self._settings_panel("About Shakfaz Store", "A reliable offline-first workspace for store operations.", [
            ("Release", "Version 1.0.0"),
            ("Interface", "Modern responsive desktop UI"),
            ("Support", "Use Sync details for diagnostics"),
        ])
        bottom.addWidget(workstation, 1)
        bottom.addWidget(about, 1)
        root.addLayout(bottom)
        root.addStretch()
        return page

    @staticmethod
    def _settings_label(text: str, object_name: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName(object_name)
        return label

    @staticmethod
    def _settings_divider() -> QFrame:
        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFrameShape(QFrame.HLine)
        return divider

    def _settings_row(self, caption: str, value: str) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._settings_label(caption, "rowKey"))
        layout.addStretch()
        layout.addWidget(self._settings_label(value, "rowValue"))
        return row

    def _settings_panel(self, title: str, hint: str, rows: list[tuple[str, str]]) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        add_soft_shadow(panel, 22, 5, 26)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(10)
        layout.addWidget(self._settings_label(title, "panelTitle"))
        layout.addWidget(self._settings_label(hint, "panelHint"))
        for caption, value in rows:
            layout.addWidget(self._settings_divider())
            layout.addWidget(self._settings_row(caption, value))
        layout.addStretch()
        return panel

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
            elif module_id == "orders" and module is not None and hasattr(module, "refresh"):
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
                from app.ui.main.purchase_order_form import PurchaseOrderWindow
                window = PurchaseOrderWindow()
            elif module_id == "pos":
                from app.ui.main.pos_terminal import POSTerminalWindow
                window = POSTerminalWindow()
            elif module_id in {"sales_history", "my_sales"}:
                from app.ui.main.sales_history_window import SalesHistoryWindow
                window = SalesHistoryWindow()
                window.open_order_in_pos.connect(self._open_order_in_pos)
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
                from app.ui.main.orders_window import OrdersWindow
                window = OrdersWindow()
            self._module_windows[module_id] = window
        self._embed_module(module_id, window)

    def _open_order_in_pos(self, order_id: str) -> None:
        """Route a paused sale from Sales History into the existing POS page."""
        self._open_module_window("pos")
        pos = self._module_windows.get("pos")
        if pos is not None and hasattr(pos, "load_existing_order"):
            pos.load_existing_order(order_id)

    @staticmethod
    def _style_back_button(button: QPushButton) -> None:
        """Clean text-style 'back' link instead of a solid block button."""
        button.setCursor(Qt.PointingHandCursor)
        button.setStyleSheet("""
            QPushButton {
                background-color: transparent; color: #1D4ED8; border: none;
                border-radius: 10px; padding: 8px 14px; min-height: 0px;
                font-size: 15px; font-weight: 600;
            }
            QPushButton:hover { background-color: rgba(37, 99, 235, 0.10); }
        """)

    def _embed_module(self, module_id: str, window: QWidget) -> None:
        """Reparent a legacy module window into the central stacked workspace."""
        page = QWidget()
        page.setObjectName("modulePage")
        page.setAttribute(Qt.WA_StyledBackground, True)
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(theme.spacing.MD, theme.spacing.MD, theme.spacing.MD, theme.spacing.MD)
        back_button = SecondaryButton("← Back to Dashboard")
        self._style_back_button(back_button)
        back_button.clicked.connect(lambda: self._on_sidebar_item_clicked("dashboard"))
        page_layout.addWidget(back_button, 0, Qt.AlignLeft)

        if isinstance(window, QMainWindow):
            central = window.takeCentralWidget()
            if central is None:
                central = QWidget()
            page_layout.addWidget(central, 1)
            # A central widget taken from a standalone QMainWindow can retain
            # its hidden state after reparenting. Explicitly restore visibility
            # so embedded modules cannot appear as a blank page.
            central.setVisible(True)
            central.show()
            window.hide()
        else:
            page_layout.addWidget(window, 1)
            window.setVisible(True)
            window.show()

        self._compact_widget_styles(window)

        self._module_pages[module_id] = page
        self.content_stack.addWidget(page)
        self.content_stack.setCurrentWidget(page)
        page.show()

    def _compact_widget_styles(self, root: QWidget) -> None:
        """Apply the shell's compact density to a module's inline QSS."""
        factor = getattr(self, "_ui_density", 1.0)
        if factor >= 0.999:
            return
        for widget in [root, *root.findChildren(QWidget)]:
            if widget.property("shakfazDensityApplied"):
                continue
            stylesheet = widget.styleSheet()
            if stylesheet:
                widget.setStyleSheet(compact_stylesheet(stylesheet, factor))
            widget.setProperty("shakfazDensityApplied", True)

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
        self._style_back_button(back_button)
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
        self._style_back_button(back)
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
        self._style_back_button(back)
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
