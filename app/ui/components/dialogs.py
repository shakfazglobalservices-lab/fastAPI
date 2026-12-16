"""Dialog components."""

from typing import Optional, Callable
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel
)
from PySide6.QtCore import Qt

from app.ui.styles.theme import theme
from app.ui.styles.icons import StandardIcons
from app.ui.components.buttons import PrimaryButton, SecondaryButton, DangerButton
from app.ui.components.labels import Heading2


class MessageDialog(QDialog):
    """Base dialog for messages."""

    def __init__(
        self,
        title: str = "",
        message: str = "",
        parent: Optional[QWidget] = None,
    ):
        """
        Initialize message dialog.
        
        Args:
            title: Dialog title
            message: Message text
            parent: Parent widget
        """
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(theme.components.DIALOG_MIN_WIDTH)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {theme.colors.WHITE};
                border-radius: {theme.components.DIALOG_RADIUS}px;
            }}
        """)
        
        self._setup_ui(title, message)

    def _setup_ui(self, title: str, message: str) -> None:
        """Setup dialog UI."""
        layout = QVBoxLayout()
        layout.setSpacing(theme.spacing.MD)
        layout.setContentsMargins(theme.spacing.LG, theme.spacing.LG, theme.spacing.LG, theme.spacing.LG)
        
        # Title
        if title:
            title_label = Heading2(title)
            layout.addWidget(title_label)
        
        # Message
        if message:
            message_label = QLabel(message)
            message_label.setWordWrap(True)
            layout.addWidget(message_label)
        
        # Button layout
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        ok_button = PrimaryButton("OK")
        ok_button.clicked.connect(self.accept)
        button_layout.addWidget(ok_button)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)


class ErrorDialog(MessageDialog):
    """Error message dialog."""

    def __init__(
        self,
        title: str = "Error",
        message: str = "",
        parent: Optional[QWidget] = None,
    ):
        """Initialize error dialog."""
        super().__init__(title, message, parent)
        self.setWindowIcon(StandardIcons.error())


class WarningDialog(MessageDialog):
    """Warning message dialog."""

    def __init__(
        self,
        title: str = "Warning",
        message: str = "",
        parent: Optional[QWidget] = None,
    ):
        """Initialize warning dialog."""
        super().__init__(title, message, parent)
        self.setWindowIcon(StandardIcons.warning())


class SuccessDialog(MessageDialog):
    """Success message dialog."""

    def __init__(
        self,
        title: str = "Success",
        message: str = "",
        parent: Optional[QWidget] = None,
    ):
        """Initialize success dialog."""
        super().__init__(title, message, parent)
        self.setWindowIcon(StandardIcons.success())


class InfoDialog(MessageDialog):
    """Info message dialog."""

    def __init__(
        self,
        title: str = "Information",
        message: str = "",
        parent: Optional[QWidget] = None,
    ):
        """Initialize info dialog."""
        super().__init__(title, message, parent)
        self.setWindowIcon(StandardIcons.info())


class ConfirmDialog(MessageDialog):
    """Confirmation dialog with Yes/No buttons."""

    def __init__(
        self,
        title: str = "Confirm",
        message: str = "",
        parent: Optional[QWidget] = None,
        on_yes: Optional[Callable] = None,
        on_no: Optional[Callable] = None,
    ):
        """
        Initialize confirmation dialog.
        
        Args:
            title: Dialog title
            message: Message text
            parent: Parent widget
            on_yes: Callback when Yes is clicked
            on_no: Callback when No is clicked
        """
        self._on_yes = on_yes
        self._on_no = on_no
        super().__init__(title, message, parent)

    def _setup_ui(self, title: str, message: str) -> None:
        """Setup dialog UI with Yes/No buttons."""
        layout = QVBoxLayout()
        layout.setSpacing(theme.spacing.MD)
        layout.setContentsMargins(theme.spacing.LG, theme.spacing.LG, theme.spacing.LG, theme.spacing.LG)
        
        # Title
        if title:
            title_label = Heading2(title)
            layout.addWidget(title_label)
        
        # Message
        if message:
            message_label = QLabel(message)
            message_label.setWordWrap(True)
            layout.addWidget(message_label)
        
        # Button layout
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        no_button = SecondaryButton("No")
        no_button.clicked.connect(self._on_no_clicked)
        button_layout.addWidget(no_button)
        
        yes_button = PrimaryButton("Yes")
        yes_button.clicked.connect(self._on_yes_clicked)
        button_layout.addWidget(yes_button)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def _on_yes_clicked(self) -> None:
        """Handle Yes button click."""
        if self._on_yes:
            self._on_yes()
        self.accept()

    def _on_no_clicked(self) -> None:
        """Handle No button click."""
        if self._on_no:
            self._on_no()
        self.reject()


class DeleteConfirmDialog(ConfirmDialog):
    """Confirmation dialog for delete operations."""

    def __init__(
        self,
        item_name: str = "item",
        parent: Optional[QWidget] = None,
        on_delete: Optional[Callable] = None,
    ):
        """
        Initialize delete confirmation dialog.
        
        Args:
            item_name: Name of item to delete
            parent: Parent widget
            on_delete: Callback when delete is confirmed
        """
        message = f"Are you sure you want to delete '{item_name}'? This action cannot be undone."
        super().__init__(
            title="Delete Confirmation",
            message=message,
            parent=parent,
            on_yes=on_delete,
        )
        
        # Make yes button red for delete
        for widget in self.findChildren(PrimaryButton):
            widget.setObjectName("danger")
            widget.setStyleSheet(f"""
                QPushButton#danger {{
                    background-color: {theme.colors.ERROR};
                }}
            """)


class InputDialog(QDialog):
    """Dialog for getting user input."""

    def __init__(
        self,
        title: str = "Input",
        label: str = "Enter value:",
        default_value: str = "",
        parent: Optional[QWidget] = None,
    ):
        """
        Initialize input dialog.
        
        Args:
            title: Dialog title
            label: Input label
            default_value: Default value
            parent: Parent widget
        """
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(theme.components.DIALOG_MIN_WIDTH)
        
        from app.ui.components.inputs import ValidatedLineEdit
        
        layout = QVBoxLayout()
        layout.setSpacing(theme.spacing.MD)
        layout.setContentsMargins(theme.spacing.LG, theme.spacing.LG, theme.spacing.LG, theme.spacing.LG)
        
        # Label
        if label:
            label_widget = QLabel(label)
            layout.addWidget(label_widget)
        
        # Input
        self.input_field = ValidatedLineEdit()
        self.input_field.setText(default_value)
        layout.addWidget(self.input_field)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        cancel_button = SecondaryButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        ok_button = PrimaryButton("OK")
        ok_button.clicked.connect(self.accept)
        button_layout.addWidget(ok_button)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)

    def get_value(self) -> str:
        """Get input value."""
        return self.input_field.text()
