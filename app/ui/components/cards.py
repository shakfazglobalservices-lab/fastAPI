"""Card components."""

from typing import Optional
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout
from PySide6.QtCore import Qt

from app.ui.styles.theme import theme


class Card(QWidget):
    """Container card with padding and border."""

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize card."""
        super().__init__(parent)
        self.setObjectName("card")
        
        # Set styling
        self.setStyleSheet(f"""
            QWidget#card {{
                background-color: {theme.colors.WHITE};
                border: 1px solid {theme.colors.LIGHT_GRAY};
                border-radius: {theme.components.CARD_RADIUS}px;
            }}
        """)
        
        # Create main layout
        self._layout = QVBoxLayout()
        self._layout.setContentsMargins(
            theme.components.CARD_PADDING,
            theme.components.CARD_PADDING,
            theme.components.CARD_PADDING,
            theme.components.CARD_PADDING,
        )
        self._layout.setSpacing(theme.spacing.MD)
        self.setLayout(self._layout)

    def add_widget(self, widget: QWidget) -> None:
        """Add widget to card."""
        self._layout.addWidget(widget)

    def add_layout(self, layout) -> None:
        """Add layout to card."""
        self._layout.addLayout(layout)

    def set_padding(self, padding: int) -> None:
        """Set card padding."""
        self._layout.setContentsMargins(padding, padding, padding, padding)

    def set_spacing(self, spacing: int) -> None:
        """Set internal spacing."""
        self._layout.setSpacing(spacing)


class AlertCard(Card):
    """Alert/banner card with status color."""

    def __init__(self, parent: Optional[QWidget] = None, status: str = "info"):
        """
        Initialize alert card.
        
        Args:
            parent: Parent widget
            status: Status type (info, success, warning, error)
        """
        super().__init__(parent)
        
        # Map status to color
        status_colors = {
            "success": theme.colors.SUCCESS,
            "warning": theme.colors.WARNING,
            "error": theme.colors.ERROR,
            "info": theme.colors.INFO,
        }
        
        color = status_colors.get(status, theme.colors.INFO)
        
        # Set styling with colored border
        self.setStyleSheet(f"""
            QWidget#card {{
                background-color: {theme.colors.WHITE};
                border: 2px solid {color};
                border-radius: {theme.components.CARD_RADIUS}px;
            }}
        """)


class CollapsibleCard(Card):
    """Card that can be expanded/collapsed."""

    def __init__(self, title: str = "", parent: Optional[QWidget] = None):
        """Initialize collapsible card."""
        super().__init__(parent)
        self._title = title
        self._is_expanded = True

    def toggle(self) -> None:
        """Toggle expanded state."""
        self._is_expanded = not self._is_expanded
        self._update_visibility()

    def set_expanded(self, expanded: bool) -> None:
        """Set expanded state."""
        self._is_expanded = expanded
        self._update_visibility()

    def _update_visibility(self) -> None:
        """Update child visibility."""
        for i in range(1, self._layout.count()):
            widget = self._layout.itemAt(i).widget()
            if widget:
                widget.setVisible(self._is_expanded)


class GroupBox(QWidget):
    """Container with optional title."""

    def __init__(self, title: str = "", parent: Optional[QWidget] = None):
        """Initialize group box."""
        super().__init__(parent)
        self._title = title
        
        # Create main layout
        self._layout = QVBoxLayout()
        self._layout.setSpacing(theme.spacing.MD)
        self.setLayout(self._layout)

    def add_widget(self, widget: QWidget) -> None:
        """Add widget."""
        self._layout.addWidget(widget)

    def add_layout(self, layout) -> None:
        """Add layout."""
        self._layout.addLayout(layout)

    def set_title(self, title: str) -> None:
        """Set title."""
        self._title = title


class SidePanel(QWidget):
    """Side panel container."""

    def __init__(self, width: int = 240, parent: Optional[QWidget] = None):
        """Initialize side panel."""
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(width)
        self.setAttribute(Qt.WA_StyledBackground, True)
        
        self.setStyleSheet(f"""
            QWidget#sidebar {{
                background-color: {theme.colors.NAVY_DEEP};
                border-right: 1px solid {theme.colors.SLATE};
            }}
        """)
        
        # Create main layout
        self._layout = QVBoxLayout()
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self.setLayout(self._layout)

    def add_widget(self, widget: QWidget) -> None:
        """Add widget."""
        self._layout.addWidget(widget)

    def add_layout(self, layout) -> None:
        """Add layout."""
        self._layout.addLayout(layout)


class TopBar(QWidget):
    """Top navigation bar."""

    def __init__(self, height: int = 60, parent: Optional[QWidget] = None):
        """Initialize top bar."""
        super().__init__(parent)
        self.setObjectName("topBar")
        self.setFixedHeight(height)
        self.setAttribute(Qt.WA_StyledBackground, True)
        
        self.setStyleSheet(f"""
            QWidget#topBar {{
                background-color: {theme.colors.SLATE};
                border-bottom: 1px solid {theme.colors.NAVY_DEEP};
            }}
        """)
        
        # Create main layout
        self._layout = QHBoxLayout()
        self._layout.setContentsMargins(theme.spacing.MD, 0, theme.spacing.MD, 0)
        self._layout.setSpacing(theme.spacing.MD)
        self.setLayout(self._layout)

    def add_widget(self, widget: QWidget) -> None:
        """Add widget."""
        self._layout.addWidget(widget)

    def add_stretch(self) -> None:
        """Add stretch space."""
        self._layout.addStretch()

    def add_layout(self, layout) -> None:
        """Add layout."""
        self._layout.addLayout(layout)
