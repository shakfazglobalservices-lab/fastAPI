"""
Application QSS stylesheet.

Provides the Qt stylesheet based on the theme design system.

Rule order matters in QSS (later rules win on equal specificity), so every widget
type is defined once here, in a single place, from general to specific:

    1. Global reset and base widgets
    2. Inputs (line edit, combo, spin, date)
    3. Containers (group box, tabs, dialogs, menus, scroll bars)
    4. Tables
    5. Buttons (base + variants)
    6. App shell (sidebar, navigation, top bar)
    7. Shared page components (cards, KPI cards, badges, row buttons)
"""

import tempfile
import re
from pathlib import Path

from app.ui.styles.theme import theme


def compact_stylesheet(qss: str, factor: float = 0.86) -> str:
    """Reduce hard-coded QSS dimensions for smaller laptop displays."""
    factor = max(0.78, min(1.0, float(factor)))

    def scale(match: re.Match[str]) -> str:
        value = float(match.group(1))
        return f"{max(1, round(value * factor))}px"

    return re.sub(r"(?i)(?<![A-Za-z-])(-?\d+(?:\.\d+)?)px", scale, qss)


def combo_arrow_path() -> str:
    """Return the path of the drop-down chevron PNG, creating it once.

    Returns an empty string if no QApplication exists yet (pixmaps cannot be
    created before that); the stylesheet then simply omits the arrow image.
    """
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen, QPixmap, QPolygonF

    path = Path(tempfile.gettempdir()) / "shakfaz_combo_arrow.png"
    if path.exists():
        return path.as_posix()
    if QGuiApplication.instance() is None:
        return ""
    pixmap = QPixmap(28, 28)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor("#43557A"), 3)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline(QPolygonF([QPointF(7, 10), QPointF(14, 18), QPointF(21, 10)]))
    painter.end()
    pixmap.save(str(path), "PNG")
    return path.as_posix()


