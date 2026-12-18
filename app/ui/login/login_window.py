"""
Login window for Shakfaz Store.

Provides user authentication interface with username/password fields,
error handling, loading state, and session management.
"""

import math
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QPushButton, QGraphicsDropShadowEffect, QLineEdit,
)
from PySide6.QtCore import Qt, Signal, QEvent, QPointF, QRectF, QSize
from PySide6.QtGui import (
    QPixmap, QIcon, QPainter, QPainterPath, QColor, QLinearGradient,
    QRadialGradient, QBrush, QPen, QFont,
)

from app.core.logger import get_logger
from app.core.exceptions import AuthenticationError, DatabaseError
from app.database.connection import get_session
from app.services.auth_service import AuthService
from app.services.session_service import SessionService
from app.ui.styles.stylesheet import get_stylesheet
from app.ui.styles.icons import StandardIcons
from app.ui.components.inputs import ValidatedLineEdit
from app.ui.components.buttons import LoadingButton
from app.ui.components.labels import ErrorLabel
from app.ui.components.cards import draw_glyph, add_soft_shadow

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

_EXTRA_GLYPHS = {"lock", "eye", "eye_off", "login", "trash", "shield"}


def _find_asset(*names: str) -> Optional[Path]:
    """Locate the first existing file among ``names`` in the nearest ``assets`` folder."""
    for parent in Path(__file__).resolve().parents:
        folder = parent / "assets"
        if folder.is_dir():
            for name in names:
                if (folder / name).exists():
                    return folder / name
    return None


def _paint_glyph(p: QPainter, name: str, x: float, y: float, size: float, color) -> None:
    """Paint a glyph; login-specific icons are drawn here, the rest by cards.draw_glyph."""
    if name not in _EXTRA_GLYPHS:
        draw_glyph(p, name, x, y, size, color)
        return
    p.save()
    p.translate(x, y)
    scale = size / 24.0
    p.scale(scale, scale)
    col = QColor(color)
    pen = QPen(col, 2.0)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)

    def stroke(width: float = 2.0) -> None:
        pen.setWidthF(width)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)

    def fill() -> None:
        p.setPen(Qt.NoPen)
        p.setBrush(col)

    if name == "lock":
        fill()
        p.drawRoundedRect(QRectF(5, 10.5, 14, 10.5), 2.6, 2.6)
        stroke(2.3)
        p.drawArc(QRectF(8, 3.2, 8, 9.6), 0, 180 * 16)
        p.drawLine(QPointF(8, 8), QPointF(8, 11))
        p.drawLine(QPointF(16, 8), QPointF(16, 11))
    elif name in ("eye", "eye_off"):
        stroke(1.9)
        almond = QPainterPath()
        almond.moveTo(2, 12)
        almond.cubicTo(6, 5, 18, 5, 22, 12)
        almond.cubicTo(18, 19, 6, 19, 2, 12)
        p.drawPath(almond)
        fill()
        p.drawEllipse(QPointF(12, 12), 3, 3)
        if name == "eye_off":
            stroke(2.4)
            p.drawLine(QPointF(4, 3.5), QPointF(20, 20.5))
    elif name == "login":
        stroke(2.3)
        bracket = QPainterPath()
        bracket.moveTo(14, 4)
        bracket.lineTo(19, 4)
        bracket.lineTo(19, 20)
        bracket.lineTo(14, 20)
        p.drawPath(bracket)
        p.drawLine(QPointF(3.5, 12), QPointF(14.5, 12))
        head = QPainterPath()
        head.moveTo(10.5, 8)
        head.lineTo(14.5, 12)
        head.lineTo(10.5, 16)
        p.drawPath(head)
    elif name == "trash":
        fill()
        body = QPainterPath()
        body.moveTo(6, 8.5)
        body.lineTo(7.2, 20)
        body.lineTo(16.8, 20)
        body.lineTo(18, 8.5)
        body.closeSubpath()
        p.drawPath(body)
        stroke(2.2)
        p.drawLine(QPointF(4, 6), QPointF(20, 6))
        handle = QPainterPath()
        handle.moveTo(9, 5.8)
        handle.lineTo(9, 3.4)
        handle.lineTo(15, 3.4)
        handle.lineTo(15, 5.8)
        p.drawPath(handle)
    elif name == "shield":
        stroke(2.0)
        shield = QPainterPath()
        shield.moveTo(12, 2.5)
        shield.lineTo(20, 5.5)
        shield.lineTo(20, 12)
        shield.cubicTo(20, 17, 16, 20, 12, 21.8)
        shield.cubicTo(8, 20, 4, 17, 4, 12)
        shield.lineTo(4, 5.5)
        shield.closeSubpath()
        p.drawPath(shield)
        tick = QPainterPath()
        tick.moveTo(8.3, 12.2)
        tick.lineTo(11, 15)
        tick.lineTo(16, 9.2)
        p.drawPath(tick)
    p.restore()


