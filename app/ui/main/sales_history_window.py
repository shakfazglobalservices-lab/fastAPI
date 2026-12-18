"""Completed sales history and invoice reprint window."""

from datetime import datetime
from pathlib import Path
from uuid import UUID

from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QProgressDialog, QHeaderView,
    QComboBox, QInputDialog, QStackedWidget, QFrame,
)
from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtGui import QColor

from app.database.connection import get_session
from app.database.models.sales import SalesOrder, SalesOrderItem, SalesOrderStatus
from app.database.models.product import ProductUnit, Product
from app.services.invoice_service import InvoiceService
from app.services.sales_service import money
from app.services.sync_service import SyncService
from app.services.sales_service import SalesService
from app.services.session_service import SessionService
from app.ui.components.cards import add_soft_shadow
from app.ui.components.sync_worker import SyncWorker
from app.ui.main.sync_status_dialog import SyncStatusDialog

HISTORY_QSS = """
QLabel#pageTitle { font-size: 28px; font-weight: 800; color: #0B1534; }
QLabel#pageSubtitle { font-size: 14px; color: #5B6B8C; }
QLabel#chip {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 17px;
    padding: 8px 16px; color: #1F2A44; font-size: 14px; font-weight: 600;
}
QLabel#fieldCaption { font-size: 14px; font-weight: 600; color: #43557A; }
QLabel#syncStatus { font-size: 14px; color: #43557A; }
QLabel#hint { color: #6B7A99; font-size: 13px; }
QFrame#panel { background-color: #FFFFFF; border: 1px solid #E1E8F5; border-radius: 18px; }

QComboBox#historyCombo {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 0px 14px; min-height: 44px; font-size: 15px; color: #0B1534;
}
QComboBox#historyCombo:hover { border: 1px solid #9FB3D9; }
QComboBox#historyCombo:focus { border: 2px solid #2563EB; }
QComboBox#historyCombo::drop-down { border: none; width: 34px; }
QComboBox#historyCombo::down-arrow {
    image: url(__ARROW__); width: 14px; height: 14px; margin-right: 10px;
}
QComboBox#historyCombo QAbstractItemView {
    background-color: #FFFFFF; color: #0B1534; border: 1px solid #DCE4F3;
    selection-background-color: #DCE9FF; selection-color: #0B1534; outline: none;
}

QTableWidget#historyTable {
    background-color: transparent; border: none; gridline-color: transparent;
    alternate-background-color: #F8FAFE; font-size: 15px; color: #0B1534;
    selection-background-color: #DCE9FF; selection-color: #0B1534;
}
QTableWidget#historyTable::item { padding: 0px 12px; border-bottom: 1px solid #EDF1F8; }
QTableWidget#historyTable::item:selected { background-color: #DCE9FF; color: #0B1534; }
QTableWidget#historyTable QHeaderView::section {
    background-color: #F1F5FB; color: #43557A; border: none;
    border-bottom: 1px solid #DCE4F3; padding: 0px 15px; min-height: 42px;
    font-size: 12px; font-weight: 700; letter-spacing: 0.5px;
}

QPushButton { min-height: 0px; }
QPushButton#btnPrimary, QPushButton#btnOutline, QPushButton#btnDanger, QPushButton#btnSuccess {
    border-radius: 12px; padding: 0px 20px; min-height: 46px; font-size: 15px; font-weight: 600;
}
QPushButton#btnPrimary {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2F7BFF, stop:1 #1556E6);
    color: #FFFFFF;
}
QPushButton#btnPrimary:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4A8DFF, stop:1 #1F63F0);
}
QPushButton#btnPrimary:pressed { background-color: #1246C2; }
QPushButton#btnSuccess {
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #17D1A6, stop:1 #0BA783);
    color: #FFFFFF;
}
QPushButton#btnSuccess:hover { background-color: #14C29A; }
QPushButton#btnOutline { background-color: #FFFFFF; color: #1F2A44; border: 1px solid #CBD6EA; }
QPushButton#btnOutline:hover { background-color: #F1F5FB; border: 1px solid #9FB3D9; }
QPushButton#btnDanger { background-color: #FFF1F2; color: #BE123C; border: 1px solid #FECDD3; }
QPushButton#btnDanger:hover { background-color: #FFE4E6; }
QPushButton#btnPrimary:disabled, QPushButton#btnSuccess:disabled {
    background-color: #C9D3E6; color: #F4F7FC;
}
QPushButton#btnOutline:disabled, QPushButton#btnDanger:disabled {
    background-color: #F3F6FB; color: #A3B0C8; border: 1px solid #E1E8F5;
}
QPushButton#linkButton {
    background-color: transparent; color: #1D4ED8; border: none; border-radius: 10px;
    padding: 8px 14px; font-size: 15px; font-weight: 600;
}
QPushButton#linkButton:hover { background-color: rgba(37, 99, 235, 0.10); }
"""


