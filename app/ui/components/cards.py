"""Card components and dashboard widgets."""

import math
from pathlib import Path
from typing import Optional, List, Sequence

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGraphicsDropShadowEffect,
)
from PySide6.QtCore import Qt, QPointF, QRectF, QSize
from PySide6.QtGui import (
    QPainter, QPainterPath, QColor, QLinearGradient, QBrush, QPen, QPixmap,
    QPolygonF, QIcon,
)

from app.ui.styles.theme import theme


# ---------------------------------------------------------------------------
# Vector icon helpers (no external icon files required)
# ---------------------------------------------------------------------------

def draw_glyph(p: QPainter, name: str, x: float, y: float, size: float, color) -> None:
    """Draw a simple vector glyph inside a (size x size) box at (x, y)."""
    p.save()
    p.translate(x, y)
    scale = size / 24.0
    p.scale(scale, scale)
    col = QColor(color)
    pen = QPen(col, 2.0)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)

    def fill_mode() -> None:
        p.setPen(Qt.NoPen)
        p.setBrush(col)

    def stroke_mode(width: float = 2.0) -> None:
        pen.setWidthF(width)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)

    def poly(points) -> QPolygonF:
        return QPolygonF([QPointF(a, b) for a, b in points])

    if name == "grid":
        fill_mode()
        for gx, gy in ((3, 3), (13, 3), (3, 13), (13, 13)):
            p.drawRoundedRect(QRectF(gx, gy, 8, 8), 2.2, 2.2)
    elif name == "cube":
        p.setPen(Qt.NoPen)
        left = QColor(col)
        left.setAlphaF(col.alphaF() * 0.82)
        right = QColor(col)
        right.setAlphaF(col.alphaF() * 0.62)
        p.setBrush(col)
        p.drawPolygon(poly([(12, 2), (21, 7), (12, 12), (3, 7)]))
        p.setBrush(left)
        p.drawPolygon(poly([(3, 9), (11, 13.5), (11, 22), (3, 17.5)]))
        p.setBrush(right)
        p.drawPolygon(poly([(13, 13.5), (21, 9), (21, 17.5), (13, 22)]))
    elif name == "home":
        fill_mode()
        p.drawPolygon(poly([(3, 11), (12, 3.5), (21, 11), (21, 21), (14.8, 21),
                            (14.8, 15), (9.2, 15), (9.2, 21), (3, 21)]))
    elif name == "people":
        fill_mode()
        p.drawEllipse(QPointF(9, 8), 3.8, 3.8)
        body = QPainterPath()
        body.moveTo(2, 20.5)
        body.cubicTo(2, 13.5, 16, 13.5, 16, 20.5)
        body.closeSubpath()
        p.drawPath(body)
        p.drawEllipse(QPointF(17.2, 9), 2.9, 2.9)
        body2 = QPainterPath()
        body2.moveTo(17.6, 14.2)
        body2.cubicTo(21.6, 14.2, 22.6, 17.5, 22.6, 20.5)
        body2.lineTo(18.4, 20.5)
        body2.cubicTo(18.4, 18, 18.2, 16, 17.6, 14.2)
        body2.closeSubpath()
        p.drawPath(body2)
    elif name == "dots":
        fill_mode()
        for cx in (4.5, 12, 19.5):
            p.drawEllipse(QPointF(cx, 12), 2.3, 2.3)
    elif name == "bars":
        fill_mode()
        p.drawRoundedRect(QRectF(3, 13, 4.2, 8), 1.2, 1.2)
        p.drawRoundedRect(QRectF(9.9, 8, 4.2, 13), 1.2, 1.2)
        p.drawRoundedRect(QRectF(16.8, 3, 4.2, 18), 1.2, 1.2)
    elif name == "gear":
        fill_mode()
        for i in range(8):
            p.save()
            p.translate(12, 12)
            p.rotate(i * 45)
            p.drawRoundedRect(QRectF(-1.9, -11, 3.8, 5.5), 1.2, 1.2)
            p.restore()
        ring = QPainterPath()
        ring.setFillRule(Qt.OddEvenFill)
        ring.addEllipse(QPointF(12, 12), 7.6, 7.6)
        ring.addEllipse(QPointF(12, 12), 3.4, 3.4)
        p.drawPath(ring)
    elif name == "cart":
        stroke_mode(2.2)
        path = QPainterPath()
        path.moveTo(2, 3.5)
        path.lineTo(5, 3.5)
        path.lineTo(7.6, 15.5)
        path.lineTo(19, 15.5)
        path.lineTo(21.2, 7)
        path.lineTo(5.8, 7)
        p.drawPath(path)
        fill_mode()
        p.drawEllipse(QPointF(9.2, 19.8), 1.9, 1.9)
        p.drawEllipse(QPointF(17.2, 19.8), 1.9, 1.9)
    elif name == "sync":
        stroke_mode(2.2)
        for start in (25, 205):
            p.drawArc(QRectF(4.5, 4.5, 15, 15), int(start * 16), int(130 * 16))
        fill_mode()
        for start in (25, 205):
            th = math.radians(start + 130)
            ex = 12 + 7.5 * math.cos(th)
            ey = 12 - 7.5 * math.sin(th)
            dx, dy = -math.sin(th), -math.cos(th)
            qx, qy = -dy, dx
            p.drawPolygon(QPolygonF([
                QPointF(ex + dx * 3.6, ey + dy * 3.6),
                QPointF(ex + qx * 3.6, ey + qy * 3.6),
                QPointF(ex - qx * 3.6, ey - qy * 3.6),
            ]))
    elif name == "cloud":
        stroke_mode(2.0)
        path = QPainterPath()
        path.moveTo(7, 18.5)
        path.cubicTo(2.5, 18.5, 2.2, 12.2, 7.4, 11.8)
        path.cubicTo(8, 6.2, 16, 6, 16.8, 11.4)
        path.cubicTo(22, 11, 22.6, 18.5, 17.5, 18.5)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "clock":
        stroke_mode(2.0)
        p.drawEllipse(QPointF(12, 12), 8.5, 8.5)
        hands = QPainterPath()
        hands.moveTo(12, 7)
        hands.lineTo(12, 12)
        hands.lineTo(15.8, 14.2)
        p.drawPath(hands)
    elif name == "user":
        stroke_mode(1.9)
        p.drawEllipse(QPointF(12, 8.2), 3.6, 3.6)
        body = QPainterPath()
        body.moveTo(5, 20)
        body.cubicTo(5, 13.2, 19, 13.2, 19, 20)
        p.drawPath(body)
    elif name == "logout":
        stroke_mode(2.0)
        box = QPainterPath()
        box.moveTo(10, 4)
        box.lineTo(4.5, 4)
        box.lineTo(4.5, 20)
        box.lineTo(10, 20)
        p.drawPath(box)
        p.drawLine(QPointF(9, 12), QPointF(21, 12))
        head = QPainterPath()
        head.moveTo(16.2, 7.2)
        head.lineTo(21, 12)
        head.lineTo(16.2, 16.8)
        p.drawPath(head)
    elif name == "broom":
        stroke_mode(2.6)
        p.drawLine(QPointF(14, 11), QPointF(21, 3.8))
        fill_mode()
        p.drawPolygon(poly([(12, 9.5), (15.6, 13.2), (12, 21), (3.5, 21), (8.4, 13.2)]))
    elif name == "doc":
        stroke_mode(1.9)
        p.drawRoundedRect(QRectF(5, 3, 14, 18), 2.5, 2.5)
        p.drawLine(QPointF(8.5, 9), QPointF(15.5, 9))
        p.drawLine(QPointF(8.5, 13), QPointF(15.5, 13))
        p.drawLine(QPointF(8.5, 17), QPointF(12.5, 17))
    else:  # fallback: small dot
        fill_mode()
        p.drawEllipse(QPointF(12, 12), 4, 4)
    p.restore()


