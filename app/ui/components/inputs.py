"""Input components."""

import re
from typing import Optional, Callable, Pattern
from PySide6.QtWidgets import QLineEdit, QWidget
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QValidator, QIntValidator, QDoubleValidator

from app.ui.styles.theme import theme


class ValidatedLineEdit(QLineEdit):
    """Line edit with validation support."""

    validation_changed = Signal(bool)

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        placeholder: str = "",
        validator_pattern: Optional[Pattern] = None,
        validator_callback: Optional[Callable[[str], bool]] = None,
    ):
        """
        Initialize validated line edit.
        
        Args:
            parent: Parent widget
            placeholder: Placeholder text
            validator_pattern: Regex pattern for validation
            validator_callback: Validation callback function
        """
        super().__init__(parent)
        
        self.setPlaceholderText(placeholder)
        self.setMinimumHeight(theme.components.INPUT_HEIGHT)
        
        self._validator_pattern = validator_pattern
        self._validator_callback = validator_callback
        self._is_valid = True
        
        self.textChanged.connect(self._validate)

    def _validate(self) -> None:
        """Validate input."""
        text = self.text()
        is_valid = True
        
        # Check pattern
        if self._validator_pattern and text:
            is_valid = bool(self._validator_pattern.match(text))
        
        # Check callback
        if is_valid and self._validator_callback and text:
            is_valid = self._validator_callback(text)
        
        self._is_valid = is_valid
        self._update_style()
        self.validation_changed.emit(is_valid)

    def _update_style(self) -> None:
        """Update visual style based on validity."""
        if not self.text():
            # Reset to normal when empty
            self.setStyleSheet("")
        elif self._is_valid:
            self.setStyleSheet(f"""
                QLineEdit {{
                    border: 2px solid {theme.colors.SUCCESS};
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QLineEdit {{
                    border: 2px solid {theme.colors.ERROR};
                }}
            """)

    def is_valid(self) -> bool:
        """Check if current value is valid."""
        return self._is_valid

    def set_validator_pattern(self, pattern: Optional[Pattern]) -> None:
        """Set validation pattern."""
        self._validator_pattern = pattern
        self._validate()

    def set_validator_callback(self, callback: Optional[Callable[[str], bool]]) -> None:
        """Set validation callback."""
        self._validator_callback = callback
        self._validate()


class PasswordInput(ValidatedLineEdit):
    """Password input field (masked)."""

    def __init__(self, parent: Optional[QWidget] = None, placeholder: str = "Password"):
        """Initialize password input."""
        super().__init__(parent, placeholder)
        self.setEchoMode(QLineEdit.Password)
        self.setPlaceholderText(placeholder or "Password")


class NumericInput(ValidatedLineEdit):
    """Numeric input field."""

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        placeholder: str = "",
        allow_negative: bool = False,
        allow_decimal: bool = False,
    ):
        """
        Initialize numeric input.
        
        Args:
            parent: Parent widget
            placeholder: Placeholder text
            allow_negative: Allow negative numbers
            allow_decimal: Allow decimal numbers
        """
        super().__init__(parent, placeholder)
        
        self.allow_negative = allow_negative
        self.allow_decimal = allow_decimal
        
        # Build regex pattern
        pattern = r"^-?" if allow_negative else r"^"
        pattern += r"\d+"
        if allow_decimal:
            pattern += r"(\.\d+)?"
        pattern += r"$"
        
        self.set_validator_pattern(re.compile(pattern))


class EmailInput(ValidatedLineEdit):
    """Email input field."""

    EMAIL_PATTERN = re.compile(
        r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    )

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize email input."""
        super().__init__(parent, "Email address", self.EMAIL_PATTERN)
        self.setPlaceholderText("Email address")


class PhoneInput(ValidatedLineEdit):
    """Phone number input field."""

    PHONE_PATTERN = re.compile(r"^\+?[\d\s\-()]{7,}$")

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize phone input."""
        super().__init__(parent, "Phone number", self.PHONE_PATTERN)
        self.setPlaceholderText("Phone number")


class URLInput(ValidatedLineEdit):
    """URL input field."""

    URL_PATTERN = re.compile(
        r"^https?://[^\s/$.?#].[^\s]*$",
        re.IGNORECASE
    )

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize URL input."""
        super().__init__(parent, "URL", self.URL_PATTERN)
        self.setPlaceholderText("https://example.com")
