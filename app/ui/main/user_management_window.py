"""Owner user and salesperson administration.

Styled to match the Sales History, Products, Orders and Finance pages.
"""

from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QHeaderView, QInputDialog,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from app.database.connection import get_session
from app.services.session_service import SessionService
from app.services.user_management_service import UserManagementService
from app.ui.components.cards import add_soft_shadow
from app.ui.main.sales_history_window import HISTORY_QSS, _combo_arrow_path

# Only what Sales History's stylesheet does not already provide.
USERS_QSS = """
QLineEdit#searchInput {
    background-color: #FFFFFF; border: 1px solid #DCE4F3; border-radius: 12px;
    padding: 0px 14px; min-height: 44px; font-size: 15px; color: #0B1534;
}
QLineEdit#searchInput:hover { border: 1px solid #9FB3D9; }
QLineEdit#searchInput:focus { border: 2px solid #2563EB; }
"""

STATUS_TEXT_COLORS = {"active": "#0A8F77", "inactive": "#BE123C"}


class UserManagementWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shakfaz Store - Users and Salespeople")
        self.setMinimumSize(850, 560)
        self.session = get_session()
        self.service = UserManagementService(self.session)
        self.context = SessionService.require_auth()
        self._users = []
        self._setup_ui()
        self._load()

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
    def _cell(text, status: bool = False) -> QTableWidgetItem:
        item = QTableWidgetItem(str(text))
        item.setTextAlignment(int(Qt.AlignLeft | Qt.AlignVCenter))
        if status:
            item.setForeground(QColor(STATUS_TEXT_COLORS.get(str(text).lower(), "#43557A")))
            font = item.font()
            font.setBold(True)
            item.setFont(font)
        return item

    # ------------------------------------------------------------------ UI --

    def _setup_ui(self) -> None:
        central = QWidget()
        central.setStyleSheet(HISTORY_QSS.replace("__ARROW__", _combo_arrow_path()) + USERS_QSS)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 4, 12, 16)
        root.setSpacing(18)

        # ---- Header ----
        header = QHBoxLayout()
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(self._label("Users & Salespeople", "pageTitle"))
        title_box.addWidget(self._label("Manage who can sign in and what they can do", "pageSubtitle"))
        header.addLayout(title_box)
        header.addStretch()
        self.count_chip = self._label("0 user(s)", "chip")
        header.addWidget(self.count_chip)
        refresh = self._button("Refresh", "btnOutline")
        refresh.clicked.connect(self._load)
        header.addWidget(refresh)
        add = self._button("+ Add User", "btnPrimary")
        add.clicked.connect(self._add_user)
        header.addWidget(add)
        root.addLayout(header)

        # ---- Panel ----
        panel = QFrame()
        panel.setObjectName("panel")
        add_soft_shadow(panel, 22, 5, 26)
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 18)
        panel_layout.setSpacing(14)

        filters = QHBoxLayout()
        filters.setSpacing(12)
        self.search = QLineEdit()
        self.search.setObjectName("searchInput")
        self.search.setPlaceholderText("Search by username, email, or role...")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._apply_filters)
        filters.addWidget(self.search, 1)
        filters.addWidget(self._label("Status", "fieldCaption"))
        self.status_filter = QComboBox()
        self.status_filter.setObjectName("historyCombo")
        self.status_filter.setMinimumWidth(160)
        for label, value in (("All", None), ("Active", True), ("Inactive", False)):
            self.status_filter.addItem(label, value)
        self.status_filter.currentIndexChanged.connect(self._apply_filters)
        filters.addWidget(self.status_filter)
        panel_layout.addLayout(filters)

        self.table = QTableWidget(0, 4)
        self.table.setObjectName("historyTable")
        self.table.setHorizontalHeaderLabels(["USERNAME", "EMAIL", "ROLE", "STATUS"])
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.ElideRight)
        self.table.setFrameShape(QFrame.NoFrame)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(52)
        header_view = self.table.horizontalHeader()
        header_view.setHighlightSections(False)
        header_view.setSectionResizeMode(0, QHeaderView.Stretch)
        header_view.setSectionResizeMode(1, QHeaderView.Stretch)
        for column, width in {2: 170, 3: 130}.items():
            header_view.setSectionResizeMode(column, QHeaderView.Fixed)
            self.table.setColumnWidth(column, width)
        self.table.itemSelectionChanged.connect(self._update_toggle_button)
        panel_layout.addWidget(self.table, 1)

        footer = QHBoxLayout()
        footer.setSpacing(12)
        self.info_label = self._label("", "syncStatus")
        footer.addWidget(self.info_label)
        footer.addStretch()
        footer.addWidget(self._label("Select a user to activate or deactivate them", "hint"))
        self.toggle_button = self._button("Activate / Deactivate", "btnOutline")
        self.toggle_button.setEnabled(False)
        self.toggle_button.clicked.connect(self._toggle_user)
        footer.addWidget(self.toggle_button)
        panel_layout.addLayout(footer)

        root.addWidget(panel, 1)

    # ---------------------------------------------------------------- data --

    def _load(self) -> None:
        try:
            self.session.expire_all()
            self._users = self.service.list_users()
            self._apply_filters()
        except Exception as error:
            QMessageBox.warning(self, "Users unavailable", str(error))

    def _apply_filters(self) -> None:
        query = self.search.text().strip().lower()
        status = self.status_filter.currentData()
        rows = []
        for user in self._users:
            role = user.role.name if user.role else "Unassigned"
            if query and query not in f"{user.username} {user.email or ''} {role}".lower():
                continue
            if status is not None and bool(user.is_active) != status:
                continue
            rows.append((user, role))

        self.table.setRowCount(len(rows))
        for row, (user, role) in enumerate(rows):
            self.table.setItem(row, 0, self._cell(user.username))
            self.table.setItem(row, 1, self._cell(user.email or "—"))
            self.table.setItem(row, 2, self._cell(role))
            self.table.setItem(row, 3, self._cell("Active" if user.is_active else "Inactive", status=True))
            self.table.item(row, 0).setData(32, str(user.id))

        self.count_chip.setText(f"{len(self._users)} user(s)")
        self.info_label.setText(
            f"Showing {len(rows)} of {len(self._users)} users" if rows else "No users found"
        )
        self._update_toggle_button()

    def _selected_user(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            return None
        user_id = self.table.item(row, 0).data(32)
        return next((item for item in self._users if str(item.id) == user_id), None)

    def _update_toggle_button(self) -> None:
        user = self._selected_user() if self.table.selectionModel().hasSelection() else None
        if user is None:
            self.toggle_button.setText("Activate / Deactivate")
            self.toggle_button.setEnabled(False)
            return
        self.toggle_button.setText("Deactivate selected" if user.is_active else "Activate selected")
        self.toggle_button.setEnabled(True)

    # -------------------------------------------------------------- actions --

    def _add_user(self) -> None:
        username, accepted = QInputDialog.getText(self, "New user", "Username:")
        if not accepted or not username.strip():
            return
        passcode, accepted = QInputDialog.getText(
            self, "New user", "Passcode:", QLineEdit.EchoMode.Password
        )
        if not accepted or not passcode:
            return
        role, accepted = QInputDialog.getItem(
            self, "New user", "Role:", ["Salesperson", "Manager", "Owner"], 0, False
        )
        if not accepted:
            return
        email, accepted = QInputDialog.getText(self, "New user", "Email (optional):")
        if not accepted:
            return
        try:
            self.service.create_user(username.strip(), passcode, role, email.strip() or None)
            self._load()
        except Exception as error:
            QMessageBox.warning(self, "User not saved", str(error))

    def _toggle_user(self) -> None:
        user = self._selected_user()
        if user is None:
            QMessageBox.information(self, "Select a user", "Select a user first.")
            return
        if user.is_active and str(user.id) == str(self.context.user_id):
            QMessageBox.information(
                self, "Not allowed", "You cannot deactivate the account you are signed in with."
            )
            return
        action = "Deactivate" if user.is_active else "Activate"
        answer = QMessageBox.question(
            self, f"{action} user", f"{action} {user.username}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.set_active(user.id, not user.is_active)
            self._load()
        except Exception as error:
            QMessageBox.warning(self, "Update failed", str(error))

    def closeEvent(self, event) -> None:
        self.session.close()
        super().closeEvent(event)