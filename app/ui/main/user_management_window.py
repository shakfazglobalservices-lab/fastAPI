"""Owner user and salesperson administration."""

from PySide6.QtWidgets import QInputDialog, QMainWindow, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from app.database.connection import get_session
from app.services.session_service import SessionService
from app.services.user_management_service import UserManagementService


class UserManagementWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Users and Salespeople")
        self.setMinimumSize(850, 560)
        self.session = get_session()
        self.service = UserManagementService(self.session)
        self.context = SessionService.require_auth()
        central = QWidget(); self.setCentralWidget(central); layout = QVBoxLayout(central)
        add = QPushButton("Add User / Salesperson"); add.clicked.connect(self._add_user); layout.addWidget(add)
        toggle = QPushButton("Activate / Deactivate Selected"); toggle.clicked.connect(self._toggle_user); layout.addWidget(toggle)
        self.table = QTableWidget(0, 4); self.table.setHorizontalHeaderLabels(["Username", "Email", "Role", "Status"]); self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows); layout.addWidget(self.table)
        self._load()

    def _load(self):
        users = self.service.list_users(); self.table.setRowCount(0)
        for user in users:
            row = self.table.rowCount(); self.table.insertRow(row)
            values = (user.username, user.email or "", user.role.name if user.role else "Unassigned", "Active" if user.is_active else "Inactive")
            for col, value in enumerate(values): self.table.setItem(row, col, QTableWidgetItem(str(value)))
            self.table.item(row, 0).setData(32, str(user.id))
        self.table.resizeColumnsToContents()

    def _add_user(self):
        username, accepted = QInputDialog.getText(self, "New user", "Username:")
        if not accepted: return
        passcode, accepted = QInputDialog.getText(self, "New user", "Passcode:")
        if not accepted: return
        role, accepted = QInputDialog.getItem(self, "New user", "Role:", ["Salesperson", "Manager", "Owner"], 0, False)
        if not accepted: return
        email, accepted = QInputDialog.getText(self, "New user", "Email (optional):")
        if accepted:
            try: self.service.create_user(username, passcode, role, email); self._load()
            except Exception as error: QMessageBox.warning(self, "User not saved", str(error))

    def _toggle_user(self):
        row = self.table.currentRow()
        if row < 0: return
        user_id = self.table.item(row, 0).data(32)
        try:
            user = next(item for item in self.service.list_users() if str(item.id) == user_id)
            self.service.set_active(user.id, not user.is_active); self._load()
        except Exception as error: QMessageBox.warning(self, "Update failed", str(error))

    def closeEvent(self, event):
        self.session.close(); super().closeEvent(event)
