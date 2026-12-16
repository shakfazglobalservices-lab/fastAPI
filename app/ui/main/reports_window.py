"""Phase 6 operational and financial summary reports."""

from datetime import datetime, timedelta
from pathlib import Path
from decimal import Decimal

from PySide6.QtCore import QDate, QSettings, QTime, QTimer, Qt
from PySide6.QtWidgets import (
    QFileDialog, QDateEdit, QLabel, QMainWindow, QMessageBox, QPushButton,
    QVBoxLayout, QHBoxLayout, QWidget, QTableWidget, QTableWidgetItem,
    QGridLayout, QProgressBar, QCheckBox, QTimeEdit, QFrame, QComboBox,
)

from app.database.connection import get_session
from app.services.report_service import ReportService
from app.services.session_service import SessionService


class ReportsWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Reports")
        self.setMinimumSize(760, 500)
        self.session = get_session()
        self.reports = ReportService(self.session)
        self.context = SessionService.require_auth()
        self._last_schedule_run = ""
        self._setup_ui()
        self._setup_scheduler()
        self._refresh()

    def _setup_ui(self):
        central = QWidget(); self.setCentralWidget(central)
        self.layout = QVBoxLayout(central)
        title = QLabel("Operational Reports")
        title.setStyleSheet("font-size: 24px; font-weight: 700;")
        self.layout.addWidget(title)
        dates = QHBoxLayout()
        self.start_date = QDateEdit(QDate.currentDate()); self.start_date.setCalendarPopup(True)
        self.end_date = QDateEdit(QDate.currentDate()); self.end_date.setCalendarPopup(True)
        dates.addWidget(QLabel("From")); dates.addWidget(self.start_date); dates.addWidget(QLabel("To")); dates.addWidget(self.end_date)
        self.layout.addLayout(dates)

        actions = QHBoxLayout()
        refresh = QPushButton("Refresh Reports"); refresh.clicked.connect(self._refresh)
        export_csv = QPushButton("Export CSV"); export_csv.clicked.connect(self._export_csv)
        export_pdf = QPushButton("Export PDF"); export_pdf.clicked.connect(self._export_pdf)
        close_day = QPushButton("Authorize Daily Closure"); close_day.clicked.connect(self._close_day)
        view_closures = QPushButton("View Finalized-Day Audit"); view_closures.clicked.connect(self._show_closures)
        for button in (refresh, export_csv, export_pdf, close_day, view_closures):
            actions.addWidget(button)
        actions.addStretch()
        self.layout.addLayout(actions)

        self.cards = QGridLayout()
        self._card_values = {}
        for index, (key, title) in enumerate((
            ("sales", "Sales total"), ("profit", "Gross profit"),
            ("transactions", "Transactions"), ("expenses", "Expenses"),
        )):
            card = QFrame(); card.setFrameShape(QFrame.StyledPanel)
            card.setStyleSheet("QFrame { background: #FFFFFF; border: 1px solid #D9E1EA; border-radius: 8px; padding: 10px; }")
            card_layout = QVBoxLayout(card)
            title_label = QLabel(title.upper()); title_label.setStyleSheet("color: #60738A; font-size: 11px; font-weight: 600;")
            value_label = QLabel("—"); value_label.setStyleSheet("font-size: 20px; font-weight: 700; color: #0B8F8F;")
            card_layout.addWidget(title_label); card_layout.addWidget(value_label)
            self._card_values[key] = value_label
            self.cards.addWidget(card, index // 4, index % 4)
        self.layout.addLayout(self.cards)

        self.summary = QLabel(); self.summary.setStyleSheet("font-size: 14px; line-height: 1.6;")
        self.summary.setWordWrap(True)
        self.layout.addWidget(self.summary)

        self.layout.addWidget(QLabel("Payment method breakdown"))
        self.payment_chart = QWidget()
        self.payment_chart_layout = QVBoxLayout(self.payment_chart)
        self.payment_chart_layout.setContentsMargins(0, 0, 0, 0)
        self.layout.addWidget(self.payment_chart)

        schedule_frame = QFrame(); schedule_frame.setFrameShape(QFrame.StyledPanel)
        schedule_layout = QHBoxLayout(schedule_frame)
        self.schedule_enabled = QCheckBox("Schedule daily PDF export")
        self.schedule_time = QTimeEdit(QTime(18, 0)); self.schedule_time.setDisplayFormat("HH:mm")
        self.schedule_time.setToolTip("The report is exported after this time while the Reports screen is open.")
        save_schedule = QPushButton("Save schedule"); save_schedule.clicked.connect(self._save_schedule)
        self.schedule_status = QLabel("No scheduled export")
        schedule_layout.addWidget(self.schedule_enabled); schedule_layout.addWidget(QLabel("Time:")); schedule_layout.addWidget(self.schedule_time)
        schedule_layout.addWidget(save_schedule); schedule_layout.addWidget(self.schedule_status); schedule_layout.addStretch()
        self.layout.addWidget(schedule_frame)
        self.layout.addStretch()

    def _setup_scheduler(self):
        settings = QSettings("Shakfaz", "StorePOS")
        self.schedule_enabled.setChecked(settings.value("reports/schedule_enabled", False, type=bool))
        saved_time = settings.value("reports/schedule_time", "18:00")
        parsed = QTime.fromString(saved_time, "HH:mm")
        if parsed.isValid():
            self.schedule_time.setTime(parsed)
        self._schedule_timer = QTimer(self)
        self._schedule_timer.timeout.connect(self._run_scheduled_export)
        self._schedule_timer.start(30000)
        self._update_schedule_status()

    def _save_schedule(self):
        settings = QSettings("Shakfaz", "StorePOS")
        settings.setValue("reports/schedule_enabled", self.schedule_enabled.isChecked())
        settings.setValue("reports/schedule_time", self.schedule_time.time().toString("HH:mm"))
        self._last_schedule_run = ""
        self._update_schedule_status()

    def _update_schedule_status(self):
        if self.schedule_enabled.isChecked():
            self.schedule_status.setText(f"Daily export at {self.schedule_time.time().toString('HH:mm')} to Documents/Shakfaz Reports")
        else:
            self.schedule_status.setText("No scheduled export")

    def _run_scheduled_export(self):
        if not self.schedule_enabled.isChecked():
            return
        now = datetime.now()
        scheduled = self.schedule_time.time()
        if (now.hour, now.minute) < (scheduled.hour(), scheduled.minute()):
            return
        day_key = now.strftime("%Y-%m-%d")
        if self._last_schedule_run == day_key:
            return
        output_dir = Path.home() / "Documents" / "Shakfaz Reports"
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / f"shakfaz-report-{day_key}.pdf"
        start, end = self._period()
        self.reports.export_pdf(start, end, str(target))
        self._last_schedule_run = day_key
        self.schedule_status.setText(f"Exported: {target.name}")

    def _refresh(self):
        start, end = self._period()
        sales = self.reports.sales_summary(start, end)
        inventory = self.reports.inventory_summary()
        expenses = self.reports.expenses(start, end)
        self._card_values["sales"].setText(f"NGN {sales['total']:,.2f}")
        self._card_values["profit"].setText(f"NGN {sales['gross_profit']:,.2f}")
        self._card_values["transactions"].setText(str(sales["count"]))
        self._card_values["expenses"].setText(f"NGN {expenses:,.2f}")
        self.summary.setText(
            f"Sales: {sales['count']} transaction(s) — NGN {sales['total']:,.2f}\n"
            f"Gross profit: NGN {sales['gross_profit']:,.2f}\n"
            f"Inventory: {inventory['products']} product(s) — {inventory['units']:,.2f} base unit(s) on hand\n"
            f"Customer outstanding: NGN {self.reports.customer_outstanding():,.2f}\n"
            f"Supplier debt: NGN {self.reports.supplier_debt():,.2f}\n"
            f"Expenses: NGN {expenses:,.2f}"
        )
        self._render_payment_chart(start, end)

    def _render_payment_chart(self, start, end):
        while self.payment_chart_layout.count():
            item = self.payment_chart_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        payments = self.reports.payment_reconciliation(start, end)
        maximum = max((Decimal(str(value)) for value in payments.values()), default=Decimal("0"))
        for method, amount in payments.items():
            row = QHBoxLayout()
            label = QLabel(method.title()); label.setMinimumWidth(95)
            bar = QProgressBar(); bar.setTextVisible(True); bar.setFormat(f"NGN {amount:,.2f}")
            bar.setRange(0, max(1, int(maximum)))
            bar.setValue(min(int(amount), max(1, int(maximum))))
            row.addWidget(label); row.addWidget(bar, 1)
            self.payment_chart_layout.addLayout(row)

    def _period(self):
        start = datetime(self.start_date.date().year(), self.start_date.date().month(), self.start_date.date().day())
        end_date = self.end_date.date(); end = datetime(end_date.year(), end_date.month(), end_date.day()) + timedelta(days=1)
        return start, end

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "shakfaz-report.csv", "CSV files (*.csv)")
        if path:
            self.reports.export_csv(*self._period(), path); QMessageBox.information(self, "Export complete", path)

    def _export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export PDF", "shakfaz-report.pdf", "PDF files (*.pdf)")
        if path:
            self.reports.export_pdf(*self._period(), path); QMessageBox.information(self, "Export complete", path)

    def _close_day(self):
        selected = self.start_date.date()
        business_date = selected.toPython()
        try:
            self.reports.close_day(business_date, self.context.user_id)
            QMessageBox.information(self, "Closure authorized", f"{business_date} is now closed.")
        except Exception as error:
            QMessageBox.warning(self, "Closure failed", str(error))

    def _show_closures(self):
        closures = self.reports.closed_days()
        table = QTableWidget(len(closures), 8, self)
        table.setWindowTitle("Finalized-Day Audit")
        table.setHorizontalHeaderLabels(["Date", "Sales", "Cash", "Transfer", "POS", "Credit", "Expenses", "Authorized by"])
        for row, closure in enumerate(closures):
            values = (closure.closure_date.isoformat(), closure.sales_total, closure.cash_total, closure.transfer_total, closure.pos_total, closure.credit_total, closure.expense_total, str(closure.authorized_by))
            for col, value in enumerate(values):
                table.setItem(row, col, QTableWidgetItem(str(value)))
        table.resizeColumnsToContents(); table.resize(1000, 420); table.show()
        self._closure_table = table

    def closeEvent(self, event):
        if hasattr(self, "_schedule_timer"):
            self._schedule_timer.stop()
        self.session.close(); super().closeEvent(event)