def glyph_pixmap(name: str, size: int, color="#FFFFFF", pad_right: int = 0, dpr: float = 2.0) -> QPixmap:
    """Render a glyph to a HiDPI pixmap (optionally with transparent right padding)."""
    pm = QPixmap(int((size + pad_right) * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing)
    draw_glyph(painter, name, 0, 0, size, color)
    painter.end()
    return pm


def circle_icon_pixmap(glyph: str, color_a: str, color_b: str, size: int,
                       halo: bool = False, glyph_scale: float = 0.5, dpr: float = 2.0) -> QPixmap:
    """Gradient circle with a white glyph, optionally surrounded by a soft halo."""
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c = size / 2.0
    core = size * 0.76 if halo else float(size)
    if halo:
        p.setPen(Qt.NoPen)
        outer = QColor(color_a)
        outer.setAlpha(34)
        p.setBrush(outer)
        p.drawEllipse(QPointF(c, c), size / 2.0, size / 2.0)
        inner = QColor(color_a)
        inner.setAlpha(46)
        p.setBrush(inner)
        p.drawEllipse(QPointF(c, c), core / 2.0 + size * 0.055, core / 2.0 + size * 0.055)
    grad = QLinearGradient(c - core / 2, c - core / 2, c + core / 2, c + core / 2)
    grad.setColorAt(0.0, QColor(color_a))
    grad.setColorAt(1.0, QColor(color_b))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(grad))
    p.drawEllipse(QPointF(c, c), core / 2.0, core / 2.0)
    gs = core * glyph_scale
    draw_glyph(p, glyph, c - gs / 2, c - gs / 2, gs, QColor("#FFFFFF"))
    p.end()
    return pm