def _glyph_pixmap(name: str, size: int, color, pad_right: int = 0, dpr: float = 2.0) -> QPixmap:
    pm = QPixmap(int((size + pad_right) * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    _paint_glyph(p, name, 0, 0, size, color)
    p.end()
    return pm


def _circle_pixmap(name: str, size: int, color_a: str, color_b: str,
                   glyph_scale: float = 0.5, dpr: float = 2.0) -> QPixmap:
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor(color_a))
    grad.setColorAt(1.0, QColor(color_b))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(grad))
    p.drawEllipse(QRectF(0, 0, size, size))
    gs = size * glyph_scale
    _paint_glyph(p, name, (size - gs) / 2, (size - gs) / 2, gs, QColor("#FFFFFF"))
    p.end()
    return pm


def _crest_pixmap(size: int, dpr: float = 2.0) -> QPixmap:
    """Gold-ringed navy crest with the S&S monogram (used when no logo asset is available)."""
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c = size / 2.0
    ring = QLinearGradient(0, 0, size, size)
    ring.setColorAt(0.0, QColor("#FFE27A"))
    ring.setColorAt(0.5, QColor("#D4A017"))
    ring.setColorAt(1.0, QColor("#8A5A00"))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(ring))
    p.drawEllipse(QPointF(c, c), c, c)
    core = QRadialGradient(c, c * 0.85, c * 0.95)
    core.setColorAt(0.0, QColor("#1B4AB0"))
    core.setColorAt(1.0, QColor("#04123F"))
    p.setBrush(QBrush(core))
    p.drawEllipse(QPointF(c, c), c * 0.88, c * 0.88)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#E8B923"), 1.4))
    p.drawEllipse(QPointF(c, c), c * 0.78, c * 0.78)
    font = QFont("Georgia")
    font.setItalic(True)
    font.setBold(True)
    font.setPixelSize(int(size * 0.34))
    p.setFont(font)
    p.setPen(QColor("#F6C443"))
    p.drawText(QRectF(0, 0, size, size), Qt.AlignCenter, "S&S")
    p.end()
    return pm


# ---------------------------------------------------------------------------
# Custom widgets
# ---------------------------------------------------------------------------

