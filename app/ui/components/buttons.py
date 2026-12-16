"""Button components."""

from typing import Optional, Callable
from PySide6.QtWidgets import QPushButton, QWidget
from PySide6.QtCore import Qt, Signal

from app.ui.styles.theme import theme
from app.ui.styles.icons import IconFactory


class BaseButton(QPushButton):
    """Base button with common functionality."""

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        on_click: Optional[Callable] = None,
        icon_name: Optional[str] = None,
    ):
        """
        Initialize button.
        
        Args:
            text: Button text
            parent: Parent widget
            on_click: Click callback
            icon_name: Icon name
        """
        super().__init__(text, parent)
        
        self.setMinimumHeight(theme.components.BUTTON_HEIGHT)
        self.setCursor(Qt.PointingHandCursor)
        
        if on_click:
            self.clicked.connect(on_click)
        
        if icon_name:
            self.setIcon(IconFactory.get_icon(icon_name))


class PrimaryButton(BaseButton):
    """Primary action button (teal, prominent)."""

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        on_click: Optional[Callable] = None,
        icon_name: Optional[str] = None,
    ):
        """Initialize primary button."""
        super().__init__(text, parent, on_click, icon_name)


class SecondaryButton(BaseButton):
    """Secondary action button (slate, less prominent)."""

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        on_click: Optional[Callable] = None,
        icon_name: Optional[str] = None,
    ):
        """Initialize secondary button."""
        super().__init__(text, parent, on_click, icon_name)
        self.setObjectName("secondary")


class DangerButton(BaseButton):
    """Danger action button (red, destructive)."""

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        on_click: Optional[Callable] = None,
        icon_name: Optional[str] = None,
    ):
        """Initialize danger button."""
        super().__init__(text, parent, on_click, icon_name)
        self.setObjectName("danger")


class GhostButton(BaseButton):
    """Ghost button (transparent, text-based)."""

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        on_click: Optional[Callable] = None,
        icon_name: Optional[str] = None,
    ):
        """Initialize ghost button."""
        super().__init__(text, parent, on_click, icon_name)
        self.setObjectName("ghost")


class LoadingButton(BaseButton):
    """Button with loading state."""

    loading_changed = Signal(bool)

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
        on_click: Optional[Callable] = None,
    ):
        """Initialize loading button."""
        super().__init__(text, parent, on_click)
        self._is_loading = False
        self._original_text = text

    def set_loading(self, is_loading: bool) -> None:
        """
        Set loading state.
        
        Args:
            is_loading: Whether button is loading
        """
        self._is_loading = is_loading
        
        if is_loading:
            self.setText("Loading...")
            self.setEnabled(False)
        else:
            self.setText(self._original_text)
            self.setEnabled(True)
        
        self.loading_changed.emit(is_loading)

    def is_loading(self) -> bool:
        """Check if button is loading."""
        return self._is_loading