def add_soft_shadow(widget: QWidget, blur: int = 28, dy: int = 8, alpha: int = 38,
                    color=(40, 70, 150)) -> None:
    """Attach a soft, coloured drop shadow."""
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, dy)
    shadow.setColor(QColor(color[0], color[1], color[2], alpha))
    widget.setGraphicsEffect(shadow)


# ---------------------------------------------------------------------------
# Generic containers
# ---------------------------------------------------------------------------

class Card(QWidget):
    """Container card with padding and border."""

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize card."""
        super().__init__(parent)
        self.setObjectName("card")
        self.setAttribute(Qt.WA_StyledBackground, True)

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
    """Side panel container (deep-navy gradient with decorative waves)."""

    def __init__(self, width: int = 240, parent: Optional[QWidget] = None, decorate: bool = True):
        """Initialize side panel."""
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(width)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._decorate = decorate

        self.setStyleSheet("""
            QWidget#sidebar {
                background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #030D2E, stop:0.55 #051A5C, stop:1 #0A3AB0);
                border: none;
            }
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

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if not self._decorate:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        back = QPainterPath()
        back.moveTo(0, h * 0.90)
        back.cubicTo(w * 0.30, h * 0.80, w * 0.62, h * 1.0, w, h * 0.86)
        back.lineTo(w, h)
        back.lineTo(0, h)
        back.closeSubpath()
        g1 = QLinearGradient(0, h * 0.8, w, h)
        g1.setColorAt(0.0, QColor(40, 110, 255, 120))
        g1.setColorAt(1.0, QColor(90, 70, 235, 70))
        p.fillPath(back, QBrush(g1))

        front = QPainterPath()
        front.moveTo(0, h * 0.95)
        front.cubicTo(w * 0.28, h * 0.88, w * 0.55, h * 1.03, w, h * 0.96)
        front.lineTo(w, h)
        front.lineTo(0, h)
        front.closeSubpath()
        g2 = QLinearGradient(0, h * 0.9, w, h)
        g2.setColorAt(0.0, QColor(20, 140, 255, 150))
        g2.setColorAt(1.0, QColor(30, 90, 240, 40))
        p.fillPath(front, QBrush(g2))

        draw_glyph(p, "cart", w - 84, h - 82, 50, QColor(110, 160, 255, 110))
        p.end()


