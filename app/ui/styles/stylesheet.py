"""
Application QSS stylesheet.

Provides professional Qt stylesheet based on theme design system.
"""

from app.ui.styles.theme import theme


def get_stylesheet() -> str:
    """
    Get complete application stylesheet.
    
    Returns:
        QSS stylesheet string
    """
    return f"""
/* ===== GLOBAL STYLES ===== */

* {{
    margin: 0px;
    padding: 0px;
    border: none;
    outline: none;
}}

QMainWindow {{
    background-color: {theme.colors.NAVY_DEEP};
    color: {theme.colors.TEXT_PRIMARY};
    font-family: {theme.typography.FAMILY};
    font-size: {theme.typography.BODY}px;
}}

QWidget {{
    background-color: transparent;
    color: {theme.colors.TEXT_PRIMARY};
    font-family: {theme.typography.FAMILY};
    font-size: {theme.typography.BODY}px;
}}

/* ===== BUTTONS ===== */

QPushButton {{
    background-color: {theme.colors.TEAL};
    color: {theme.colors.WHITE};
    border: none;
    border-radius: {theme.components.BUTTON_RADIUS}px;
    padding: {theme.components.BUTTON_PADDING_V}px {theme.components.BUTTON_PADDING_H}px;
    font-weight: {theme.typography.WEIGHT_SEMIBOLD};
    min-height: {theme.components.BUTTON_HEIGHT}px;
}}

QPushButton:hover {{
    background-color: {theme.colors.TEAL_LIGHT};
}}

QPushButton:pressed {{
    background-color: {theme.colors.TEAL_DARK};
}}

QPushButton:disabled {{
    background-color: {theme.colors.LIGHT_GRAY};
    color: {theme.colors.TEXT_DISABLED};
}}

QPushButton#secondary {{
    background-color: {theme.colors.SLATE};
}}

QPushButton#secondary:hover {{
    background-color: {theme.colors.CHARCOAL};
}}

QPushButton#danger {{
    background-color: {theme.colors.ERROR};
}}

QPushButton#danger:hover {{
    background-color: #DC2626;
}}

QPushButton#ghost {{
    background-color: transparent;
    color: {theme.colors.TEAL};
    border: 1px solid {theme.colors.TEAL};
}}

QPushButton#ghost:hover {{
    background-color: rgba(0, 168, 168, 0.1);
}}

/* ===== LINE EDITS ===== */

QLineEdit {{
    background-color: {theme.colors.WHITE};
    color: {theme.colors.TEXT_PRIMARY};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.INPUT_RADIUS}px;
    padding: {theme.components.INPUT_PADDING_V}px {theme.components.INPUT_PADDING_H}px;
    min-height: {theme.components.INPUT_HEIGHT}px;
    font-size: {theme.typography.BODY}px;
}}

QLineEdit:focus {{
    border: 2px solid {theme.colors.TEAL};
    padding: {theme.components.INPUT_PADDING_V - 1}px {theme.components.INPUT_PADDING_H - 1}px;
}}

QLineEdit::placeholder {{
    color: {theme.colors.TEXT_SECONDARY};
}}

/* ===== COMBO BOXES ===== */

QComboBox {{
    background-color: {theme.colors.WHITE};
    color: {theme.colors.TEXT_PRIMARY};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.INPUT_RADIUS}px;
    padding: {theme.components.INPUT_PADDING_V}px {theme.components.INPUT_PADDING_H}px;
    min-height: {theme.components.INPUT_HEIGHT}px;
}}

QComboBox:focus {{
    border: 2px solid {theme.colors.TEAL};
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox::down-arrow {{
    image: none;
}}

QComboBox QAbstractItemView {{
    background-color: {theme.colors.WHITE};
    color: {theme.colors.TEXT_PRIMARY};
    selection-background-color: {theme.colors.TEAL};
    selection-color: {theme.colors.WHITE};
}}

/* ===== TEXT EDITS ===== */

QTextEdit {{
    background-color: {theme.colors.WHITE};
    color: {theme.colors.TEXT_PRIMARY};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.INPUT_RADIUS}px;
    padding: {theme.components.INPUT_PADDING_V}px {theme.components.INPUT_PADDING_H}px;
    font-size: {theme.typography.BODY}px;
}}

QTextEdit:focus {{
    border: 2px solid {theme.colors.TEAL};
}}

/* ===== LABELS ===== */

QLabel {{
    color: {theme.colors.TEXT_PRIMARY};
    font-size: {theme.typography.BODY}px;
}}

QLabel#heading1 {{
    font-size: {theme.typography.H1}px;
    font-weight: {theme.typography.WEIGHT_BOLD};
}}

QLabel#heading2 {{
    font-size: {theme.typography.H2}px;
    font-weight: {theme.typography.WEIGHT_SEMIBOLD};
}}

QLabel#heading3 {{
    font-size: {theme.typography.H3}px;
    font-weight: {theme.typography.WEIGHT_SEMIBOLD};
}}

QLabel#secondary {{
    color: {theme.colors.TEXT_SECONDARY};
}}

/* ===== CHECKBOXES ===== */

QCheckBox {{
    color: {theme.colors.TEXT_PRIMARY};
    spacing: {theme.spacing.SM}px;
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: {theme.radius.SMALL}px;
}}

QCheckBox::indicator:unchecked {{
    border: 1px solid {theme.colors.TEAL};
    background-color: transparent;
}}

QCheckBox::indicator:checked {{
    border: 1px solid {theme.colors.TEAL};
    background-color: {theme.colors.TEAL};
}}

QCheckBox::indicator:hover {{
    border: 1px solid {theme.colors.TEAL_LIGHT};
}}

/* ===== RADIO BUTTONS ===== */

QRadioButton {{
    color: {theme.colors.TEXT_PRIMARY};
    spacing: {theme.spacing.SM}px;
}}

QRadioButton::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 9px;
}}

QRadioButton::indicator:unchecked {{
    border: 1px solid {theme.colors.TEAL};
    background-color: transparent;
}}

QRadioButton::indicator:checked {{
    border: 1px solid {theme.colors.TEAL};
    background-color: {theme.colors.TEAL};
}}

/* ===== TABLES ===== */

QTableWidget {{
    background-color: {theme.colors.WHITE};
    alternate-background-color: {theme.colors.OFF_WHITE};
    gridline-color: {theme.colors.LIGHT_GRAY};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.CARD_RADIUS}px;
}}

QTableWidget::item {{
    padding: {theme.spacing.SM}px;
    border: none;
}}

QTableWidget::item:selected {{
    background-color: {theme.colors.TEAL};
    color: {theme.colors.WHITE};
}}

QHeaderView::section {{
    background-color: {theme.colors.SLATE};
    color: {theme.colors.WHITE};
    padding: {theme.spacing.SM}px;
    border: none;
    font-weight: {theme.typography.WEIGHT_SEMIBOLD};
}}

/* ===== SCROLL BARS ===== */

QScrollBar:vertical {{
    background-color: {theme.colors.OFF_WHITE};
    width: 12px;
    border-radius: 6px;
}}

QScrollBar::handle:vertical {{
    background-color: {theme.colors.GRAY};
    border-radius: 6px;
    min-height: 20px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {theme.colors.DARK_GRAY};
}}

QScrollBar:horizontal {{
    background-color: {theme.colors.OFF_WHITE};
    height: 12px;
    border-radius: 6px;
}}

QScrollBar::handle:horizontal {{
    background-color: {theme.colors.GRAY};
    border-radius: 6px;
    min-width: 20px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {theme.colors.DARK_GRAY};
}}

QScrollBar::add-line, QScrollBar::sub-line {{
    border: none;
    background: none;
}}

/* ===== PROGRESS BAR ===== */

QProgressBar {{
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.INPUT_RADIUS}px;
    background-color: {theme.colors.OFF_WHITE};
    text-align: center;
    color: {theme.colors.TEXT_PRIMARY};
    min-height: 24px;
}}

QProgressBar::chunk {{
    background-color: {theme.colors.TEAL};
    border-radius: {theme.components.INPUT_RADIUS}px;
}}

/* ===== DIALOGS ===== */

QDialog {{
    background-color: {theme.colors.WHITE};
    color: {theme.colors.TEXT_PRIMARY};
}}

QFileDialog {{
    background-color: {theme.colors.WHITE};
    alternate-background-color: {theme.colors.OFF_WHITE};
}}

/* ===== MENU BAR ===== */

QMenuBar {{
    background-color: {theme.colors.SLATE};
    color: {theme.colors.WHITE};
    border-bottom: 1px solid {theme.colors.NAVY_DEEP};
}}

QMenuBar::item:selected {{
    background-color: {theme.colors.TEAL};
}}

/* ===== MENUS ===== */

QMenu {{
    background-color: {theme.colors.WHITE};
    color: {theme.colors.TEXT_PRIMARY};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.CARD_RADIUS}px;
}}

QMenu::item:selected {{
    background-color: {theme.colors.TEAL};
    color: {theme.colors.WHITE};
}}

QMenu::item:disabled {{
    color: {theme.colors.TEXT_DISABLED};
}}

QMenu::separator {{
    height: 1px;
    background-color: {theme.colors.LIGHT_GRAY};
    margin: {theme.spacing.XS}px 0px;
}}

/* ===== TABS ===== */

QTabBar::tab {{
    background-color: {theme.colors.OFF_WHITE};
    color: {theme.colors.TEXT_PRIMARY};
    padding: {theme.spacing.SM}px {theme.spacing.MD}px;
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-bottom: none;
    border-top-left-radius: {theme.components.CARD_RADIUS}px;
    border-top-right-radius: {theme.components.CARD_RADIUS}px;
    margin-right: {theme.spacing.XS}px;
}}

QTabBar::tab:selected {{
    background-color: {theme.colors.WHITE};
    border-bottom: 2px solid {theme.colors.TEAL};
}}

QTabBar::tab:hover {{
    background-color: {theme.colors.WHITE};
}}

QTabWidget::pane {{
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-top: none;
}}

/* ===== SPIN BOX ===== */

QSpinBox, QDoubleSpinBox {{
    background-color: {theme.colors.WHITE};
    color: {theme.colors.TEXT_PRIMARY};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.INPUT_RADIUS}px;
    padding: {theme.components.INPUT_PADDING_V}px {theme.components.INPUT_PADDING_H}px;
}}

QSpinBox::up-button, QDoubleSpinBox::up-button {{
    background-color: {theme.colors.OFF_WHITE};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    width: 20px;
}}

QSpinBox::down-button, QDoubleSpinBox::down-button {{
    background-color: {theme.colors.OFF_WHITE};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    width: 20px;
}}

/* ===== STATUS BAR ===== */

QStatusBar {{
    background-color: {theme.colors.SLATE};
    color: {theme.colors.WHITE};
    border-top: 1px solid {theme.colors.NAVY_DEEP};
    padding: {theme.spacing.XS}px {theme.spacing.SM}px;
}}

/* ===== SPLITTER ===== */

QSplitter::handle {{
    background-color: {theme.colors.LIGHT_GRAY};
}}

QSplitter::handle:hover {{
    background-color: {theme.colors.TEAL};
}}

/* ===== CUSTOM CLASSES ===== */

#mainContent {{
    background-color: {theme.colors.WHITE};
}}

#sidebar {{
    background-color: {theme.colors.NAVY_DEEP};
}}

#topBar {{
    background-color: {theme.colors.SLATE};
    border-bottom: 1px solid {theme.colors.NAVY_DEEP};
}}

#card {{
    background-color: {theme.colors.WHITE};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.CARD_RADIUS}px;
}}

#successBadge {{
    background-color: {theme.colors.SUCCESS};
    color: {theme.colors.WHITE};
    border-radius: {theme.radius.CIRCLE}px;
}}

#warningBadge {{
    background-color: {theme.colors.WARNING};
    color: {theme.colors.WHITE};
    border-radius: {theme.radius.CIRCLE}px;
}}

#errorBadge {{
    background-color: {theme.colors.ERROR};
    color: {theme.colors.WHITE};
    border-radius: {theme.radius.CIRCLE}px;
}}

#infoBadge {{
    background-color: {theme.colors.INFO};
    color: {theme.colors.WHITE};
    border-radius: {theme.radius.CIRCLE}px;
}}
"""


def get_dark_stylesheet() -> str:
    """
    Get alternative dark stylesheet (for future use).
    
    Returns:
        QSS stylesheet string
    """
    # For now, return same as default
    # Can be extended for night mode in future
    return get_stylesheet()