def _combo_arrow_path() -> str:
    """Write a small chevron PNG (once) for the combo-box drop-down arrow."""
    import tempfile
    from PySide6.QtGui import QPainter, QPen, QPixmap, QPolygonF
    from PySide6.QtCore import QPointF
    path = Path(tempfile.gettempdir()) / "shakfaz_combo_arrow.png"
    if not path.exists():
        pixmap = QPixmap(28, 28)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(QColor("#43557A"), 3)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.drawPolyline(QPolygonF([QPointF(7, 10), QPointF(14, 18), QPointF(21, 10)]))
        painter.end()
        pixmap.save(str(path), "PNG")
    return path.as_posix()


STATUS_COLORS = {"completed": "#0A8F77", "draft": "#B45309", "cancelled": "#BE123C", "void": "#BE123C"}


class SalesHistoryWindow(QMainWindow):
    """Show completed sales and allow standard or thermal reprints."""

    open_order_in_pos = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Sales History")
        self.setMinimumSize(980, 620)
        self.session = get_session()
        self.invoice_service = InvoiceService(self.session)
        self.sync_service = SyncService(self.session)
        self.sales_service = SalesService(self.session)
        self.context = SessionService.require_auth()
        self._sync_status = QLabel("Sync ready")
        self._sync_thread = None
        self._sync_worker = None
        self._sync_dialog = None
        self._setup_ui()
        self._load_sales()

    # ------------------------------------------------------------------ UI --

    @staticmethod
    def _button(text: str, object_name: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(object_name)
        button.setCursor(Qt.PointingHandCursor)
        return button

    @staticmethod
    def _make_panel() -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        add_soft_shadow(panel, 22, 5, 26)
        return panel

    @staticmethod
    def _cell(text: str, right: bool = False) -> QTableWidgetItem:
        item = QTableWidgetItem(str(text))
        align = Qt.AlignRight if right else Qt.AlignLeft
        item.setTextAlignment(int(align | Qt.AlignVCenter))
        return item

    @staticmethod
    def _style_table(table: QTableWidget, fixed_widths: dict, stretch_col: int, right_cols) -> None:
        table.setObjectName("historyTable")
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.setFrameShape(QFrame.NoFrame)
        table.setFocusPolicy(Qt.NoFocus)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(48)
        header = table.horizontalHeader()
        header.setHighlightSections(False)
        header.setSectionResizeMode(stretch_col, QHeaderView.Stretch)
        for column, width in fixed_widths.items():
            header.setSectionResizeMode(column, QHeaderView.Fixed)
            table.setColumnWidth(column, width)
        for column in range(table.columnCount()):
            header_item = table.horizontalHeaderItem(column)
            if header_item is not None:
                align = Qt.AlignRight if column in right_cols else Qt.AlignLeft
                header_item.setTextAlignment(int(align | Qt.AlignVCenter))

    def _setup_ui(self) -> None:
        central = QWidget()
        central.setStyleSheet(HISTORY_QSS.replace("__ARROW__", _combo_arrow_path()))
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 4, 12, 16)
        self.pages = QStackedWidget()
        root.addWidget(self.pages)

        # ---------------------------------------------------- List page ----
        list_page = QWidget()
        self.pages.addWidget(list_page)
        layout = QVBoxLayout(list_page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("Sales History")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Review sales, reprint invoices and reopen paused orders")
        subtitle.setObjectName("pageSubtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()
        self.summary_label = QLabel()
        self.summary_label.setObjectName("chip")
        header.addWidget(self.summary_label)
        date_caption = QLabel("Date")
        date_caption.setObjectName("fieldCaption")
        header.addWidget(date_caption)
        self.date_filter = QComboBox()
        self.date_filter.setObjectName("historyCombo")
        self.date_filter.setMinimumWidth(150)
        for label, value in (("All dates", "all"), ("Today", "today"), ("Yesterday", "yesterday"), ("This week", "week"), ("This month", "month")):
            self.date_filter.addItem(label, value)
        self.date_filter.currentIndexChanged.connect(self._load_sales)
        header.addWidget(self.date_filter)
        refresh = self._button("Refresh", "btnOutline")
        refresh.clicked.connect(self._load_sales)
        header.addWidget(refresh)
        sync = self._button("Sync now", "btnPrimary")
        sync.clicked.connect(self._sync_now)
        self._sync_button = sync
        header.addWidget(sync)
        details = self._button("Sync details", "btnOutline")
        details.clicked.connect(self._show_sync_details)
        header.addWidget(details)
        layout.addLayout(header)

        table_panel = self._make_panel()
        panel_layout = QVBoxLayout(table_panel)
        panel_layout.setContentsMargins(18, 16, 18, 18)
        panel_layout.setSpacing(14)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "ORDER", "DATE", "CUSTOMER", "PAYMENT", "TOTAL", "STATUS", "INVOICE"
        ])
        self._style_table(self.table, {0: 200, 1: 170, 3: 120, 4: 170, 5: 120, 6: 170}, 2, right_cols={4})
        self.table.itemDoubleClicked.connect(lambda _item: self._show_selected_order_details())
        panel_layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        self._sync_status.setObjectName("syncStatus")
        actions.addWidget(self._sync_status)
        actions.addStretch()
        hint = QLabel("Double-click a sale to view its details")
        hint.setObjectName("hint")
        actions.addWidget(hint)
        reprint = self._button("Reprint Invoice", "btnOutline")
        reprint.clicked.connect(lambda: self._reprint(False))
        actions.addWidget(reprint)
        receipt = self._button("Reprint 80mm Receipt", "btnOutline")
        receipt.clicked.connect(lambda: self._reprint(True))
        actions.addWidget(receipt)
        details_button = self._button("View / edit selected order", "btnPrimary")
        details_button.clicked.connect(self._show_selected_order_details)
        actions.addWidget(details_button)
        panel_layout.addLayout(actions)
        layout.addWidget(table_panel, 1)

        # -------------------------------------------------- Detail page ----
        detail_page = QWidget()
        detail_layout = QVBoxLayout(detail_page)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_layout.setSpacing(14)
        back = self._button("← Back to Sales History", "linkButton")
        back.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        detail_layout.addWidget(back, 0, Qt.AlignLeft)

        self.detail_title = QLabel("Sale details")
        self.detail_title.setObjectName("pageTitle")
        detail_layout.addWidget(self.detail_title)
        self.detail_status = QLabel()
        self.detail_status.setObjectName("pageSubtitle")
        detail_layout.addWidget(self.detail_status)

        detail_panel = self._make_panel()
        detail_panel_layout = QVBoxLayout(detail_panel)
        detail_panel_layout.setContentsMargins(18, 16, 18, 18)
        detail_panel_layout.setSpacing(14)
        self.detail_table = QTableWidget(0, 5)
        self.detail_table.setHorizontalHeaderLabels(["PRODUCT", "QUANTITY", "UNIT", "UNIT PRICE", "LINE TOTAL"])
        self._style_table(self.detail_table, {1: 120, 2: 100, 3: 180, 4: 190}, 0, right_cols={1, 3, 4})
        detail_panel_layout.addWidget(self.detail_table, 1)

        edit_bar = QHBoxLayout()
        edit_bar.setSpacing(12)
        self.add_product = QComboBox()
        self.add_product.setObjectName("historyCombo")
        self.add_product.setMinimumWidth(260)
        self.add_product.setPlaceholderText("Add product to paused order")
        self._load_edit_products()
        edit_bar.addWidget(self.add_product, 1)
        add_item = self._button("Add item", "btnPrimary")
        add_item.clicked.connect(self._add_item_to_draft)
        edit_bar.addWidget(add_item)
        edit_qty = self._button("Edit quantity", "btnOutline")
        edit_qty.clicked.connect(self._edit_detail_quantity)
        edit_bar.addWidget(edit_qty)
        remove_item = self._button("Remove item", "btnDanger")
        remove_item.clicked.connect(self._remove_detail_item)
        edit_bar.addWidget(remove_item)
        detail_panel_layout.addLayout(edit_bar)

        order_bar = QHBoxLayout()
        order_bar.setSpacing(12)
        order_bar.addStretch()
        delete_order = self._button("Delete unsynced order", "btnDanger")
        delete_order.clicked.connect(self._delete_selected_draft)
        order_bar.addWidget(delete_order)
        continue_pos = self._button("Continue in POS terminal", "btnSuccess")
        continue_pos.clicked.connect(self._continue_selected_in_pos)
        order_bar.addWidget(continue_pos)
        detail_panel_layout.addLayout(order_bar)

        detail_layout.addWidget(detail_panel, 1)
        self.edit_controls = (self.add_product, add_item, edit_qty, remove_item, continue_pos, delete_order)
        self.pages.addWidget(detail_page)
        self._detail_order_id = None

    def _load_sales(self) -> None:
        self.session.expire_all()
        # Salespersons see their own locally-created orders. Owners/managers
        # need the complete locally persisted sales history, including sales
        # received from other devices through sync.
        query = self.session.query(SalesOrder)
        role = str(getattr(self.context, "role", "") or "").strip().lower()
        if role not in {"owner", "manager", "admin"}:
            query = query.filter(SalesOrder.created_by == self.context.user_id)
        period = self.date_filter.currentData() if hasattr(self, "date_filter") else "all"
        from datetime import timedelta
        today = datetime.utcnow().date()
        if period == "today":
            query = query.filter(SalesOrder.order_date >= datetime.combine(today, datetime.min.time()))
        elif period == "yesterday":
            query = query.filter(SalesOrder.order_date >= datetime.combine(today - timedelta(days=1), datetime.min.time()), SalesOrder.order_date < datetime.combine(today, datetime.min.time()))
        elif period == "week":
            query = query.filter(SalesOrder.order_date >= datetime.combine(today - timedelta(days=today.weekday()), datetime.min.time()))
        elif period == "month":
            query = query.filter(SalesOrder.order_date >= datetime(today.year, today.month, 1))
        sales = query.order_by(SalesOrder.order_date.desc()).limit(500).all()
        self.table.setRowCount(0)
        total = 0
        for order in sales:
            row = self.table.rowCount()
            self.table.insertRow(row)
            invoice = self.invoice_service.get_order_invoice(order.id)
            values = (
                order.order_number,
                order.order_date.strftime("%Y-%m-%d %H:%M") if order.order_date else "",
                order.customer.name if order.customer else "Walk-in customer",
                order.payment_method.value.title() if order.payment_method else "",
                f"NGN {money(order.total_amount):,.2f}",
                order.status.value.title(),
                invoice.invoice_number if invoice else "Pending",
            )
            for column, value in enumerate(values):
                cell = self._cell(value, right=(column == 4))
                if column == 5:
                    cell.setForeground(QColor(STATUS_COLORS.get(str(value).lower(), "#43557A")))
                    status_font = cell.font()
                    status_font.setBold(True)
                    cell.setFont(status_font)
                self.table.setItem(row, column, cell)
            self.table.item(row, 0).setData(32, str(order.id))
            if order.status == SalesOrderStatus.COMPLETED:
                total += money(order.total_amount)
        self.summary_label.setText(f"{len(sales)} sale(s)  |  NGN {total:,.2f}")

    def _load_edit_products(self):
        self._edit_product_units = {}
        for product in self.session.query(Product).filter(Product.is_active.is_(True)).order_by(Product.name.asc()).all():
            unit = self.session.query(ProductUnit).filter(ProductUnit.product_id == product.id, ProductUnit.is_enabled.is_(True)).order_by(ProductUnit.display_order.asc()).first()
            if unit:
                self._edit_product_units[str(product.id)] = unit
                self.add_product.addItem(product.name, str(product.id))

    def _show_selected_order_details(self):
        order = self._selected_order()
        if order is None:
            QMessageBox.information(self, "Select a sale", "Select a sale first.")
            return
        self._detail_order_id = order.id
        self.detail_title.setText(f"Sale details · {order.order_number}")
        self.detail_status.setText(f"Status: {order.status.value.title()}  ·  Total: NGN {money(order.total_amount):,.2f}")
        self.detail_table.setRowCount(len(order.items))
        for row, item in enumerate(order.items):
            values = (item.product.name if item.product else "Product", f"{item.quantity:,.2f}", item.unit.code if item.unit else "", f"NGN {money(item.unit_price):,.2f}", f"NGN {money(item.item_total):,.2f}")
            for col, value in enumerate(values):
                cell = self._cell(value, right=(col in (1, 3, 4)))
                cell.setData(Qt.ItemDataRole.UserRole, str(item.id))
                self.detail_table.setItem(row, col, cell)
        editable = order.status == SalesOrderStatus.DRAFT
        for control in self.edit_controls:
            control.setEnabled(editable)
        self.pages.setCurrentIndex(1)

    def _draft_order(self):
        if not self._detail_order_id:
            return None
        order = self.session.query(SalesOrder).filter(SalesOrder.id == self._detail_order_id).first()
        if order is None or order.status != SalesOrderStatus.DRAFT:
            QMessageBox.information(self, "Completed sale", "Completed sales are read-only. Create a return or adjustment instead of changing the original sale.")
            return None
        return order

    def _continue_selected_in_pos(self):
        order = self._draft_order()
        if order is not None:
            self.open_order_in_pos.emit(str(order.id))

    def _delete_selected_draft(self):
        order = self._draft_order()
        if order is None:
            return
        answer = QMessageBox.question(
            self, "Delete paused order", f"Delete {order.order_number}? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.sales_service.delete_unsynced_order(order.id, self.context.user_id)
            self.pages.setCurrentIndex(0)
            self._load_sales()
        except Exception as error:
            QMessageBox.warning(self, "Order not deleted", str(error))

    def _add_item_to_draft(self):
        order = self._draft_order()
        if order is None:
            return
        product_id = self.add_product.currentData()
        unit = self._edit_product_units.get(str(product_id))
        quantity, accepted = QInputDialog.getDouble(self, "Add item", "Quantity:", 1, 0.01, 999999, 2)
        if not accepted or unit is None:
            return
        try:
            self.sales_service.add_item_to_order(order.id, UUID(product_id), unit.unit_id, quantity, created_by=self.context.user_id)
            self.session.commit()
            self._show_selected_order_details()
        except Exception as error:
            self.session.rollback(); QMessageBox.warning(self, "Item not added", str(error))

    def _edit_detail_quantity(self):
        order = self._draft_order()
        row = self.detail_table.currentRow()
        if order is None or row < 0:
            return
        item_id = self.detail_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        current = self.session.query(SalesOrderItem).filter(SalesOrderItem.id == item_id).first()
        if current is None:
            return
        quantity, accepted = QInputDialog.getDouble(self, "Edit quantity", "Quantity:", float(current.quantity), 0.01, 999999, 2)
        if accepted:
            try:
                self.sales_service.update_item_quantity(order.id, current.id, quantity); self.session.commit(); self._show_selected_order_details()
            except Exception as error:
                self.session.rollback(); QMessageBox.warning(self, "Quantity not updated", str(error))

    def _remove_detail_item(self):
        order = self._draft_order()
        row = self.detail_table.currentRow()
        if order is None or row < 0:
            return
        item_id = self.detail_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        try:
            self.sales_service.remove_item(order.id, item_id); self.session.commit(); self._show_selected_order_details()
        except Exception as error:
            self.session.rollback(); QMessageBox.warning(self, "Item not removed", str(error))

    def _sync_now(self) -> None:
        if self._sync_thread is not None:
            return
        self._sync_button.setEnabled(False)
        self._sync_status.setText("Syncing local records…")
        self._sync_dialog = QProgressDialog("Syncing local records with the cloud…", "", 0, 0, self)
        self._sync_dialog.setWindowTitle("Cloud synchronization")
        self._sync_dialog.setCancelButton(None)
        self._sync_dialog.setMinimumDuration(0)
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

    def _show_sync_details(self) -> None:
        """Open the durable sync monitor from sales history."""
        SyncStatusDialog(self).exec()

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
        self._sync_status.setText(message)
        if self._sync_dialog:
            self._sync_dialog.setLabelText(message)
            self._sync_dialog.close()
        self.session.expire_all()
        self._load_sales()

    def _sync_failed(self, error: str) -> None:
        self._sync_status.setText(f"Sync failed: {error}")
        if self._sync_dialog:
            self._sync_dialog.setLabelText(f"Sync failed: {error}")
            self._sync_dialog.close()

    def _sync_thread_finished(self) -> None:
        self._sync_thread = None
        self._sync_worker = None
        self._sync_button.setEnabled(True)

    def _selected_order(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            return None
        order_id = self.table.item(row, 0).data(32)
        return self.session.query(SalesOrder).filter(SalesOrder.id == order_id).first()

    def _reprint(self, thermal: bool) -> None:
        order = self._selected_order()
        if order is None:
            QMessageBox.information(self, "Select a sale", "Select a completed sale first.")
            return
        invoice = self.invoice_service.get_order_invoice(order.id)
        if invoice is None:
            QMessageBox.warning(self, "Invoice unavailable", "This sale has no invoice yet.")
            return
        try:
            path = self.invoice_service.generate_receipt(invoice.id) if thermal else self.invoice_service.generate_pdf(invoice.id)
            QMessageBox.information(self, "Document generated", f"Saved to:\n{Path(path)}")
        except Exception as error:
            QMessageBox.critical(self, "Reprint failed", str(error))
