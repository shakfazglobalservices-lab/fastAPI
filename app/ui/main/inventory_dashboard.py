"""
Inventory dashboard.

Shows inventory status, low stock items, stock movements, and key metrics.
Styled to match the Sales History window (shared HISTORY_QSS, panels, tables).

Layout notes
------------
* The page body lives in a QScrollArea, so sections never get squashed when the
  window is short; they keep their natural height and the page scrolls instead.
* Metric cards have a fixed height and sit in one row of four.
"""

from datetime import datetime
from typing import List

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QFrame, QStackedWidget, QPushButton, QScrollArea, QProgressBar, QSizePolicy,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor

from app.core.logger import get_logger
from app.services.inventory_service import InventoryService
from app.database.connection import get_session
from app.ui.components.cards import add_soft_shadow
from app.ui.main.sales_history_window import (
    HISTORY_QSS, SalesHistoryWindow, _combo_arrow_path,
)

logger = get_logger(__name__)

# Styles that only the inventory screen needs (appended to HISTORY_QSS).
INVENTORY_QSS = """
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QWidget#scrollBody { background: transparent; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #C9D3E6; border-radius: 4px; min-height: 40px; }
QScrollBar::handle:vertical:hover { background: #9FB3D9; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

QLabel#updatedChip {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 23px;
    padding: 0px 18px; color: #43557A; font-size: 14px; font-weight: 600;
}

QFrame#metricCard { background-color: #FFFFFF; border: 1px solid #E1E8F5; border-radius: 18px; }
QLabel#metricCaption { font-size: 12px; font-weight: 700; color: #6B7A99; letter-spacing: 0.8px; }
QLabel#metricValue { font-size: 30px; font-weight: 800; color: #0B1534; }
QLabel#metricValueSmall { font-size: 26px; font-weight: 800; color: #0B1534; }
QLabel#metricDetail { font-size: 13px; color: #8190AD; }

QLabel#sectionTitle { font-size: 18px; font-weight: 700; color: #0B1534; }
QLabel#sectionSub { font-size: 13px; color: #6B7A99; }
QLabel#countPill {
    background-color: #EEF3FC; color: #43557A; border-radius: 14px;
    padding: 5px 14px; font-size: 12px; font-weight: 700;
}
QFrame#divider { background-color: #EDF1F8; border: none; max-height: 1px; min-height: 1px; }

QLabel#emptyTitle { font-size: 16px; font-weight: 700; color: #1F2A44; }
QLabel#emptyText { font-size: 13px; color: #6B7A99; }

QLabel#badgeHealthy  { background:#E6F7F2; color:#0A8F77; border:1px solid #BFEBDD; border-radius:15px; padding:5px 16px; font-size:15px; font-weight:700; }
QLabel#badgeWarning  { background:#FFF6E5; color:#B45309; border:1px solid #FCE2AE; border-radius:15px; padding:5px 16px; font-size:15px; font-weight:700; }
QLabel#badgeCritical { background:#FFF1F2; color:#BE123C; border:1px solid #FECDD3; border-radius:15px; padding:5px 16px; font-size:15px; font-weight:700; }

QProgressBar#healthBar { background-color: #EDF1F8; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; }
QProgressBar#healthBar::chunk { background-color: #10BFA4; border-radius: 3px; }
QProgressBar#healthBar[state="warning"]::chunk { background-color: #F59E0B; }
QProgressBar#healthBar[state="critical"]::chunk { background-color: #E11D48; }
"""

STATUS_COLORS = {"Critical": "#BE123C", "Warning": "#B45309"}