class TopBar(QWidget):
    """Top navigation bar (transparent so the page background shows through)."""

    def __init__(self, height: int = 60, parent: Optional[QWidget] = None):
        """Initialize top bar."""
        super().__init__(parent)
        self.setObjectName("topBar")
        self.setFixedHeight(height)
        self.setAttribute(Qt.WA_StyledBackground, True)

        self.setStyleSheet("""
            QWidget#topBar {
                background-color: transparent;
                border: none;
            }
        """)

        # Create main layout
        self._layout = QHBoxLayout()
        self._layout.setContentsMargins(28, 0, 28, 0)
        self._layout.setSpacing(12)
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


# ---------------------------------------------------------------------------
# Dashboard-specific widgets
# ---------------------------------------------------------------------------

class PageBackground(QWidget):
    """Soft lavender gradient page background with optional decorative waves."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._waves = True

    def set_waves(self, enabled: bool) -> None:
        self._waves = enabled
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor("#E8EEFF"))
        bg.setColorAt(0.55, QColor("#F3F6FF"))
        bg.setColorAt(1.0, QColor("#F4F1FF"))
        p.fillRect(self.rect(), QBrush(bg))
        if self._waves:
            back = QPainterPath()
            back.moveTo(w * 0.60, h)
            back.cubicTo(w * 0.76, h * 0.99, w * 0.90, h * 0.90, w, h * 0.80)
            back.lineTo(w, h)
            back.closeSubpath()
            g1 = QLinearGradient(w * 0.6, h, w, h * 0.8)
            g1.setColorAt(0.0, QColor(110, 80, 235, 30))
            g1.setColorAt(1.0, QColor(130, 90, 245, 95))
            p.fillPath(back, QBrush(g1))

            front = QPainterPath()
            front.moveTo(w * 0.70, h)
            front.cubicTo(w * 0.84, h * 0.995, w * 0.93, h * 0.94, w, h * 0.89)
            front.lineTo(w, h)
            front.closeSubpath()
            g2 = QLinearGradient(w * 0.7, h, w, h * 0.9)
            g2.setColorAt(0.0, QColor(60, 90, 235, 60))
            g2.setColorAt(1.0, QColor(110, 70, 240, 150))
            p.fillPath(front, QBrush(g2))
        p.end()


class NavButton(QPushButton):
    """Sidebar navigation button with vector icon, pill highlight and glow."""

    def __init__(self, text: str, glyph: str, sub: bool = False, parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self.setObjectName("navButton")
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("sub", sub)
        self.setProperty("active", False)
        icon_size = 19 if sub else 23
        self.setIcon(QIcon(glyph_pixmap(glyph, icon_size, "#FFFFFF", pad_right=14)))
        self.setIconSize(QSize(icon_size + 14, icon_size))

    def set_active(self, active: bool) -> None:
        self.setProperty("active", active)
        self.style().unpolish(self)
        self.style().polish(self)
        if active:
            glow = QGraphicsDropShadowEffect(self)
            glow.setBlurRadius(24)
            glow.setOffset(0, 4)
            glow.setColor(QColor(30, 140, 255, 150))
            self.setGraphicsEffect(glow)
        else:
            self.setGraphicsEffect(None)


class GradientBanner(QWidget):
    """Blue-to-purple banner with a faded warehouse photo on the right."""

    def __init__(self, title: str, subtitle: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setMinimumHeight(150)
        self._photo: Optional[QPixmap] = None
        self._photo_key = (0, 0)
        photo_path = Path(__file__).resolve().parents[2] / "assets" / "dashboard_banner.png"
        self._photo_src = QPixmap(str(photo_path)) if photo_path.exists() else None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 0, 40, 0)
        layout.setSpacing(6)
        layout.addStretch()
        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("font-size: 36px; font-weight: 700; color: #FFFFFF;")
        layout.addWidget(self.title_label)
        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setStyleSheet("font-size: 19px; color: #FFFFFF;")
        layout.addWidget(self.subtitle_label)
        layout.addStretch()
        add_soft_shadow(self, 30, 8, 70, (30, 70, 200))

    def _fallback_photo(self, w: int, h: int) -> QPixmap:
        """Stylised shelves used when no banner photo asset is available."""
        pm = QPixmap(w, h)
        pm.fill(QColor(20, 40, 110, 0))
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for i in range(6):
            x = w * (0.05 + i * 0.17)
            p.setBrush(QColor(40, 110, 220, 200))
            p.drawRect(QRectF(x, 0, 7, h))
            for j in range(4):
                y = h * (0.12 + j * 0.24)
                p.setBrush(QColor(235, 110, 45, 220))
                p.drawRect(QRectF(x, y, w * 0.16, 5))
                p.setBrush(QColor(215, 180, 130, 200))
                p.drawRect(QRectF(x + 10, y - 18, w * 0.05, 18))
                p.drawRect(QRectF(x + 12 + w * 0.06, y - 14, w * 0.05, 14))
        p.end()
        return pm

    def _rebuild_photo(self) -> None:
        w, h = self.width(), self.height()
        if (w, h) == self._photo_key or h <= 0:
            return
        self._photo_key = (w, h)
        if self._photo_src is not None and not self._photo_src.isNull():
            pm = self._photo_src.scaledToHeight(h, Qt.SmoothTransformation)
        else:
            pm = self._fallback_photo(int(h * 3.4), h)
        target = min(pm.width(), int(w * 0.58))
        pm = pm.copy(pm.width() - target, 0, target, pm.height())
        out = QPixmap(pm.size())
        out.fill(Qt.transparent)
        q = QPainter(out)
        q.drawPixmap(0, 0, pm)
        q.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        fade = QLinearGradient(0, 0, pm.width(), 0)
        fade.setColorAt(0.0, QColor(0, 0, 0, 0))
        fade.setColorAt(0.30, QColor(0, 0, 0, 255))
        fade.setColorAt(1.0, QColor(0, 0, 0, 255))
        q.fillRect(out.rect(), QBrush(fade))
        q.end()
        self._photo = out

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._rebuild_photo()

    def paintEvent(self, event) -> None:
        self._rebuild_photo()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, h), 20, 20)
        p.setClipPath(clip)

        base = QLinearGradient(0, 0, w, 0)
        base.setColorAt(0.0, QColor("#0A3AB4"))
        base.setColorAt(0.50, QColor("#1D4FE0"))
        base.setColorAt(0.68, QColor("#5A3FE2"))
        base.setColorAt(1.0, QColor("#4B3BD0"))
        p.fillRect(QRectF(0, 0, w, h), QBrush(base))

        if self._photo is not None:
            p.drawPixmap(w - self._photo.width(), 0, self._photo)

        streak = QPainterPath()
        streak.moveTo(w * 0.62, 0)
        streak.lineTo(w * 0.69, 0)
        streak.lineTo(w * 0.58, h)
        streak.lineTo(w * 0.53, h)
        streak.closeSubpath()
        sg = QLinearGradient(w * 0.53, 0, w * 0.69, 0)
        sg.setColorAt(0.0, QColor(255, 255, 255, 0))
        sg.setColorAt(0.5, QColor(255, 255, 255, 46))
        sg.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillPath(streak, QBrush(sg))
        p.end()


class MetricCard(QWidget):
    """KPI card: glowing circular icon, label, value, detail and a sparkline."""

    def __init__(self, label: str, value: str, detail: str, accent: str,
                 icon_colors: Sequence[str], glyph: str, points: Sequence[float],
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._accent = QColor(accent)
        self._points = list(points)
        self._hover = False
        self.setMinimumHeight(156)

        row = QHBoxLayout(self)
        row.setContentsMargins(26, 18, 26, 18)
        row.setSpacing(18)

        icon = QLabel()
        icon.setFixedSize(96, 96)
        icon.setPixmap(circle_icon_pixmap(glyph, icon_colors[0], icon_colors[1], 96, halo=True))
        row.addWidget(icon, 0, Qt.AlignVCenter)

        col = QVBoxLayout()
        col.setSpacing(2)
        col.addStretch()
        self.label_widget = QLabel(label.upper())
        self.label_widget.setStyleSheet(
            "font-size: 14px; font-weight: 700; color: #1E3D8F; letter-spacing: 0.4px;")
        col.addWidget(self.label_widget)
        self.value_label = QLabel(value)
        self.value_label.setStyleSheet("font-size: 36px; font-weight: 800; color: #0B1534;")
        col.addWidget(self.value_label)
        self.detail_label = QLabel(detail)
        self.detail_label.setWordWrap(True)
        self.detail_label.setStyleSheet("font-size: 15px; color: #26375E;")
        col.addWidget(self.detail_label)
        col.addStretch()
        row.addLayout(col, 1)
        add_soft_shadow(self, 26, 7, 34)

    def enterEvent(self, event) -> None:
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 22, 22)
        p.fillPath(path, QColor("#FFFFFF"))

        tint = QLinearGradient(r.left(), 0, r.right(), 0)
        t0 = QColor(self._accent)
        t0.setAlpha(0)
        t1 = QColor(self._accent)
        t1.setAlpha(34)
        tint.setColorAt(0.0, t0)
        tint.setColorAt(0.35, t0)
        tint.setColorAt(1.0, t1)
        p.fillPath(path, QBrush(tint))

        # Sparkline (clipped to the card)
        p.save()
        p.setClipPath(path)
        n = len(self._points)
        if n >= 2:
            sw = r.width() * 0.46
            sx = r.right() - sw - 4
            top = r.top() + r.height() * 0.36
            bottom = r.bottom() - 14
            pts: List[QPointF] = [
                QPointF(sx + sw * i / (n - 1), bottom - v * (bottom - top))
                for i, v in enumerate(self._points)
            ]
            line = QPainterPath(pts[0])
            for i in range(1, n - 1):
                mid = QPointF((pts[i].x() + pts[i + 1].x()) / 2, (pts[i].y() + pts[i + 1].y()) / 2)
                line.quadTo(pts[i], mid)
            line.lineTo(pts[-1])
            area = QPainterPath(line)
            area.lineTo(pts[-1].x(), r.bottom())
            area.lineTo(pts[0].x(), r.bottom())
            area.closeSubpath()
            ag = QLinearGradient(0, top, 0, r.bottom())
            a0 = QColor(self._accent)
            a0.setAlpha(80)
            a1 = QColor(self._accent)
            a1.setAlpha(0)
            ag.setColorAt(0.0, a0)
            ag.setColorAt(1.0, a1)
            p.fillPath(area, QBrush(ag))
            lc = QColor(self._accent)
            lc.setAlpha(200)
            pen = QPen(lc, 2.4)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawPath(line)
        p.restore()

        if self._hover:
            border = QColor(self._accent)
            border.setAlpha(150)
        else:
            border = QColor("#DFE7F5")
        p.setPen(QPen(border, 1.3))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.end()


class SoftCard(QWidget):
    """White rounded panel with a soft shadow (used for Recent activity)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(28, 22, 28, 24)
        self._layout.setSpacing(14)
        add_soft_shadow(self, 26, 6, 28)

    def add_widget(self, widget: QWidget) -> None:
        self._layout.addWidget(widget)

    def add_layout(self, layout) -> None:
        self._layout.addLayout(layout)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(r, 22, 22)
        p.fillPath(path, QColor(255, 255, 255, 245))
        p.setPen(QPen(QColor("#E1E8F5"), 1.2))
        p.drawPath(path)
        p.end()