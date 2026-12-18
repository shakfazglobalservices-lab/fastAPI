"""Synchronization status and recovery dialog."""

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from app.database.connection import get_session
from app.database.models.sync import SyncConflict, SyncOperation


class SyncStatusDialog(QDialog):
    """Show durable sync state and allow retrying recoverable operations."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Synchronization status")
        self.setMinimumSize(860, 480)
        self._session = get_session()
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)

        self.operations = QTableWidget(0, 6)
        self.operations.setHorizontalHeaderLabels(
            ["Entity", "Operation", "Status", "Attempts", "Queued", "Last error"]
        )
        self.operations.setSelectionBehavior(QTableWidget.SelectRows)
        self.operations.setEditTriggers(QTableWidget.NoEditTriggers)
        self.operations.setAlternatingRowColors(True)
        self.operations.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.operations)

        actions = QHBoxLayout()
        self.retry_button = QPushButton("Retry selected failed/conflict")
        self.retry_button.clicked.connect(self.retry_selected)
        actions.addWidget(self.retry_button)
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh)
        actions.addWidget(refresh_button)
        actions.addStretch()
        close = QDialogButtonBox(QDialogButtonBox.Close)
        close.rejected.connect(self.reject)
        close.accepted.connect(self.accept)
        actions.addWidget(close)
        layout.addLayout(actions)

    def refresh(self) -> None:
        operations = self._session.query(SyncOperation).order_by(
            SyncOperation.queued_at.desc()
        ).limit(200).all()
        counts = {}
        for operation in operations:
            counts[operation.status] = counts.get(operation.status, 0) + 1
        conflicts = self._session.query(SyncConflict).filter(
            SyncConflict.resolution == "open"
        ).count()
        self.summary.setText(
            "Queued operations: "
            + ", ".join(f"{key}: {value}" for key, value in sorted(counts.items()))
            + f"  |  Open conflicts: {conflicts}"
        )

        self.operations.setRowCount(len(operations))
        for row, operation in enumerate(operations):
            values = (
                f"{operation.entity_type}:{operation.entity_id[:8]}",
                operation.operation,
                operation.status,
                str(operation.attempts),
                self._format_time(operation.queued_at),
                operation.last_error or "",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.operations.setItem(row, column, item)
            self.operations.item(row, 0).setData(Qt.UserRole, operation.id)
        self.operations.resizeColumnsToContents()
        self.retry_button.setEnabled(bool(operations))

    def retry_selected(self) -> None:
        rows = {index.row() for index in self.operations.selectedIndexes()}
        if not rows:
            return
        operation_ids = [self.operations.item(row, 0).data(Qt.UserRole) for row in rows]
        for operation_id in operation_ids:
            operation = self._session.query(SyncOperation).filter(
                SyncOperation.id == operation_id
            ).first()
            if operation and operation.status in {"failed", "conflict"}:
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
        self._session.commit()
        self.refresh()

    @staticmethod
    def _format_time(value) -> str:
        return value.strftime("%Y-%m-%d %H:%M") if value else ""

    def closeEvent(self, event) -> None:
        self._session.close()
        super().closeEvent(event)