class InventoryDashboard(QMainWindow):
    """Inventory dashboard: inventory health, low stock items, key metrics."""

    def __init__(self):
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

    # ------------------------------------------------------------ helpers --

    @staticmethod
    def _button(text: str, object_name: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(object_name)
        button.setCursor(Qt.PointingHandCursor)
        return button

    @staticmethod
    def _label(text: str, object_name: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName(object_name)
        return label

    @staticmethod
    def _icon_badge(glyph: str, color: str, tint: str, size: int = 48) -> QLabel:
        badge = QLabel(glyph)
        badge.setFixedSize(size, size)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            f"background:{tint}; color:{color}; border:none; "
            f"border-radius:{size // 2}px; font-size:{int(size * 0.42)}px; font-weight:700;"
        )
        return badge

    def _metric_card(self, caption: str, value_widget: QLabel, detail: str,
                     glyph: str, color: str, tint: str, extra: QWidget = None) -> QFrame:
        card = QFrame()
        card.setObjectName("metricCard")
        card.setFixedHeight(140)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        add_soft_shadow(card, 22, 5, 26)

        row = QHBoxLayout(card)
        row.setContentsMargins(22, 18, 22, 18)
        row.setSpacing(12)

        col = QVBoxLayout()
        col.setSpacing(4)
        col.addWidget(self._label(caption, "metricCaption"))
        col.addStretch()
        col.addWidget(value_widget, 0, Qt.AlignLeft)
        if extra is not None:
            col.addWidget(extra)
        col.addWidget(self._label(detail, "metricDetail"))
        row.addLayout(col, 1)
        row.addWidget(self._icon_badge(glyph, color, tint), 0, Qt.AlignTop)
        return card

    def _section(self, title: str, subtitle: str, headers: list, fixed_widths: dict,
                 stretch_col: int, right_cols, empty_glyph: str, empty_color: str,
                 empty_tint: str, empty_title: str, empty_text: str):
        """Titled panel: header + count pill, divider, table / empty-state stack."""
        panel = SalesHistoryWindow._make_panel()
        panel.setMinimumHeight(310)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(self._label(title, "sectionTitle"))
        titles.addWidget(self._label(subtitle, "sectionSub"))
        head.addLayout(titles)
        head.addStretch()
        pill = self._label("0 items", "countPill")
        head.addWidget(pill, 0, Qt.AlignTop)
        layout.addLayout(head)

        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFrameShape(QFrame.NoFrame)
        layout.addWidget(divider)

        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        SalesHistoryWindow._style_table(table, fixed_widths, stretch_col, right_cols)

        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.setAlignment(Qt.AlignCenter)
        empty_layout.setSpacing(6)
        icon = self._icon_badge(empty_glyph, empty_color, empty_tint, 60)
        t = self._label(empty_title, "emptyTitle")
        s = self._label(empty_text, "emptyText")
        empty_layout.addWidget(icon, 0, Qt.AlignHCenter)
        empty_layout.addSpacing(6)
        empty_layout.addWidget(t, 0, Qt.AlignHCenter)
        empty_layout.addWidget(s, 0, Qt.AlignHCenter)

        stack = QStackedWidget()
        stack.addWidget(table)   # 0
        stack.addWidget(empty)   # 1
        stack.setCurrentIndex(1)
        layout.addWidget(stack, 1)
        return panel, table, stack, pill

    # ------------------------------------------------------------------ UI --

    def setup_ui(self):
        central = QWidget()
        central.setStyleSheet(HISTORY_QSS.replace("__ARROW__", _combo_arrow_path()) + INVENTORY_QSS)
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(12, 4, 12, 12)
        root.setSpacing(18)

        # ---- Header (same pattern as Sales History) ----
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(self._label("Inventory", "pageTitle"))
        title_box.addWidget(self._label("Monitor stock health, availability, and recent movement", "pageSubtitle"))
        header.addLayout(title_box)
        header.addStretch()
        self.updated_label = self._label("Updated --:--:--", "updatedChip")
        self.updated_label.setFixedHeight(46)
        header.addWidget(self.updated_label, 0, Qt.AlignVCenter)
        refresh = self._button("Refresh inventory", "btnPrimary")
        refresh.clicked.connect(self.refresh_dashboard)
        header.addWidget(refresh, 0, Qt.AlignVCenter)
        root.addLayout(header)

        # ---- Scrollable body ----
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        body.setObjectName("scrollBody")
        scroll.setWidget(body)
        root.addWidget(scroll, 1)

        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(2, 2, 10, 8)  # room for the card shadows
        body_layout.setSpacing(20)

        # ---- Metric cards: one row of four ----
        self.total_products_label = self._label("0", "metricValue")
        self.total_value_label = self._label("₦0.00", "metricValueSmall")
        self.low_stock_label = self._label("0", "metricValue")
        self.health_label = self._label("Healthy", "badgeHealthy")
        self.health_bar = QProgressBar()
        self.health_bar.setObjectName("healthBar")
        self.health_bar.setRange(0, 100)
        self.health_bar.setValue(100)
        self.health_bar.setTextVisible(False)
        self.health_bar.setProperty("state", "healthy")

        metrics = QHBoxLayout()
        metrics.setSpacing(18)
        metrics.addWidget(self._metric_card(
            "TOTAL PRODUCTS", self.total_products_label, "Active catalogue items",
            "▣", "#1479F5", "#E6F0FE"))
        metrics.addWidget(self._metric_card(
            "STOCK VALUE", self.total_value_label, "Current inventory valuation",
            "₦", "#0A8F77", "#E3F7F2"))
        metrics.addWidget(self._metric_card(
            "LOW STOCK", self.low_stock_label, "Items requiring attention",
            "!", "#B45309", "#FFF3DC"))
        metrics.addWidget(self._metric_card(
            "INVENTORY HEALTH", self.health_label, "Share of products above reorder level",
            "♥", "#7B45E8", "#F0E9FD", extra=self.health_bar))
        body_layout.addLayout(metrics)

        # ---- Low stock panel ----
        low_panel, self.low_stock_table, self.low_stock_stack, self.low_stock_pill = self._section(
            "Low stock items", "Products at or below their reorder level",
            ["PRODUCT", "CURRENT STOCK", "REORDER LEVEL", "SHORTAGE", "STATUS"],
            {1: 170, 2: 170, 3: 150, 4: 140}, 0, {1, 2, 3},
            "✓", "#0A8F77", "#E3F7F2",
            "All stock levels are healthy",
            "No product is below its reorder level right now.",
        )
        body_layout.addWidget(low_panel)

        # ---- Movements panel ----
        move_panel, self.movements_table, self.movements_stack, self.movements_pill = self._section(
            "Recent stock movements", "Latest stock in, stock out and adjustments",
            ["PRODUCT", "TYPE", "QUANTITY", "DATE", "NOTES"],
            {1: 150, 2: 140, 3: 190}, 4, {2},
            "⇄", "#1479F5", "#E6F0FE",
            "No stock movements yet",
            "Purchases, sales and adjustments will appear here.",
        )
        body_layout.addWidget(move_panel)
        body_layout.addStretch()

    # ---------------------------------------------------------------- data --

    def _set_health(self, status: str, total: int, low: int):
        text, badge = {
            "critical": ("Critical", "badgeCritical"),
            "warning": ("Warning", "badgeWarning"),
        }.get(status, ("Healthy", "badgeHealthy"))
        self.health_label.setText(text)
        self.health_label.setObjectName(badge)
        pct = 100 if total <= 0 else max(0, min(100, round((total - low) * 100 / total)))
        self.health_bar.setValue(pct)
        self.health_bar.setProperty("state", status if status in ("warning", "critical") else "healthy")
        # Re-polish so Qt re-applies the stylesheet after objectName/property changes.
        for w in (self.health_label, self.health_bar):
            w.style().unpolish(w)
            w.style().polish(w)

    def refresh_dashboard(self):
        """Refresh dashboard data."""
        try:
            summary = self.inventory_service.get_stock_summary()
            total = int(summary['total_products'])
            self.total_products_label.setText(str(total))
            self.total_value_label.setText(f"₦{summary['total_stock_value']:,.2f}")

            low_stock = self.inventory_service.get_low_stock_products()
            self.low_stock_label.setText(str(len(low_stock)))

            health = self.inventory_service.get_inventory_health_check()
            self._set_health(health['health_status'], total, len(low_stock))

            self.populate_low_stock_table(low_stock)
            self.populate_movements_table()

            self.updated_label.setText(f"Updated {datetime.now():%H:%M:%S}")
        except Exception as e:
            logger.error(f"Error refreshing dashboard: {e}")

    def populate_low_stock_table(self, low_stock_items: List):
        """Populate low stock table (shows empty state when nothing is low)."""
        count = len(low_stock_items)
        self.low_stock_table.setRowCount(count)
        self.low_stock_stack.setCurrentIndex(0 if count else 1)
        self.low_stock_pill.setText(f"{count} item{'s' if count != 1 else ''}")

        cell = SalesHistoryWindow._cell
        for row, item in enumerate(low_stock_items):
            product = item['product']
            self.low_stock_table.setItem(row, 0, cell(product.name))
            self.low_stock_table.setItem(row, 1, cell(str(item['current_level']), right=True))
            self.low_stock_table.setItem(row, 2, cell(str(item['reorder_level']), right=True))
            self.low_stock_table.setItem(row, 3, cell(str(item['shortage']), right=True))

            status = "Critical" if item['shortage'] > item['reorder_level'] else "Warning"
            status_item = cell(status)
            status_item.setForeground(QColor(STATUS_COLORS[status]))
            font = status_item.font()
            font.setBold(True)
            status_item.setFont(font)
            self.low_stock_table.setItem(row, 4, status_item)

    def populate_movements_table(self):
        """Populate recent movements table."""
        try:
            # TODO: connect to InventoryService.get_recent_movements and fill rows
            # with SalesHistoryWindow._cell(...). Empty state shows until then.
            rows = []
            self.movements_table.setRowCount(len(rows))
            self.movements_stack.setCurrentIndex(0 if rows else 1)
            self.movements_pill.setText(f"{len(rows)} movement{'s' if len(rows) != 1 else ''}")
        except Exception as e:
            logger.error(f"Error populating movements: {e}")

    def closeEvent(self, event):
        self.refresh_timer.stop()
        super().closeEvent(event)