"""Phase 6 operational and financial summary reports (redesigned UI)."""

from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import QDate, QSettings, QTime, QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDateEdit, QDialog, QFileDialog,
    QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QProgressBar, QPushButton, QScrollArea, QTableWidget, QTableWidgetItem,
    QTimeEdit, QVBoxLayout, QWidget,
)

from app.database.connection import get_session
from app.services.report_service import ReportService
from app.services.session_service import SessionService
from app.ui.components.cards import add_soft_shadow

REPORTS_QSS = """
QScrollArea { background: transparent; border: none; }
QWidget#reportsRoot { background: transparent; }

QLabel#pageTitle { font-size: 28px; font-weight: 800; color: #0B1534; }
QLabel#pageSubtitle { font-size: 14px; color: #5B6B8C; }
QLabel#fieldCaption { font-size: 14px; font-weight: 600; color: #43557A; }
QLabel#panelTitle { font-size: 16px; font-weight: 700; color: #0B1534; }
QLabel#panelHint { font-size: 13px; color: #6B7A99; }
QLabel#statCaption { font-size: 12px; font-weight: 700; color: #6B7A99; letter-spacing: 0.6px; }
QLabel#statValue { font-size: 24px; font-weight: 800; }
QLabel#rowKey { font-size: 14px; color: #43557A; }
QLabel#rowValue { font-size: 15px; font-weight: 700; color: #0B1534; }
QLabel#methodName { font-size: 14px; font-weight: 600; color: #1F2A44; }
QLabel#methodAmount { font-size: 14px; font-weight: 700; color: #0B1534; }
QLabel#methodShare { font-size: 13px; color: #6B7A99; }
QLabel#syncStatus { font-size: 14px; color: #43557A; }
QFrame#panel, QFrame#statCard { background-color: #FFFFFF; border: 1px solid #E1E8F5; border-radius: 18px; }
QFrame#divider { background-color: #EDF1F8; border: none; max-height: 1px; min-height: 1px; }

QDateEdit#reportDate, QComboBox#reportCombo, QTimeEdit#reportTime {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 0px 14px; min-height: 44px; font-size: 15px; color: #0B1534;
}
QDateEdit#reportDate:hover, QComboBox#reportCombo:hover, QTimeEdit#reportTime:hover { border: 1px solid #9FB3D9; }
QDateEdit#reportDate:focus, QComboBox#reportCombo:focus, QTimeEdit#reportTime:focus { border: 2px solid #2563EB; }
QDateEdit#reportDate::drop-down, QComboBox#reportCombo::drop-down { border: none; width: 34px; }
QDateEdit#reportDate::down-arrow, QComboBox#reportCombo::down-arrow {
    image: url(__ARROW__); width: 14px; height: 14px; margin-right: 10px;
}
QComboBox#reportCombo QAbstractItemView {
    background-color: #FFFFFF; color: #0B1534; border: 1px solid #DCE4F3;
    selection-background-color: #DCE9FF; selection-color: #0B1534; outline: none;
}

QProgressBar#payBar { background-color: #EEF2FA; border: none; border-radius: 8px; min-height: 16px; max-height: 16px; }
QProgressBar#payBar::chunk { background-color: #2F7BFF; border-radius: 8px; }

QCheckBox { font-size: 15px; color: #1F2A44; spacing: 10px; }
QCheckBox::indicator { width: 22px; height: 22px; border: 1px solid #9FB3D9; border-radius: 7px; background: #FFFFFF; }
QCheckBox::indicator:checked { background-color: #2563EB; border: 1px solid #2563EB; }

QTableWidget#auditTable {
    background-color: transparent; border: none; gridline-color: transparent;
    alternate-background-color: #F8FAFE; font-size: 14px; color: #0B1534;
    selection-background-color: #DCE9FF; selection-color: #0B1534;
}
QTableWidget#auditTable::item { padding: 0px 10px; border-bottom: 1px solid #EDF1F8; }
QTableWidget#auditTable QHeaderView::section {
    background-color: #F1F5FB; color: #43557A; border: none;
    border-bottom: 1px solid #DCE4F3; padding: 0px 10px; min-height: 40px;
    font-size: 12px; font-weight: 700; letter-spacing: 0.5px;
}

QPushButton { min-height: 0px; }
QPushButton#btnPrimary, QPushButton#btnOutline, QPushButton#btnSuccess {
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
"""


