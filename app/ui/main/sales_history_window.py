"""Completed sales history and invoice reprint window."""

from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QProgressDialog,
)
from PySide6.QtCore import QThread

from app.database.connection import get_session
from app.database.models.sales import SalesOrder, SalesOrderStatus
from app.services.invoice_service import InvoiceService
from app.services.sales_service import money
from app.services.sync_service import SyncService
from app.ui.components.sync_worker import SyncWorker


class SalesHistoryWindow(QMainWindow):
    """Show completed sales and allow standard or thermal reprints."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Sales History")
        self.setMinimumSize(980, 620)
        self.session = get_session()
        self.invoice_service = InvoiceService(self.session)
        self.sync_service = SyncService(self.session)
        self._sync_status = QLabel("Sync ready")
        self._sync_thread = None
        self._sync_worker = None
        self._sync_dialog = None
        self._setup_ui()
        self._load_sales()

    def _setup_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        header = QHBoxLayout()
        title = QLabel("Sales History")
        title.setStyleSheet("font-size: 24px; font-weight: 700;")
        header.addWidget(title)
        header.addStretch()
        self.summary_label = QLabel()
        header.addWidget(self.summary_label)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self._load_sales)
        header.addWidget(refresh)
        sync = QPushButton("Sync now")
        sync.clicked.connect(self._sync_now)
        self._sync_button = sync
        header.addWidget(sync)
        header.addWidget(self._sync_status)
        layout.addLayout(header)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "Order", "Date", "Customer", "Payment", "Total", "Status", "Invoice"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table)

        actions = QHBoxLayout()
        reprint = QPushButton("Reprint Invoice")
        reprint.clicked.connect(lambda: self._reprint(False))
        actions.addWidget(reprint)
        receipt = QPushButton("Reprint 80mm Receipt")
        receipt.clicked.connect(lambda: self._reprint(True))
        actions.addWidget(receipt)
        actions.addStretch()
        layout.addLayout(actions)

    def _load_sales(self) -> None:
        sales = self.session.query(SalesOrder).filter(
            SalesOrder.status == SalesOrderStatus.COMPLETED
        ).order_by(SalesOrder.completed_at.desc()).limit(500).all()
        self.table.setRowCount(0)
        total = 0
        for order in sales:
            row = self.table.rowCount()
            self.table.insertRow(row)
            invoice = self.invoice_service.get_order_invoice(order.id)
            values = (
                order.order_number,
                order.completed_at.strftime("%Y-%m-%d %H:%M") if order.completed_at else "",
                order.customer.name if order.customer else "Walk-in customer",
                order.payment_method.value.title() if order.payment_method else "",
                f"NGN {money(order.total_amount):,.2f}",
                order.status.value.title(),
                invoice.invoice_number if invoice else "Pending",
            )
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(str(value)))
            self.table.item(row, 0).setData(32, str(order.id))
            total += money(order.total_amount)
        self.summary_label.setText(f"{len(sales)} sale(s)  |  NGN {total:,.2f}")
        self.table.resizeColumnsToContents()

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