class LoginBackdrop(QWidget):
    """Blurred store-shelf photo under a deep-blue overlay with gold/blue waves."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        # Use only the clean supermarket banner as the photographic layer.
        # The supplied composite login mock-up is intentionally not used here,
        # because it already contains a logo, labels, and form controls that
        # would duplicate the live widgets rendered by this window.
        path = _find_asset("dashboard_banner.png")
        self._src = QPixmap(str(path)) if path else None
        self._direct_background = False
        self._cover: Optional[QPixmap] = None
        self._blurred: Optional[QPixmap] = None
        self._key = (0, 0)

    def _rebuild(self) -> None:
        w, h = self.width(), self.height()
        if (w, h) == self._key or w <= 0 or h <= 0:
            return
        self._key = (w, h)
        if self._src is None or self._src.isNull():
            self._blurred = None
            return
        cover = self._src.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        cover = cover.copy((cover.width() - w) // 2, (cover.height() - h) // 2, w, h)
        self._cover = None
        small = cover.scaled(max(8, w // 14), max(8, h // 14), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self._blurred = small.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

    def paintEvent(self, event) -> None:
        self._rebuild()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        base = QLinearGradient(0, 0, w, h)
        base.setColorAt(0.0, QColor("#020E3A"))
        base.setColorAt(0.55, QColor("#06236F"))
        base.setColorAt(1.0, QColor("#0A2E86"))
        p.fillRect(self.rect(), QBrush(base))

        if self._cover is not None:
            # The supplied login artwork provides the complete visual backdrop;
            # the live Qt controls remain layered above it for real interaction.
            p.setOpacity(0.86)
            p.drawPixmap(0, 0, self._cover)
            p.setOpacity(1.0)
        elif self._blurred is not None:
            p.setOpacity(0.55)
            p.drawPixmap(0, 0, self._blurred)
            p.setOpacity(1.0)
        else:
            # Soft bokeh "shelves" when no photo asset exists.
            p.setPen(Qt.NoPen)
            for i in range(26):
                cx = w * ((i * 0.137) % 1.0)
                cy = h * (0.12 + ((i * 0.291) % 0.7))
                r = 26 + (i * 17) % 46
                col = QColor(70, 130, 255, 26 + (i * 7) % 30)
                p.setBrush(col)
                p.drawEllipse(QPointF(cx, cy), r, r)

        overlay = QLinearGradient(0, 0, w, 0)
        overlay.setColorAt(0.0, QColor(2, 14, 60, 215))
        overlay.setColorAt(0.6, QColor(5, 28, 105, 150))
        overlay.setColorAt(1.0, QColor(8, 40, 140, 110))
        p.fillRect(self.rect(), QBrush(overlay))

        # Bottom blue wave
        wave = QPainterPath()
        wave.moveTo(0, h * 0.90)
        wave.cubicTo(w * 0.25, h * 1.0, w * 0.50, h * 0.93, w * 0.78, h * 0.97)
        wave.lineTo(w, h * 0.95)
        wave.lineTo(w, h)
        wave.lineTo(0, h)
        wave.closeSubpath()
        wg = QLinearGradient(0, 0, w, 0)
        wg.setColorAt(0.0, QColor(10, 60, 190, 200))
        wg.setColorAt(1.0, QColor(30, 100, 255, 150))
        p.fillPath(wave, QBrush(wg))

        # Gold crescent swoosh
        gold = QPainterPath()
        gold.moveTo(0, h * 0.82)
        gold.cubicTo(w * 0.14, h * 0.97, w * 0.30, h * 0.955, w * 0.56, h * 0.915)
        gold.cubicTo(w * 0.30, h * 0.92, w * 0.14, h * 0.935, 0, h * 0.865)
        gold.closeSubpath()
        gg = QLinearGradient(0, 0, w * 0.56, 0)
        gg.setColorAt(0.0, QColor("#8A5A00"))
        gg.setColorAt(0.35, QColor("#FFD24A"))
        gg.setColorAt(1.0, QColor(255, 240, 170, 40))
        p.fillPath(gold, QBrush(gg))
        p.end()


class LoginCard(QFrame):
    """White rounded card with gold/blue corner swooshes and a soft blue glow."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(60)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(30, 100, 255, 110))
        self.setGraphicsEffect(shadow)

    @staticmethod
    def _corner(p: QPainter, w: float, h: float, reach_x: float, reach_y: float) -> None:
        gold = QPainterPath()
        gold.moveTo(w - reach_x, 0)
        gold.lineTo(w, 0)
        gold.lineTo(w, reach_y)
        gold.cubicTo(w - reach_x * 0.10, reach_y * 0.40, w - reach_x * 0.40, reach_y * 0.10, w - reach_x, 0)
        gold.closeSubpath()
        gg = QLinearGradient(w - reach_x, 0, w, reach_y)
        gg.setColorAt(0.0, QColor(255, 235, 150, 255))
        gg.setColorAt(0.5, QColor("#F2B705"))
        gg.setColorAt(1.0, QColor("#B07A00"))
        p.fillPath(gold, QBrush(gg))

        blue = QPainterPath()
        blue.moveTo(w - reach_x * 0.55, 0)
        blue.lineTo(w, 0)
        blue.lineTo(w, reach_y * 0.62)
        blue.cubicTo(w - reach_x * 0.06, reach_y * 0.26, w - reach_x * 0.22, reach_y * 0.06, w - reach_x * 0.55, 0)
        blue.closeSubpath()
        bg = QLinearGradient(w - reach_x * 0.55, 0, w, reach_y * 0.6)
        bg.setColorAt(0.0, QColor(120, 175, 255, 140))
        bg.setColorAt(1.0, QColor("#0B3BC4"))
        p.fillPath(blue, QBrush(bg))

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = float(self.width()), float(self.height())
        path = QPainterPath()
        path.addRoundedRect(QRectF(1, 1, w - 2, h - 2), 32, 32)
        face = QLinearGradient(0, 0, w, h)
        face.setColorAt(0.0, QColor("#FFFFFF"))
        face.setColorAt(0.65, QColor("#F4F8FF"))
        face.setColorAt(1.0, QColor("#E3EDFF"))
        p.fillPath(path, QBrush(face))

        p.save()
        p.setClipPath(path)
        self._corner(p, w, h, w * 0.27, h * 0.23)       # top-right
        p.translate(0, h)
        p.scale(1, -1)
        self._corner(p, w, h, w * 0.36, h * 0.17)       # bottom-right
        p.restore()

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(120, 170, 255, 170), 2))
        p.drawPath(path)
        p.end()


