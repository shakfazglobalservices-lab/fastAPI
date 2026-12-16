"""
Application theme and color definitions.

Defines the complete visual theme including colors, fonts, and spacing.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Colors:
    """Application color palette."""
    
    # Primary colors - Navy and Slate foundation
    NAVY_DEEP = "#1A2847"          # Main background, sidebar
    SLATE = "#2D3E50"              # Secondary backgrounds, cards
    
    # Accent colors - Teal
    TEAL = "#00A8A8"               # Primary accent
    TEAL_LIGHT = "#00D4D4"         # Highlights, hover states
    TEAL_DARK = "#007A7A"          # Pressed states
    
    # Neutrals
    WHITE = "#FFFFFF"              # Text, surfaces
    OFF_WHITE = "#F5F7FA"          # Light surfaces
    LIGHT_GRAY = "#E5E7EB"         # Borders
    GRAY = "#9CA3AF"               # Secondary text
    DARK_GRAY = "#6B7280"          # Secondary text darker
    CHARCOAL = "#374151"           # Dark text
    
    # Status colors
    SUCCESS = "#10B981"            # Positive, completed
    WARNING = "#F59E0B"            # Attention needed
    ERROR = "#EF4444"              # Critical, errors
    INFO = "#3B82F6"               # Information
    
    # Text colors
    TEXT_PRIMARY = "#1F2937"       # Main text
    TEXT_SECONDARY = "#6B7280"     # Helper text
    TEXT_DISABLED = "#D1D5DB"      # Disabled
    TEXT_INVERSE = "#FFFFFF"       # On dark backgrounds


@dataclass
class Typography:
    """Font specifications."""
    
    # Font family
    FAMILY = "Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif"
    FAMILY_MONO = "Courier New, monospace"
    
    # Font sizes (px)
    H1 = 32  # Page title
    H2 = 24  # Section
    H3 = 18  # Subsection
    BODY_LARGE = 15
    BODY = 13
    BODY_SMALL = 12
    LABEL = 12
    CODE = 12
    
    # Font weights
    WEIGHT_NORMAL = 400
    WEIGHT_MEDIUM = 500
    WEIGHT_SEMIBOLD = 600
    WEIGHT_BOLD = 700
    
    # Line heights
    TIGHT = 1.2
    NORMAL = 1.5
    RELAXED = 1.75


@dataclass
class Spacing:
    """Spacing scale (base 8px)."""
    
    XS = 4
    SM = 8
    MD = 16
    LG = 24
    XL = 32
    XXL = 48
    XXXL = 64


@dataclass
class Radius:
    """Border radius scale."""
    
    SMALL = 4
    MEDIUM = 8
    LARGE = 12
    CIRCLE = 50


@dataclass
class Shadows:
    """Box shadows."""
    
    SUBTLE = "0 1px 2px rgba(0, 0, 0, 0.05)"
    LIGHT = "0 4px 6px rgba(0, 0, 0, 0.07)"
    MEDIUM = "0 10px 15px rgba(0, 0, 0, 0.10)"
    LARGE = "0 20px 25px rgba(0, 0, 0, 0.15)"


@dataclass
class Components:
    """Component-specific sizing."""
    
    # Button
    BUTTON_HEIGHT = 40
    BUTTON_PADDING_H = 24
    BUTTON_PADDING_V = 12
    BUTTON_RADIUS = Radius.MEDIUM
    
    # Input
    INPUT_HEIGHT = 40
    INPUT_PADDING_H = 12
    INPUT_PADDING_V = 10
    INPUT_RADIUS = Radius.SMALL
    
    # Card
    CARD_PADDING = Spacing.LG
    CARD_RADIUS = Radius.MEDIUM
    CARD_SHADOW = Shadows.LIGHT
    
    # Dialog
    DIALOG_MIN_WIDTH = 400
    DIALOG_RADIUS = Radius.LARGE
    DIALOG_SHADOW = Shadows.LARGE
    
    # Sidebar
    SIDEBAR_WIDTH = 240
    SIDEBAR_COLLAPSED_WIDTH = 60
    
    # Table
    TABLE_ROW_HEIGHT = 44
    TABLE_HEADER_HEIGHT = 48


class Theme:
    """Main theme class providing access to all design tokens."""
    
    colors = Colors()
    typography = Typography()
    spacing = Spacing()
    radius = Radius()
    shadows = Shadows()
    components = Components()
    
    @classmethod
    def get_color(cls, name: str) -> str:
        """Get color by name."""
        return getattr(cls.colors, name, Colors.GRAY)
    
    @classmethod
    def get_font_size(cls, name: str) -> int:
        """Get font size by name."""
        return getattr(cls.typography, name, Typography.BODY)


# Convenience singletons
colors = Colors()
typography = Typography()
spacing = Spacing()
radius = Radius()
shadows = Shadows()
components = Components()
theme = Theme()