def _combo_arrow_path() -> str:
    """Write a small chevron PNG (once) for drop-down arrows."""
    import tempfile
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QPainter, QPen, QPixmap, QPolygonF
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


METHOD_COLORS = {"cash": "#0BA783", "transfer": "#2F7BFF", "pos": "#8B5CF6", "credit": "#F59E0B"}


class ReportsWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Reports")
        self.setMinimumSize(1100, 700)
        self.session = get_session()
        self.reports = ReportService(self.session)
        self.context = SessionService.require_auth()
        self._last_schedule_run = ""
        self._updating_dates = False
        self._setup_ui()
        self._setup_scheduler()
        self._apply_preset()  # sets dates and refreshes

    # ------------------------------------------------------------ helpers --

    @staticmethod
    def _button(text: str, object_name: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(object_name)
        button.setCursor(Qt.PointingHandCursor)
        return button

    @staticmethod
    def _panel(object_name: str = "panel") -> QFrame:
        panel = QFrame()
        panel.setObjectName(object_name)
        add_soft_shadow(panel, 22, 5, 26)
        return panel

    @staticmethod
    def _label(text: str, object_name: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName(object_name)
        return label

    @staticmethod
    def _divider() -> QFrame:
        line = QFrame()
        line.setObjectName("divider")
        line.setFixedHeight(1)
        return line

    def _date_edit(self) -> QDateEdit:
        edit = QDateEdit(QDate.currentDate())
        edit.setObjectName("reportDate")
        edit.setCalendarPopup(True)
        edit.setDisplayFormat("dd/MM/yyyy")
        edit.setMinimumWidth(170)
        edit.dateChanged.connect(self._dates_edited)
        return edit

    # ----------------------------------------------------------------- UI --

    def _setup_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        self.setCentralWidget(scroll)

        root_widget = QWidget()
        root_widget.setObjectName("reportsRoot")
        root_widget.setStyleSheet(REPORTS_QSS.replace("__ARROW__", _combo_arrow_path()))
        scroll.setWidget(root_widget)
        root = QVBoxLayout(root_widget)
        root.setContentsMargins(28, 20, 28, 28)
        root.setSpacing(18)

        # ---- Header: title on the left, period filters on the right ----
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(self._label("Operational Reports", "pageTitle"))
        title_box.addWidget(self._label(
            "Understand sales performance, profitability, expenses, and cash movement", "pageSubtitle"))
        header.addLayout(title_box)
        header.addStretch()

        header.addWidget(self._label("Period", "fieldCaption"))
        self.preset = QComboBox()
        self.preset.setObjectName("reportCombo")
        self.preset.setMinimumWidth(150)
        for label, value in (("Today", "today"), ("Yesterday", "yesterday"), ("This week", "week"),
                             ("This month", "month"), ("Custom", "custom")):
            self.preset.addItem(label, value)
        self.preset.currentIndexChanged.connect(self._apply_preset)
        header.addWidget(self.preset)
        header.addSpacing(6)
        header.addWidget(self._label("From", "fieldCaption"))
        self.start_date = self._date_edit()
        header.addWidget(self.start_date)
        header.addWidget(self._label("To", "fieldCaption"))
        self.end_date = self._date_edit()
        header.addWidget(self.end_date)
        root.addLayout(header)

        # ---- Action bar ----
        actions = QHBoxLayout()
        actions.setSpacing(12)
        refresh = self._button("Refresh Reports", "btnPrimary")
        refresh.clicked.connect(self._refresh)
        export_csv = self._button("Export CSV", "btnOutline")
        export_csv.clicked.connect(self._export_csv)
        export_pdf = self._button("Export PDF", "btnOutline")
        export_pdf.clicked.connect(self._export_pdf)
        close_day = self._button("Authorize Daily Closure", "btnSuccess")
        close_day.clicked.connect(self._close_day)
        view_closures = self._button("View Finalized-Day Audit", "btnOutline")
        view_closures.clicked.connect(self._show_closures)
        for button in (refresh, export_csv, export_pdf):
            actions.addWidget(button)
        actions.addStretch()
        actions.addWidget(view_closures)
        actions.addWidget(close_day)
        root.addLayout(actions)

        # ---- KPI cards ----
        cards = QHBoxLayout()
        cards.setSpacing(16)
        self._card_values = {}
        for key, title, color in (
            ("sales", "SALES TOTAL", "#0B8F8F"),
            ("profit", "GROSS PROFIT", "#0A8F55"),
            ("transactions", "TRANSACTIONS", "#1D4ED8"),
            ("expenses", "EXPENSES", "#BE123C"),
        ):
            card = self._panel("statCard")
            card.setMinimumHeight(110)
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(22, 18, 22, 18)
            card_layout.setSpacing(6)
            card_layout.addWidget(self._label(title, "statCaption"))
            value = self._label("—", "statValue")
            value.setStyleSheet(f"color: {color};")
            card_layout.addWidget(value)
            card_layout.addStretch()
            self._card_values[key] = value
            cards.addWidget(card, 1)
        root.addLayout(cards)

        # ---- Two-column: summary | payment breakdown ----
        middle = QHBoxLayout()
        middle.setSpacing(16)

        summary_panel = self._panel()
        summary_layout = QVBoxLayout(summary_panel)
        summary_layout.setContentsMargins(22, 18, 22, 18)
        summary_layout.setSpacing(10)
        summary_layout.addWidget(self._label("Period summary", "panelTitle"))
        self._summary_values = {}
        rows = (
            ("sales", "Sales"), ("profit", "Gross profit"), ("inventory", "Inventory on hand"),
            ("customers", "Customer outstanding"), ("suppliers", "Supplier debt"), ("expenses", "Expenses"),
        )
        for index, (key, caption) in enumerate(rows):
            summary_layout.addWidget(self._divider())
            row = QHBoxLayout()
            row.addWidget(self._label(caption, "rowKey"))
            row.addStretch()
            value = self._label("—", "rowValue")
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row.addWidget(value)
            row_widget = QWidget()
            row_widget.setMinimumHeight(34)
            row_widget.setLayout(row)
            summary_layout.addWidget(row_widget)
            self._summary_values[key] = value
        summary_layout.addStretch()
        middle.addWidget(summary_panel, 1)

        payment_panel = self._panel()
        payment_outer = QVBoxLayout(payment_panel)
        payment_outer.setContentsMargins(22, 18, 22, 18)
        payment_outer.setSpacing(10)
        payment_outer.addWidget(self._label("Payment method breakdown", "panelTitle"))
        payment_outer.addWidget(self._label("Share of sales value per payment method", "panelHint"))
        self.payment_chart = QWidget()
        self.payment_chart_layout = QVBoxLayout(self.payment_chart)
        self.payment_chart_layout.setContentsMargins(0, 8, 0, 0)
        self.payment_chart_layout.setSpacing(16)
        payment_outer.addWidget(self.payment_chart)
        payment_outer.addStretch()
        middle.addWidget(payment_panel, 1)
        root.addLayout(middle)

        # ---- Schedule ----
        schedule_panel = self._panel()
        schedule_layout = QHBoxLayout(schedule_panel)
        schedule_layout.setContentsMargins(22, 16, 22, 16)
        schedule_layout.setSpacing(14)
        self.schedule_enabled = QCheckBox("Schedule daily PDF export")
        self.schedule_time = QTimeEdit(QTime(18, 0))
        self.schedule_time.setObjectName("reportTime")
        self.schedule_time.setDisplayFormat("HH:mm")
        self.schedule_time.setButtonSymbols(QTimeEdit.NoButtons)
        self.schedule_time.setMinimumWidth(110)
        self.schedule_time.setToolTip("The report is exported after this time while the Reports screen is open.")
        save_schedule = self._button("Save schedule", "btnPrimary")
        save_schedule.clicked.connect(self._save_schedule)
        self.schedule_status = self._label("No scheduled export", "syncStatus")
        schedule_layout.addWidget(self.schedule_enabled)
        schedule_layout.addWidget(self._label("Time", "fieldCaption"))
        schedule_layout.addWidget(self.schedule_time)
        schedule_layout.addWidget(save_schedule)
        schedule_layout.addSpacing(8)
        schedule_layout.addWidget(self.schedule_status, 1)
        root.addWidget(schedule_panel)
        root.addStretch()

    # ---------------------------------------------------------- period/UI --

    def _apply_preset(self):
        value = self.preset.currentData()
        if value != "custom":
            today = QDate.currentDate()
            if value == "yesterday":
                start = end = today.addDays(-1)
            elif value == "week":
                start, end = today.addDays(-(today.dayOfWeek() - 1)), today
            elif value == "month":
                start, end = QDate(today.year(), today.month(), 1), today
            else:
                start = end = today
            self._updating_dates = True
            self.start_date.setDate(start)
            self.end_date.setDate(end)
            self._updating_dates = False
        self._refresh()

    def _dates_edited(self):
        if self._updating_dates:
            return
        self.preset.blockSignals(True)
        self.preset.setCurrentIndex(self.preset.findData("custom"))
        self.preset.blockSignals(False)
        self._refresh()

    # ----------------------------------------------------------- scheduler --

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
            self.schedule_status.setText(
                f"Daily export at {self.schedule_time.time().toString('HH:mm')} to Documents/Shakfaz Reports")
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

    # ------------------------------------------------------------- refresh --

    def _refresh(self):
        start, end = self._period()
        sales = self.reports.sales_summary(start, end)
        inventory = self.reports.inventory_summary()
        expenses = self.reports.expenses(start, end)

        self._card_values["sales"].setText(f"NGN {sales['total']:,.2f}")
        self._card_values["profit"].setText(f"NGN {sales['gross_profit']:,.2f}")
        self._card_values["transactions"].setText(str(sales["count"]))
        self._card_values["expenses"].setText(f"NGN {expenses:,.2f}")

        self._summary_values["sales"].setText(f"{sales['count']} transaction(s) · NGN {sales['total']:,.2f}")
        self._summary_values["profit"].setText(f"NGN {sales['gross_profit']:,.2f}")
        self._summary_values["inventory"].setText(
            f"{inventory['products']} product(s) · {inventory['units']:,.2f} base unit(s)")
        self._summary_values["customers"].setText(f"NGN {self.reports.customer_outstanding():,.2f}")
        self._summary_values["suppliers"].setText(f"NGN {self.reports.supplier_debt():,.2f}")
        self._summary_values["expenses"].setText(f"NGN {expenses:,.2f}")
        self._render_payment_chart(start, end)

    def _render_payment_chart(self, start, end):
        while self.payment_chart_layout.count():
            item = self.payment_chart_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())
        payments = self.reports.payment_reconciliation(start, end)
        amounts = {method: Decimal(str(value)) for method, value in payments.items()}
        total = sum(amounts.values(), Decimal("0"))
        for method, amount in amounts.items():
            row_widget = QWidget()
            row = QHBoxLayout(row_widget)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(12)
            name = self._label(method.title(), "methodName")
            name.setMinimumWidth(80)
            bar = QProgressBar()
            bar.setObjectName("payBar")
            bar.setTextVisible(False)
            bar.setRange(0, 1000)
            share = (amount / total) if total > 0 else Decimal("0")
            bar.setValue(int(share * 1000))
            color = METHOD_COLORS.get(method.lower(), "#2F7BFF")
            bar.setStyleSheet(f"QProgressBar#payBar::chunk {{ background-color: {color}; border-radius: 8px; }}")
            amount_label = self._label(f"NGN {amount:,.2f}", "methodAmount")
            amount_label.setMinimumWidth(130)
            amount_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            share_label = self._label(f"{share * 100:.0f}%", "methodShare")
            share_label.setMinimumWidth(40)
            share_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row.addWidget(name)
            row.addWidget(bar, 1)
            row.addWidget(amount_label)
            row.addWidget(share_label)
            self.payment_chart_layout.addWidget(row_widget)

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _period(self):
        start = datetime(self.start_date.date().year(), self.start_date.date().month(), self.start_date.date().day())
        end_date = self.end_date.date()
        end = datetime(end_date.year(), end_date.month(), end_date.day()) + timedelta(days=1)
        return start, end

    # -------------------------------------------------------------- actions --

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "shakfaz-report.csv", "CSV files (*.csv)")
        if path:
            self.reports.export_csv(*self._period(), path)
            QMessageBox.information(self, "Export complete", path)

    def _export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export PDF", "shakfaz-report.pdf", "PDF files (*.pdf)")
        if path:
            self.reports.export_pdf(*self._period(), path)
            QMessageBox.information(self, "Export complete", path)

    def _close_day(self):
        business_date = self.start_date.date().toPython()
        answer = QMessageBox.question(
            self, "Authorize daily closure",
            f"Close {business_date}? Finalized days cannot be edited afterwards.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.reports.close_day(business_date, self.context.user_id)
            QMessageBox.information(self, "Closure authorized", f"{business_date} is now closed.")
        except Exception as error:
            QMessageBox.warning(self, "Closure failed", str(error))

    def _show_closures(self):
        closures = self.reports.closed_days()
        dialog = QDialog(self)
        dialog.setWindowTitle("Finalized-Day Audit")
        dialog.resize(1050, 520)
        dialog.setStyleSheet(REPORTS_QSS.replace("__ARROW__", _combo_arrow_path()) + "QDialog { background: #F3F6FD; }")
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(14)
        layout.addWidget(self._label("Finalized-Day Audit", "pageTitle"))
        layout.addWidget(self._label("Days that have been closed and locked from further changes", "pageSubtitle"))

        panel = self._panel()
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 18)
        headers = ["DATE", "SALES", "CASH", "TRANSFER", "POS", "CREDIT", "EXPENSES", "AUTHORIZED BY"]
        table = QTableWidget(len(closures), len(headers))
        table.setObjectName("auditTable")
        table.setHorizontalHeaderLabels(headers)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.setFrameShape(QFrame.NoFrame)
        table.setFocusPolicy(Qt.NoFocus)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(46)
        table.horizontalHeader().setStretchLastSection(True)
        for row, closure in enumerate(closures):
            values = (
                closure.closure_date.isoformat(),
                *(f"NGN {Decimal(str(v)):,.2f}" for v in (
                    closure.sales_total, closure.cash_total, closure.transfer_total,
                    closure.pos_total, closure.credit_total, closure.expense_total)),
                str(closure.authorized_by),
            )
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                align = Qt.AlignRight if 1 <= col <= 6 else Qt.AlignLeft
                item.setTextAlignment(int(align | Qt.AlignVCenter))
                table.setItem(row, col, item)
        table.resizeColumnsToContents()
        panel_layout.addWidget(table)
        layout.addWidget(panel, 1)
        close = self._button("Close", "btnOutline")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close, 0, Qt.AlignRight)
        dialog.exec()

    def closeEvent(self, event):
        if hasattr(self, "_schedule_timer"):
            self._schedule_timer.stop()
        self.session.close()
        super().closeEvent(event)