class IconField(QFrame):
    """Rounded input row: circular icon, the line edit and an optional trailing widget."""

    def __init__(self, glyph: str, line_edit: QWidget, trailing: Optional[QWidget] = None,
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("field")
        self.setProperty("focused", False)
        self.setFixedHeight(58)
        self.setStyleSheet("""
            QFrame#field {
                background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #FFFFFF, stop:1 #EFF4FD);
                border: 1px solid #C3D3EE;
                border-radius: 15px;
            }
            QFrame#field[focused="true"] { border: 2px solid #2D7BFF; }
        """)
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 0, 12, 0)
        row.setSpacing(14)
        icon = QLabel()
        icon.setFixedSize(38, 38)
        icon.setPixmap(_circle_pixmap(glyph, 38, "#1E57D6", "#082A8C", 0.52))
        row.addWidget(icon)
        line_edit.setStyleSheet("""
            QLineEdit {
                background-color: transparent; border: none; padding: 0px;
                font-size: 17px; color: #0B1534; min-height: 0px;
            }
        """)
        line_edit.setMinimumHeight(40)
        line_edit.installEventFilter(self)
        row.addWidget(line_edit, 1)
        if trailing is not None:
            row.addWidget(trailing)

    def eventFilter(self, obj, event) -> bool:
        if event.type() in (QEvent.FocusIn, QEvent.FocusOut):
            focused = event.type() == QEvent.FocusIn
            self.setProperty("focused", focused)
            self.style().unpolish(self)
            self.style().polish(self)
            if focused:
                glow = QGraphicsDropShadowEffect(self)
                glow.setBlurRadius(24)
                glow.setOffset(0, 0)
                glow.setColor(QColor(45, 123, 255, 150))
                self.setGraphicsEffect(glow)
            else:
                self.setGraphicsEffect(None)
        return super().eventFilter(obj, event)


# ---------------------------------------------------------------------------
# Login window
# ---------------------------------------------------------------------------

