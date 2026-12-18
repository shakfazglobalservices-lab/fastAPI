"""Synchronization status and recovery dialog.

Styled to match the Sales History, Products, Orders, Finance and Users pages.
"""

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QFrame, QHBoxLayout, QHeaderView, QLabel,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from app.database.connection import get_session
from app.database.models.sync import SyncConflict, SyncOperation
from app.ui.components.cards import add_soft_shadow

RETRYABLE_STATUSES = {"failed", "conflict"}

STATUS_COLORS = {
    "synced": "#0A8F77", "completed": "#0A8F77", "done": "#0A8F77", "sent": "#0A8F77",
    "pending": "#1D4ED8", "queued": "#1D4ED8", "processing": "#1D4ED8",
    "conflict": "#B45309",
    "failed": "#BE123C", "error": "#BE123C",
}

DIALOG_QSS = "QDialog { background-color: #F4F7FC; }"


class SyncStatusDialog(QDialog):
    """Show durable sync state and allow retrying recoverable operations."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Synchronization status")
        self.setMinimumSize(960, 560)
        self._session = get_session()
        self._build_ui()
        self.refresh()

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
    def _cell(text, right: bool = False, color: str = None) -> QTableWidgetItem:
        item = QTableWidgetItem(str(text))
        align = Qt.AlignRight if right else Qt.AlignLeft
        item.setTextAlignment(int(align | Qt.AlignVCenter))
        item.setToolTip(str(text))
        if color:
            item.setForeground(QColor(color))
            font = item.font()
            font.setBold(True)
            item.setFont(font)
        return item

    # ------------------------------------------------------------------ UI --

    def _build_ui(self) -> None:
        # Imported here because sales_history_window imports this dialog (avoids a circular import).
        from app.ui.main.sales_history_window import HISTORY_QSS, _combo_arrow_path

        self.setStyleSheet(HISTORY_QSS.replace("__ARROW__", _combo_arrow_path()) + DIALOG_QSS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(16)

        # ---- Header ----
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(self._label("Synchronization", "pageTitle"))
        title_box.addWidget(self._label(
            "Review queued changes and retry anything that failed or conflicted", "pageSubtitle"
        ))
        header.addLayout(title_box)
        header.addStretch()
        refresh_button = self._button("Refresh", "btnOutline")
        refresh_button.clicked.connect(self.refresh)
        header.addWidget(refresh_button)
        layout.addLayout(header)

        # ---- Status chips (rebuilt on every refresh) ----
        self.chips_layout = QHBoxLayout()
        self.chips_layout.setSpacing(10)
        layout.addLayout(self.chips_layout)

        # ---- Table panel ----
        panel = QFrame()
        panel.setObjectName("panel")
        add_soft_shadow(panel, 22, 5, 26)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 18)
        panel_layout.setSpacing(14)

        self.operations = QTableWidget(0, 6)
        self.operations.setObjectName("historyTable")
        self.operations.setHorizontalHeaderLabels(
            ["ENTITY", "OPERATION", "STATUS", "ATTEMPTS", "QUEUED", "LAST ERROR"]
        )
        self.operations.setAlternatingRowColors(True)
        self.operations.setShowGrid(False)
        self.operations.setWordWrap(False)
        self.operations.setTextElideMode(Qt.ElideRight)
        self.operations.setFrameShape(QFrame.NoFrame)
        self.operations.setFocusPolicy(Qt.NoFocus)
        self.operations.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.operations.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.operations.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.operations.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.operations.verticalHeader().setVisible(False)
        self.operations.verticalHeader().setDefaultSectionSize(46)
        header_view = self.operations.horizontalHeader()
        header_view.setHighlightSections(False)
        header_view.setSectionResizeMode(5, QHeaderView.Stretch)
        for column, width in {0: 200, 1: 130, 2: 120, 3: 100, 4: 160}.items():
            header_view.setSectionResizeMode(column, QHeaderView.Fixed)
            self.operations.setColumnWidth(column, width)
        for column in range(self.operations.columnCount()):
            header_item = self.operations.horizontalHeaderItem(column)
            if header_item is not None:
                align = Qt.AlignRight if column == 3 else Qt.AlignLeft
                header_item.setTextAlignment(int(align | Qt.AlignVCenter))
        self.operations.itemSelectionChanged.connect(self._update_retry_button)
        panel_layout.addWidget(self.operations, 1)

        footer = QHBoxLayout()
        footer.setSpacing(12)
        self.footer_info = self._label("", "syncStatus")
        footer.addWidget(self.footer_info)
        footer.addStretch()
        footer.addWidget(self._label("Select failed or conflicted rows to retry them", "hint"))
        self.retry_button = self._button("Retry selected", "btnPrimary")
        self.retry_button.clicked.connect(self.retry_selected)
        footer.addWidget(self.retry_button)
        close_button = self._button("Close", "btnOutline")
        close_button.clicked.connect(self.accept)
        footer.addWidget(close_button)
        panel_layout.addLayout(footer)

        layout.addWidget(panel, 1)

    def _set_chips(self, counts: dict, conflicts: int) -> None:
        while self.chips_layout.count():
            item = self.chips_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not counts:
            self.chips_layout.addWidget(self._label("Nothing queued — all changes are synced", "chip"))
        for status, count in sorted(counts.items()):
            chip = self._label(f"{str(status).title()}: {count}", "chip")
            color = STATUS_COLORS.get(str(status).lower())
            if color:
                chip.setStyleSheet(f"color: {color};")
            self.chips_layout.addWidget(chip)
        conflict_chip = self._label(f"Open conflicts: {conflicts}", "chip")
        if conflicts:
            conflict_chip.setStyleSheet(f"color: {STATUS_COLORS['conflict']};")
        self.chips_layout.addWidget(conflict_chip)
        self.chips_layout.addStretch()

    # ---------------------------------------------------------------- data --

    def refresh(self) -> None:
        self._session.expire_all()
        operations = self._session.query(SyncOperation).order_by(
            SyncOperation.queued_at.desc()
        ).limit(200).all()
        counts = {}
        for operation in operations:
            counts[operation.status] = counts.get(operation.status, 0) + 1
        conflicts = self._session.query(SyncConflict).filter(
            SyncConflict.resolution == "open"
        ).count()
        self._set_chips(counts, conflicts)

        self.operations.setRowCount(len(operations))
        for row, operation in enumerate(operations):
            status = str(operation.status)
            self.operations.setItem(row, 0, self._cell(f"{operation.entity_type}:{operation.entity_id[:8]}"))
            self.operations.setItem(row, 1, self._cell(operation.operation))
            self.operations.setItem(
                row, 2, self._cell(status.title(), color=STATUS_COLORS.get(status.lower(), "#43557A"))
            )
            self.operations.setItem(row, 3, self._cell(operation.attempts, right=True))
            self.operations.setItem(row, 4, self._cell(self._format_time(operation.queued_at)))
            self.operations.setItem(row, 5, self._cell(operation.last_error or "—"))
            first = self.operations.item(row, 0)
            first.setData(Qt.UserRole, operation.id)
            first.setData(Qt.UserRole + 1, status.lower())

        self.footer_info.setText(
            f"Showing the latest {len(operations)} operation(s)" if operations else "No sync operations yet"
        )
        self._update_retry_button()

    def _selected_rows(self) -> list:
        return sorted({index.row() for index in self.operations.selectedIndexes()})

    def _update_retry_button(self) -> None:
        """Enable Retry only when a failed or conflicted operation is selected."""
        retryable = any(
            self.operations.item(row, 0).data(Qt.UserRole + 1) in RETRYABLE_STATUSES
            for row in self._selected_rows()
            if self.operations.item(row, 0) is not None
        )
        self.retry_button.setEnabled(retryable)

    def retry_selected(self) -> None:
        rows = self._selected_rows()
        if not rows:
            return
        operation_ids = [self.operations.item(row, 0).data(Qt.UserRole) for row in rows]
        requeued = 0
        for operation_id in operation_ids:
            operation = self._session.query(SyncOperation).filter(
                SyncOperation.id == operation_id
            ).first()
            if operation and operation.status in RETRYABLE_STATUSES:
                operation.status = "pending"
                operation.next_attempt_at = None
                operation.last_error = None
                conflict = self._session.query(SyncConflict).filter(
                    SyncConflict.operation_id == operation.id,
                    SyncConflict.resolution == "open",
                ).first()
                if conflict:
                    conflict.resolution = "dismissed"
                    conflict.resolved_at = datetime.utcnow()
                requeued += 1
        self._session.commit()
        self.refresh()
        self.footer_info.setText(f"{requeued} operation(s) re-queued — they will go out on the next sync")

    @staticmethod
    def _format_time(value) -> str:
        return value.strftime("%Y-%m-%d %H:%M") if value else ""

    def closeEvent(self, event) -> None:
        self._session.close()
        super().closeEvent(event)