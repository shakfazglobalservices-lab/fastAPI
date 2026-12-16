"""
Icon management and resource utilities.

Provides access to application icons using Qt resource system.
"""

from pathlib import Path
from typing import Dict, Optional
from PySide6.QtGui import QIcon, QPixmap, QColor
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QStyle, QApplication

from app.core.logger import get_logger

logger = get_logger(__name__)


class IconFactory:
    """Factory for creating themed icons."""

    # Cache for generated icons
    _icon_cache: Dict[str, QIcon] = {}

    @staticmethod
    def get_app_icon() -> QIcon:
        """Get application icon."""
        logo_path = Path(__file__).resolve().parents[2] / "assets" / "shakfaz_logo.png"
        if logo_path.exists():
            return QIcon(str(logo_path))
        return IconFactory._get_icon("app")

    @staticmethod
    def get_icon(name: str, size: int = 24) -> QIcon:
        """
        Get icon by name.
        
        Args:
            name: Icon name
            size: Icon size in pixels
            
        Returns:
            QIcon instance
        """
        cache_key = f"{name}_{size}"
        
        if cache_key in IconFactory._icon_cache:
            return IconFactory._icon_cache[cache_key]
        
        icon = IconFactory._get_icon(name)
        IconFactory._icon_cache[cache_key] = icon
        return icon

    @staticmethod
    def _get_icon(name: str) -> QIcon:
        """
        Get icon by name (internal).
        
        Uses system icons when available, falls back to colored shapes.
        
        Args:
            name: Icon name
            
        Returns:
            QIcon instance
        """
        # Map icon names to system icons or create colored icons
        icon_map = {
            "app": "application-x-executable",
            "home": "go-home",
            "dashboard": "view-statistics",
            "settings": "preferences-system",
            "logout": "system-log-out",
            "login": "system-log-in",
            "user": "user-info",
            "users": "system-users",
            "add": "list-add",
            "delete": "list-remove",
            "edit": "document-edit",
            "save": "document-save",
            "search": "system-search",
            "refresh": "view-refresh",
            "close": "window-close",
            "minimize": "window-minimize",
            "maximize": "window-maximize",
            "menu": "open-menu",
            "back": "go-previous",
            "forward": "go-next",
            "up": "go-up",
            "down": "go-down",
            "left": "go-previous",
            "right": "go-next",
            "menu_sidebar": "view-list-tree",
            "menu_grid": "view-grid",
            "menu_table": "view-list-details",
            "sync": "view-refresh",
            "cloud_upload": "document-send",
            "download": "document-save",
            "upload": "document-open",
            "folder": "folder",
            "file": "document",
            "print": "document-print",
            "export": "document-save-as",
            "import": "document-open",
            "help": "dialog-information",
            "warning": "dialog-warning",
            "error": "dialog-error",
            "success": "dialog-ok",
            "question": "dialog-question",
            "info": "dialog-information",
            "bell": "dialog-information",
            "check": "emblem-default",
            "times": "window-close",
            "cog": "preferences-system",
            "power": "system-shutdown",
            "lock": "dialog-password",
            "unlock": "object-locked",
            "eye": "object-visible",
            "eye_slash": "object-hidden",
            "copy": "edit-copy",
            "paste": "edit-paste",
            "cut": "edit-cut",
            "undo": "edit-undo",
            "redo": "edit-redo",
            "chevron_up": "go-up",
            "chevron_down": "go-down",
            "chevron_left": "go-previous",
            "chevron_right": "go-next",
            "arrow_up": "go-up",
            "arrow_down": "go-down",
            "arrow_left": "go-previous",
            "arrow_right": "go-next",
            "plus": "list-add",
            "minus": "list-remove",
            "calendar": "document-properties",
            "clock": "document-properties",
            "envelope": "mail-send",
            "phone": "call-start",
            "map": "document-properties",
            "star": "emblem-favorite",
            "heart": "emblem-favorite",
            "trash": "edit-delete",
            "clipboard": "edit-paste",
            "cash": "document-properties",
            "dollar": "document-properties",
            "rupee": "document-properties",
            "naira": "document-properties",
        }
        
        # Try to get system icon
        icon_name = icon_map.get(name, name)
        icon = QIcon.fromTheme(icon_name)
        
        if icon.isNull():
            # Fallback: create a colored icon
            icon = IconFactory._create_placeholder_icon(name)
        
        return icon

    @staticmethod
    def _create_placeholder_icon(name: str, size: int = 24) -> QIcon:
        """
        Create placeholder icon.
        
        Args:
            name: Icon name
            size: Icon size
            
        Returns:
            QIcon instance
        """
        from app.ui.styles.theme import theme
        
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)
        
        # Create a simple colored square as placeholder
        color_map = {
            "error": theme.colors.ERROR,
            "warning": theme.colors.WARNING,
            "success": theme.colors.SUCCESS,
            "info": theme.colors.INFO,
            "delete": theme.colors.ERROR,
            "add": theme.colors.SUCCESS,
            "sync": theme.colors.INFO,
        }
        
        color = QColor(color_map.get(name, theme.colors.TEAL))
        pixmap.fill(color)
        
        return QIcon(pixmap)

    @staticmethod
    def clear_cache() -> None:
        """Clear icon cache."""
        IconFactory._icon_cache.clear()


class StandardIcons:
    """Standard Qt icons for common operations."""

    @staticmethod
    def success() -> QIcon:
        """Success icon."""
        return IconFactory.get_icon("success")

    @staticmethod
    def warning() -> QIcon:
        """Warning icon."""
        return IconFactory.get_icon("warning")

    @staticmethod
    def error() -> QIcon:
        """Error icon."""
        return IconFactory.get_icon("error")

    @staticmethod
    def info() -> QIcon:
        """Info icon."""
        return IconFactory.get_icon("info")

    @staticmethod
    def add() -> QIcon:
        """Add icon."""
        return IconFactory.get_icon("add")

    @staticmethod
    def delete() -> QIcon:
        """Delete icon."""
        return IconFactory.get_icon("delete")

    @staticmethod
    def edit() -> QIcon:
        """Edit icon."""
        return IconFactory.get_icon("edit")

    @staticmethod
    def save() -> QIcon:
        """Save icon."""
        return IconFactory.get_icon("save")

    @staticmethod
    def cancel() -> QIcon:
        """Cancel icon."""
        return IconFactory.get_icon("close")

    @staticmethod
    def search() -> QIcon:
        """Search icon."""
        return IconFactory.get_icon("search")

    @staticmethod
    def refresh() -> QIcon:
        """Refresh icon."""
        return IconFactory.get_icon("refresh")

    @staticmethod
    def settings() -> QIcon:
        """Settings icon."""
        return IconFactory.get_icon("settings")

    @staticmethod
    def logout() -> QIcon:
        """Logout icon."""
        return IconFactory.get_icon("logout")

    @staticmethod
    def login() -> QIcon:
        """Login icon."""
        return IconFactory.get_icon("login")

    @staticmethod
    def sync() -> QIcon:
        """Sync icon."""
        return IconFactory.get_icon("sync")

    @staticmethod
    def download() -> QIcon:
        """Download icon."""
        return IconFactory.get_icon("download")

    @staticmethod
    def upload() -> QIcon:
        """Upload icon."""
        return IconFactory.get_icon("upload")


# Convenience functions
def get_icon(name: str) -> QIcon:
    """Get icon by name."""
    return IconFactory.get_icon(name)


def clear_icon_cache() -> None:
    """Clear icon cache."""
    IconFactory.clear_cache()