class LoginWindow(QMainWindow):
    """
    Login window for user authentication.

    Signals:
        login_success: Emitted when login is successful
        login_failed: Emitted when login fails
    """

    login_success = Signal()
    login_failed = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None):
        """
        Initialize login window.

        Args:
            parent: Parent widget
        """
        super().__init__(parent)

        self.auth_service = AuthService(get_session())
        self.setWindowTitle("Shakfaz Store - Login")
        self.setWindowIcon(StandardIcons.login())
        self.setMinimumSize(1100, 680)
        self.resize(1280, 760)
        self.setWindowState(Qt.WindowMaximized)

        # Apply stylesheet
        self.setStyleSheet(get_stylesheet())

        # Setup UI
        self._setup_ui()

        # Center on screen
        self._center_on_screen()

        logger.info("Login window initialized")

    # ------------------------------------------------------------------ UI --

    def _setup_ui(self) -> None:
        """Setup login window UI."""
        backdrop = LoginBackdrop()
        self.setCentralWidget(backdrop)

        root = QHBoxLayout(backdrop)
        root.setContentsMargins(56, 34, 44, 44)
        root.setSpacing(34)
        root.addWidget(self._build_brand_panel(), 11)
        root.addWidget(self._build_login_card(), 10)

        self.username_input.setFocus()

    def _build_brand_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Logo
        logo = QLabel()
        logo.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        logo_path = _find_asset("shakfaz_logo.png")
        logo_pixmap = QPixmap(str(logo_path)) if logo_path else QPixmap()
        if not logo_pixmap.isNull():
            logo.setPixmap(logo_pixmap.scaled(260, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            logo.setPixmap(_crest_pixmap(120))
        layout.addWidget(logo)
        layout.addSpacing(26)

        welcome = QLabel("Welcome to")
        welcome.setStyleSheet("font-size: 36px; font-weight: 700; color: #FFFFFF;")
        layout.addWidget(welcome)
        name = QLabel("Shakfaz Store")
        name.setStyleSheet("font-size: 62px; font-weight: 800; color: #FFC20E;")
        layout.addWidget(name)
        layout.addSpacing(6)
        tagline = QLabel("Your trusted partner for quality products\nand seamless shopping experience.")
        tagline.setStyleSheet("font-size: 20px; color: #FFFFFF;")
        layout.addWidget(tagline)
        layout.addStretch(1)

        features = QHBoxLayout()
        features.setSpacing(0)
        items = (
            ("cart", "Smart\nInventory"),
            ("bars", "Real-time\nSales Reports"),
            ("shield", "Secure &\nReliable"),
        )
        for index, (glyph, text) in enumerate(items):
            if index:
                divider = QFrame()
                divider.setFixedSize(1, 78)
                divider.setStyleSheet("background-color: rgba(255, 194, 14, 0.45);")
                features.addWidget(divider)
            features.addLayout(self._feature(glyph, text), 1)
        layout.addLayout(features)
        layout.addSpacing(70)
        return panel

    @staticmethod
    def _feature(glyph: str, text: str) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setSpacing(8)
        icon = QLabel()
        icon.setAlignment(Qt.AlignCenter)
        icon.setPixmap(_glyph_pixmap(glyph, 46, "#FFC933"))
        box.addWidget(icon)
        label = QLabel(text)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("font-size: 16px; font-weight: 600; color: #FFFFFF;")
        box.addWidget(label)
        return box

    @staticmethod
    def _gold_line(fade_left: bool) -> QFrame:
        line = QFrame()
        line.setFixedHeight(2)
        direction = "x1:0, x2:1" if fade_left else "x1:1, x2:0"
        line.setStyleSheet(f"""
            background-color: qlineargradient({direction}, y1:0, y2:0,
                stop:0 rgba(212, 160, 23, 0), stop:1 #D4A017);
        """)
        return line

    def _build_login_card(self) -> QWidget:
        card = LoginCard()
        card.setMaximumWidth(660)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(58, 34, 58, 26)
        layout.setSpacing(0)

        # Crest + titles
        crest = QLabel()
        crest.setAlignment(Qt.AlignCenter)
        crest.setPixmap(_crest_pixmap(92))
        layout.addWidget(crest)
        layout.addSpacing(6)

        title = QLabel("Shakfaz Store")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 44px; font-weight: 800; color: #0B2A8F;")
        layout.addWidget(title)

        login_row = QHBoxLayout()
        login_row.setSpacing(16)
        login_row.addWidget(self._gold_line(True), 1)
        subtitle = QLabel("User Login")
        subtitle.setStyleSheet("font-size: 28px; font-weight: 700; color: #0B2A8F;")
        login_row.addWidget(subtitle)
        login_row.addWidget(self._gold_line(False), 1)
        layout.addLayout(login_row)
        layout.addSpacing(24)

        # Error label (hidden by default)
        self.error_label = ErrorLabel()
        self.error_label.setVisible(False)
        self.error_label.setWordWrap(True)
        self.error_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.error_label)

        # Username
        self.username_input = ValidatedLineEdit(placeholder="Enter your username")
        layout.addWidget(IconField("user", self.username_input))
        layout.addSpacing(16)

        # Passcode (6 characters) with show/hide toggle
        self.passcode_input = ValidatedLineEdit(placeholder="Enter password (6 characters)")
        self.passcode_input.setMaxLength(6)
        self.passcode_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._eye_button = QPushButton()
        self._eye_button.setCheckable(True)
        self._eye_button.setCursor(Qt.PointingHandCursor)
        self._eye_button.setFixedSize(40, 40)
        self._eye_button.setIconSize(QSize(26, 26))
        self._eye_button.setStyleSheet("""
            QPushButton { background-color: transparent; border: none; border-radius: 20px;
                          padding: 0px; min-height: 0px; }
            QPushButton:hover { background-color: rgba(30, 87, 214, 0.10); }
        """)
        self._eye_button.clicked.connect(self._toggle_passcode_visibility)
        self._toggle_passcode_visibility(False)
        layout.addWidget(IconField("lock", self.passcode_input, self._eye_button))
        layout.addSpacing(24)

        # Buttons
        button_row = QHBoxLayout()
        button_row.setSpacing(18)

        self.login_button = LoadingButton("Login")
        self.login_button.setFixedHeight(58)
        self.login_button.setCursor(Qt.PointingHandCursor)
        self.login_button.setIcon(QIcon(_glyph_pixmap("login", 28, "#FFFFFF", pad_right=10)))
        self.login_button.setIconSize(QSize(38, 28))
        self.login_button.setStyleSheet("""
            QPushButton {
                background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1F73FF, stop:1 #0A3FC9);
                color: #FFFFFF; border: 1px solid #5AA0FF; border-radius: 15px;
                font-size: 21px; font-weight: 700; padding: 0px 24px; min-height: 58px;
            }
            QPushButton:hover {
                background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #3A86FF, stop:1 #1450DD);
            }
            QPushButton:pressed { background-color: #0A36AE; }
            QPushButton:disabled { background-color: #8FA3CC; color: #E8EEF9; border: 1px solid #A9B9DA; }
        """)
        add_soft_shadow(self.login_button, 26, 6, 120, (20, 90, 255))
        self.login_button.clicked.connect(self._on_login_clicked)
        button_row.addWidget(self.login_button, 6)

        clear_button = QPushButton("Clear")
        clear_button.setFixedHeight(58)
        clear_button.setCursor(Qt.PointingHandCursor)
        clear_button.setIcon(QIcon(_glyph_pixmap("trash", 26, "#0B2A8F", pad_right=10)))
        clear_button.setIconSize(QSize(36, 26))
        clear_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 0.85); color: #0B2A8F;
                border: 2px solid #1D5BEA; border-radius: 15px;
                font-size: 21px; font-weight: 700; padding: 0px 24px; min-height: 58px;
            }
            QPushButton:hover { background-color: #EAF1FF; }
            QPushButton:pressed { background-color: #D8E6FF; }
        """)
        clear_button.clicked.connect(self._on_clear_clicked)
        button_row.addWidget(clear_button, 5)
        layout.addLayout(button_row)

        layout.addStretch(1)
        layout.addSpacing(16)

        # Footer
        footer_row = QHBoxLayout()
        footer_row.setSpacing(14)
        line_left = QFrame()
        line_left.setFixedHeight(1)
        line_left.setStyleSheet("background-color: #CBD8EE;")
        line_right = QFrame()
        line_right.setFixedHeight(1)
        line_right.setStyleSheet("background-color: #CBD8EE;")
        footer = QLabel("Shakfaz Store. All rights reserved.")
        footer.setStyleSheet("font-size: 14px; color: #1F3A7A;")
        footer_row.addWidget(line_left, 1)
        footer_row.addWidget(footer)
        footer_row.addWidget(line_right, 1)
        layout.addLayout(footer_row)
        return card

    def _toggle_passcode_visibility(self, visible: bool = False) -> None:
        """Show or hide the typed passcode and update the eye icon."""
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        self.passcode_input.setEchoMode(mode)
        glyph = "eye" if visible else "eye_off"
        self._eye_button.setIcon(QIcon(_glyph_pixmap(glyph, 26, "#2B4A8C")))

    # ------------------------------------------------------------- Actions --

    def _on_login_clicked(self) -> None:
        """Handle login button click."""
        username = self.username_input.text().strip()
        passcode = self.passcode_input.text().strip()

        # Validate inputs
        if not username or not passcode:
            self._show_error("Please enter both username and passcode")
            return

        if len(passcode) != 6:
            self._show_error("Passcode must be exactly 6 characters")
            return

        # Disable button and show loading state
        self.login_button.set_loading(True)

        # Attempt login
        try:
            logger.info(f"Attempting login for user: {username}")

            # Login returns (user, session_token, full_name)
            user, session_token, full_name = self.auth_service.login(
                username=username,
                passcode=passcode
            )

            # Get user permissions
            permissions = self.auth_service.get_user_permissions(user.id)

            # Create auth context
            from app.services.auth_service import AuthContext
            from datetime import datetime, timedelta
            from config import settings

            auth_context = AuthContext(
                user_id=user.id,
                username=user.username,
                full_name=full_name,
                role=user.role.name if user.role else "Unknown",
                role_id=user.role_id,
                permissions=permissions,
                session_token=session_token,
                expires_at=datetime.utcnow() + timedelta(minutes=settings.session_timeout_minutes)
            )

            # Set global session context
            SessionService.set_current_context(auth_context)

            logger.info(f"Login successful for user: {username} (role: {auth_context.role})")

            # Emit success signal
            self.login_success.emit()

            # Hide loading state
            self.login_button.set_loading(False)

            # Keep the login window alive so logout can return to it.
            self.hide()

        except AuthenticationError as e:
            logger.warning(f"Authentication failed: {str(e)}")
            self._show_error(str(e))
            self.login_button.set_loading(False)

        except DatabaseError as e:
            logger.error(f"Database error during login: {str(e)}")
            self._show_error("Database error. Please try again later.")
            self.login_button.set_loading(False)

        except Exception as e:
            logger.error(f"Unexpected error during login: {str(e)}")
            self._show_error("An unexpected error occurred. Please try again.")
            self.login_button.set_loading(False)

    def _on_clear_clicked(self) -> None:
        """Handle clear button click."""
        self.username_input.clear()
        self.passcode_input.clear()
        self.error_label.setVisible(False)
        self.username_input.setFocus()

    def _show_error(self, message: str) -> None:
        """
        Show error message.

        Args:
            message: Error message to display
        """
        self.error_label.setText(f"❌ {message}")
        self.error_label.setVisible(True)
        logger.debug(f"Login error shown: {message}")

    def _hide_error(self) -> None:
        """Hide error message."""
        self.error_label.setVisible(False)

    def _center_on_screen(self) -> None:
        """Center window on screen."""
        from PySide6.QtWidgets import QApplication

        screen = QApplication.primaryScreen()
        if screen:
            center = screen.availableGeometry().center()
            geometry = self.frameGeometry()
            geometry.moveCenter(center)
            self.move(geometry.topLeft())

    def keyPressEvent(self, event) -> None:
        """Handle key press events."""
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            # Login on Enter key
            if not self.login_button.is_loading():
                self._on_login_clicked()
        elif event.key() == Qt.Key.Key_Escape:
            # Exit on Escape key
            self.close()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        """Handle window close event."""
        logger.info("Login window closed")
        super().closeEvent(event)
