"""Label components."""

from typing import Optional
from PySide6.QtWidgets import QLabel, QWidget
from PySide6.QtCore import Qt

from app.ui.styles.theme import theme


class BaseLabel(QLabel):
    """Base label with common functionality."""

    def __init__(
        self,
        text: str = "",
        parent: Optional[QWidget] = None,
    ):
        """Initialize label."""
        super().__init__(text, parent)


class Heading1(BaseLabel):
    """H1 heading (32px, bold)."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize H1 heading."""
        super().__init__(text, parent)
        self.setObjectName("heading1")
        self.setStyleSheet(f"""
            QLabel {{
                font-size: {theme.typography.H1}px;
                font-weight: {theme.typography.WEIGHT_BOLD};
                color: {theme.colors.TEXT_PRIMARY};
            }}
        """)


class Heading2(BaseLabel):
    """H2 heading (24px, semibold)."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize H2 heading."""
        super().__init__(text, parent)
        self.setObjectName("heading2")
        self.setStyleSheet(f"""
            QLabel {{
                font-size: {theme.typography.H2}px;
                font-weight: {theme.typography.WEIGHT_SEMIBOLD};
                color: {theme.colors.TEXT_PRIMARY};
            }}
        """)


class Heading3(BaseLabel):
    """H3 heading (18px, semibold)."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize H3 heading."""
        super().__init__(text, parent)
        self.setObjectName("heading3")
        self.setStyleSheet(f"""
            QLabel {{
                font-size: {theme.typography.H3}px;
                font-weight: {theme.typography.WEIGHT_SEMIBOLD};
                color: {theme.colors.TEXT_PRIMARY};
            }}
        """)


class SecondaryLabel(BaseLabel):
    """Secondary text label (muted gray)."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize secondary label."""
        super().__init__(text, parent)
        self.setObjectName("secondary")
        self.setStyleSheet(f"""
            QLabel {{
                color: {theme.colors.TEXT_SECONDARY};
            }}
        """)


class BodyText(BaseLabel):
    """Body text label (normal)."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize body text."""
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                font-size: {theme.typography.BODY}px;
                color: {theme.colors.TEXT_PRIMARY};
            }}
        """)


class BodySmallText(BaseLabel):
    """Small body text label."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize small body text."""
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                font-size: {theme.typography.BODY_SMALL}px;
                color: {theme.colors.TEXT_SECONDARY};
            }}
        """)


class ErrorLabel(BaseLabel):
    """Error message label."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize error label."""
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                color: {theme.colors.ERROR};
                font-size: {theme.typography.BODY_SMALL}px;
            }}
        """)


class SuccessLabel(BaseLabel):
    """Success message label."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize success label."""
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                color: {theme.colors.SUCCESS};
                font-size: {theme.typography.BODY_SMALL}px;
            }}
        """)


class WarningLabel(BaseLabel):
    """Warning message label."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize warning label."""
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                color: {theme.colors.WARNING};
                font-size: {theme.typography.BODY_SMALL}px;
            }}
        """)


class InfoLabel(BaseLabel):
    """Info message label."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize info label."""
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                color: {theme.colors.INFO};
                font-size: {theme.typography.BODY_SMALL}px;
            }}
        """)


class CodeLabel(BaseLabel):
    """Code/monospace text label."""

    def __init__(self, text: str = "", parent: Optional[QWidget] = None):
        """Initialize code label."""
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QLabel {{
                font-family: {theme.typography.FAMILY_MONO};
                font-size: {theme.typography.CODE}px;
                color: {theme.colors.CHARCOAL};
                background-color: {theme.colors.OFF_WHITE};
                padding: {theme.spacing.XS}px {theme.spacing.SM}px;
                border-radius: {theme.radius.SMALL}px;
            }}
        """)
        self.setTextInteractionFlags(Qt.TextSelectableByMouse)