def get_stylesheet() -> str:
    """
    Get complete application stylesheet.

    Returns:
        QSS stylesheet string
    """
    arrow = combo_arrow_path()
    arrow_rule = f"image: url({arrow});" if arrow else "image: none;"

    return f"""
/* =====================================================================
   1. GLOBAL RESET AND BASE WIDGETS
   ===================================================================== */

* {{
    margin: 0px;
    padding: 0px;
    border: none;
    outline: none;
}}

QMainWindow {{
    background-color: #EEF2FF;
    color: {theme.colors.TEXT_PRIMARY};
    font-family: {theme.typography.FAMILY};
    font-size: {theme.typography.BODY}px;
}}

QMainWindow > QWidget {{
    background-color: #EEF2FF;
}}

QWidget {{
    background-color: transparent;
    color: {theme.colors.TEXT_PRIMARY};
    font-family: {theme.typography.FAMILY};
    font-size: {theme.typography.BODY}px;
}}

QWidget#modulePage {{
    background-color: transparent;
}}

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

QCheckBox {{
    color: {theme.colors.TEXT_PRIMARY};
    spacing: {theme.spacing.SM}px;
}}

QCheckBox::indicator {{
    width: 20px;
    height: 20px;
    border-radius: {theme.radius.SMALL}px;
}}

QCheckBox::indicator:unchecked {{
    border: 1px solid #9FB3D9;
    background-color: #FFFFFF;
}}

QCheckBox::indicator:checked {{
    border: 1px solid #2563EB;
    background-color: #2563EB;
}}

QCheckBox::indicator:hover {{
    border: 1px solid #2563EB;
}}

QRadioButton {{
    color: {theme.colors.TEXT_PRIMARY};
    spacing: {theme.spacing.SM}px;
}}

QRadioButton::indicator {{
    width: 20px;
    height: 20px;
    border-radius: 10px;
}}

QRadioButton::indicator:unchecked {{
    border: 1px solid #9FB3D9;
    background-color: #FFFFFF;
}}

QRadioButton::indicator:checked {{
    border: 1px solid #2563EB;
    background-color: #2563EB;
}}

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

QProgressDialog {{
    background-color: #FFFFFF;
}}

QSplitter::handle {{
    background-color: {theme.colors.LIGHT_GRAY};
}}

QSplitter::handle:hover {{
    background-color: {theme.colors.TEAL};
}}

QStatusBar {{
    background-color: {theme.colors.SLATE};
    color: {theme.colors.WHITE};
    border-top: 1px solid {theme.colors.NAVY_DEEP};
    padding: {theme.spacing.XS}px {theme.spacing.SM}px;
}}

/* =====================================================================
   2. INPUTS
   ===================================================================== */

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QDateTimeEdit, QTimeEdit {{
    min-height: 42px;
    background-color: #FFFFFF;
    color: {theme.colors.TEXT_PRIMARY};
    border: 1px solid #D7E0ED;
    border-radius: 10px;
    padding: 0px 12px;
    font-size: {theme.typography.BODY}px;
}}

QLineEdit:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover,
QDateEdit:hover, QDateTimeEdit:hover, QTimeEdit:hover {{
    border: 1px solid #9FB3D9;
}}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QDateEdit:focus, QDateTimeEdit:focus, QTimeEdit:focus {{
    border: 2px solid #2563EB;
}}

QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled,
QDateEdit:disabled, QDateTimeEdit:disabled, QTimeEdit:disabled {{
    background-color: #F3F6FB;
    color: {theme.colors.TEXT_DISABLED};
}}

QTextEdit {{
    background-color: #FFFFFF;
    color: {theme.colors.TEXT_PRIMARY};
    border: 1px solid #D7E0ED;
    border-radius: 10px;
    padding: {theme.components.INPUT_PADDING_V}px {theme.components.INPUT_PADDING_H}px;
    font-size: {theme.typography.BODY}px;
}}

QTextEdit:focus {{
    border: 2px solid #2563EB;
}}

/* Drop-down arrow for combo boxes and date pickers */

QComboBox::drop-down, QDateEdit::drop-down, QDateTimeEdit::drop-down {{
    border: none;
    width: 34px;
}}

QComboBox::down-arrow, QDateEdit::down-arrow, QDateTimeEdit::down-arrow {{
    {arrow_rule}
    width: 14px;
    height: 14px;
    margin-right: 10px;
}}

QComboBox QAbstractItemView {{
    background-color: #FFFFFF;
    color: {theme.colors.TEXT_PRIMARY};
    border: 1px solid #DCE4F3;
    selection-background-color: #DCE9FF;
    selection-color: #0B1534;
    outline: none;
}}

QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    background-color: {theme.colors.OFF_WHITE};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    width: 20px;
}}

/* =====================================================================
   3. CONTAINERS: GROUP BOX, TABS, DIALOGS, MENUS, SCROLL
   ===================================================================== */

QDialog {{
    background-color: #EEF2FF;
    color: {theme.colors.TEXT_PRIMARY};
}}

QFileDialog {{
    background-color: {theme.colors.WHITE};
    alternate-background-color: {theme.colors.OFF_WHITE};
}}

QGroupBox {{
    background-color: #FFFFFF;
    border: 1px solid #DDE5EF;
    border-radius: 16px;
    margin-top: 14px;
    padding: 18px 12px 12px 12px;
    font-weight: 700;
    color: #172B4D;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    left: 16px;
    padding: 0 8px;
    background-color: #EEF2FF;
}}

QTabWidget::pane {{
    background-color: #FFFFFF;
    border: 1px solid #DDE5EF;
    border-radius: 14px;
    top: -1px;
}}

QTabBar::tab {{
    background-color: #E7ECF8;
    color: #536887;
    border: none;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    padding: 11px 18px;
    margin-right: 4px;
    font-weight: 600;
}}

QTabBar::tab:selected {{
    background-color: #FFFFFF;
    color: #12307D;
    border-bottom: 3px solid #1E8BFF;
}}

QTabBar::tab:hover:!selected {{
    background-color: #F1F5FB;
}}

QScrollArea {{
    background-color: transparent;
    border: none;
}}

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

QMenuBar {{
    background-color: {theme.colors.SLATE};
    color: {theme.colors.WHITE};
    border-bottom: 1px solid {theme.colors.NAVY_DEEP};
}}

QMenuBar::item:selected {{
    background-color: {theme.colors.TEAL};
}}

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

/* =====================================================================
   4. TABLES  (light look; tables with their own object-name rules,
      such as #historyTable, override these because they are more specific)
   ===================================================================== */

QTableWidget {{
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFE;
    border: 1px solid #E1E8F5;
    border-radius: 14px;
    gridline-color: transparent;
    selection-background-color: #DCE9FF;
    selection-color: #0B1534;
}}

QTableWidget::item {{
    padding: 0px 12px;
    border-bottom: 1px solid #EDF1F8;
}}

QTableWidget::item:selected {{
    background-color: #DCE9FF;
    color: #0B1534;
}}

QHeaderView::section {{
    background-color: #F1F5FB;
    color: #43557A;
    border: none;
    border-bottom: 1px solid #DCE4F3;
    padding: 0px 15px;
    min-height: 42px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.5px;
}}

/* =====================================================================
   5. BUTTONS
   ===================================================================== */

QPushButton {{
    background-color: {theme.colors.TEAL};
    color: {theme.colors.WHITE};
    border: none;
    border-radius: 12px;
    padding: 0px 18px;
    min-height: 42px;
    font-weight: {theme.typography.WEIGHT_SEMIBOLD};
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
    background-color: #122C73;
    color: #FFFFFF;
}}

QPushButton#secondary:hover {{
    background-color: #1E8BFF;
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

QPushButton#navyButton {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #12307D, stop:1 #081C55);
    color: #FFFFFF;
    border: none;
    border-radius: 14px;
    padding: 0px 22px;
    min-height: 0px;
    font-size: 15px;
    font-weight: 600;
}}

QPushButton#navyButton:hover {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #1A3E99, stop:1 #0C2670);
}}

QPushButton#navyButton:pressed {{
    background-color: #061440;
}}

QPushButton#navyButton:disabled {{
    background-color: #9AA7C7;
    color: #E8ECF7;
}}

QPushButton#greenButton {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #17D1A6, stop:1 #0BA783);
    color: #FFFFFF;
    border: none;
    border-radius: 14px;
    padding: 0px 22px;
    min-height: 0px;
    font-size: 15px;
    font-weight: 600;
}}

QPushButton#greenButton:hover {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #2BE0B6, stop:1 #10B993);
}}

QPushButton#greenButton:pressed {{
    background-color: #08906F;
}}

/* Compact buttons used inside table rows */

QPushButton#rowBtn, QPushButton#rowBtnDanger {{
    min-height: 36px;
    border-radius: 10px;
    padding: 0px 14px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#rowBtn {{
    background-color: #FFFFFF;
    color: #1F2A44;
    border: 1px solid #CBD6EA;
}}

QPushButton#rowBtn:hover {{
    background-color: #F1F5FB;
    border: 1px solid #9FB3D9;
}}

QPushButton#rowBtnDanger {{
    background-color: #FFF1F2;
    color: #BE123C;
    border: 1px solid #FECDD3;
}}

QPushButton#rowBtnDanger:hover {{
    background-color: #FFE4E6;
}}

/* =====================================================================
   6. APP SHELL: SIDEBAR, NAVIGATION, TOP BAR
   ===================================================================== */

#mainContent {{
    background-color: #EEF2FF;
}}

#sidebar {{
    background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #030D2E, stop:0.55 #051A5C, stop:1 #0A3AB0);
}}

#topBar {{
    background-color: transparent;
    border: none;
}}

QPushButton#navButton {{
    background-color: transparent;
    color: #E6ECFF;
    border: none;
    border-radius: 14px;
    text-align: left;
    padding: 0px 16px;
    min-height: 50px;
    font-size: 16px;
    font-weight: 500;
}}

QPushButton#navButton:hover {{
    background-color: rgba(255, 255, 255, 0.09);
}}

QPushButton#navButton[sub="true"] {{
    padding-left: 40px;
    min-height: 42px;
    font-size: 14px;
}}

QPushButton#navButton[active="true"],
QPushButton#navButton[active="true"]:hover {{
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #1E8BFF, stop:1 #0A66F2);
    color: #FFFFFF;
    font-weight: 600;
}}

/* =====================================================================
   7. SHARED PAGE COMPONENTS
   ===================================================================== */

#card {{
    background-color: {theme.colors.WHITE};
    border: 1px solid {theme.colors.LIGHT_GRAY};
    border-radius: {theme.components.CARD_RADIUS}px;
}}

QFrame#statCard {{
    background-color: #FFFFFF;
    border: 1px solid #E1E8F5;
    border-radius: 18px;
}}

QLabel#statCaption {{
    font-size: 12px;
    font-weight: 700;
    color: #6B7A99;
    letter-spacing: 0.6px;
}}

QLabel#statValue {{
    font-size: 24px;
    font-weight: 800;
    color: #0B1534;
}}

QLabel#statDetail {{
    font-size: 13px;
    color: #6B7A99;
}}

QLabel#panelTitle {{
    font-size: 16px;
    font-weight: 700;
    color: #0B1534;
}}

QLabel#pageInfo {{
    font-size: 14px;
    font-weight: 600;
    color: #43557A;
}}

QLabel#emptyState {{
    font-size: 14px;
    color: #6B7A99;
    padding: 18px;
}}

QLineEdit#searchInput {{
    min-height: 44px;
    font-size: 15px;
    color: #0B1534;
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
