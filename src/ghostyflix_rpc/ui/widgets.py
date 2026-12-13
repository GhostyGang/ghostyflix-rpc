from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, Signal, Property,
)
from PySide6.QtGui import (
    QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractButton, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from .theme import C, MONO_FAMILY


def gradient(x1: float, y1: float, x2: float, y2: float) -> QLinearGradient:
    g = QLinearGradient(x1, y1, x2, y2)
    g.setColorAt(0.0, QColor(C['ember']))
    g.setColorAt(0.55, QColor(C['orange']))
    g.setColorAt(1.0, QColor(C['amber']))
    return g


def button(text: str, kind: str = '', parent: QWidget | None = None) -> QPushButton:
    b = QPushButton(text, parent)
    if kind:
        b.setProperty('kind', kind)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def label(text: str = '', name: str = '', wrap: bool = False) -> QLabel:
    l = QLabel(text)
    if name:
        l.setObjectName(name)
    l.setWordWrap(wrap)
    return l


class Card(QFrame):
    def __init__(self, title: str = '', subtitle: str = '', alt: bool = False) -> None:
        super().__init__()
        self.setObjectName('cardAlt' if alt else 'card')
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(22, 20, 22, 20)
        self.body.setSpacing(14)
        if title:
            self.body.addWidget(label(title, 'cardTitle'))
        if subtitle:
            self.body.addWidget(label(subtitle, 'hint', wrap=True))

    def add(self, widget: QWidget, left: bool = False) -> None:
        if left:
            self.body.addWidget(widget, 0, Qt.AlignmentFlag.AlignLeft)
        else:
            self.body.addWidget(widget)

    def add_layout(self, layout) -> None:
        self.body.addLayout(layout)


def divider() -> QFrame:
    f = QFrame()
    f.setObjectName('divider')
    f.setFixedHeight(1)
    return f


class Toggle(QAbstractButton):
    """Animated pill switch."""

    def __init__(self, checked: bool = False) -> None:
        super().__init__()
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(44, 24)
        self._t = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b'progress', self)
        self._anim.setDuration(140)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)

    def _animate(self, on: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._t)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def get_progress(self) -> float:
        return self._t

    def set_progress(self, value: float) -> None:
        self._t = value
        self.update()

    progress = Property(float, get_progress, set_progress)

    def sizeHint(self) -> QSize:
        return QSize(44, 24)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        track = QPainterPath()
        track.addRoundedRect(r, r.height() / 2, r.height() / 2)
        if self._t > 0.01:
            p.setOpacity(1.0)
            p.fillPath(track, QBrush(gradient(0, 0, self.width(), 0)))
            p.setOpacity(1 - self._t)
        p.fillPath(track, QColor('#2A2A32'))
        p.setOpacity(1.0)
        if not self.isEnabled():
            p.fillPath(track, QColor(0, 0, 0, 110))
        knob_d = self.height() - 6
        x = 3 + (self.width() - knob_d - 6) * self._t
        p.setBrush(QColor('#FFFFFF' if self._t > 0.5 else '#B9B6BD'))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(x, 3, knob_d, knob_d))


class SettingRow(QWidget):
    """Label + description on the left, control on the right."""

    def __init__(self, title: str, description: str, control: QWidget) -> None:
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(18)
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(label(title))
        if description:
            text.addWidget(label(description, 'hint', wrap=True))
        row.addLayout(text, 1)
        row.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
        self.control = control


class Segmented(QWidget):
    changed = Signal(str)

    def __init__(self, options: list[str], current: str) -> None:
        super().__init__()
        self._buttons: dict[str, QPushButton] = {}
        row = QHBoxLayout(self)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(2)
        self.setObjectName('segmented')
        self.setStyleSheet(
            f"QWidget#segmented {{ background: {C['bg']}; border: 1px solid {C['edge_hi']}; border-radius: 11px; }}"
        )
        for name in options:
            b = QPushButton(name)
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"QPushButton {{ border: none; border-radius: 8px; padding: 7px 16px; background: transparent; color: {C['muted']}; }}"
                f"QPushButton:hover {{ color: {C['text']}; background: transparent; }}"
                f"QPushButton:checked {{ background: #2A1A12; color: {C['orange_hi']}; }}"
            )
            b.clicked.connect(lambda _=False, n=name: self.set_value(n, emit=True))
            self._buttons[name] = b
            row.addWidget(b)
        self.set_value(current)

    def value(self) -> str:
        return next((n for n, b in self._buttons.items() if b.isChecked()), '')

    def set_value(self, name: str, emit: bool = False) -> None:
        for n, b in self._buttons.items():
            b.setChecked(n == name)
        if emit:
            self.changed.emit(name)


class CodeDisplay(QFrame):
    """Large, always-visible Quick Connect code."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName('codeBox')
        self.setStyleSheet(
            f"QFrame#codeBox {{ background: {C['bg']}; border: 1px solid {C['edge_hi']}; border-radius: 14px; }}"
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 18, 24, 18)
        self._text = QLabel('— — — — — —')
        self._text.setObjectName('codeText')
        font = QFont('Cascadia Mono')
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 10)
        self._text.setFont(font)
        self._text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        lay.addWidget(self._text)
        self._ready = False

    @staticmethod
    def _css(color: str) -> str:
        return f'color: {color}; font-size: 40px; font-weight: 700; font-family: {MONO_FAMILY};'

    def set_code(self, code: str) -> None:
        self._ready = True
        self._text.setText(code)
        self._text.setStyleSheet(self._css(C['orange_hi']))

    def set_placeholder(self, text: str = '— — — — — —', color: str | None = None) -> None:
        self._ready = False
        self._text.setText(text)
        self._text.setStyleSheet(self._css(color or C['dim']))

    def code(self) -> str:
        return self._text.text() if self._ready else ''


class SlimProgress(QWidget):
    def __init__(self, height: int = 6) -> None:
        super().__init__()
        self._value = 0.0
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_value(self, value: float) -> None:
        self._value = max(0.0, min(1.0, value))
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        radius = r.height() / 2
        track = QPainterPath()
        track.addRoundedRect(r, radius, radius)
        p.fillPath(track, QColor('#3A3B40'))
        if self._value > 0:
            fill = QRectF(r.x(), r.y(), max(r.height(), r.width() * self._value), r.height())
            path = QPainterPath()
            path.addRoundedRect(fill, radius, radius)
            p.fillPath(path, QBrush(gradient(0, 0, r.width(), 0)))


class StatusDot(QWidget):
    def __init__(self, color: str = C['dim']) -> None:
        super().__init__()
        self._color = QColor(color)
        self.setFixedSize(10, 10)

    def set_color(self, color: str) -> None:
        self._color = QColor(color)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        glow = QColor(self._color)
        glow.setAlpha(60)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QRectF(0, 0, 10, 10))
        p.setBrush(self._color)
        p.drawEllipse(QRectF(2, 2, 6, 6))


def rounded_pixmap(source: QPixmap, size: QSize, radius: float) -> QPixmap:
    scaled = source.scaled(size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    out = QPixmap(size)
    out.fill(QColor(C['panel_alt']))
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, size.width(), size.height()), radius, radius)
    p.setClipPath(path)
    p.drawPixmap((size.width() - scaled.width()) // 2, (size.height() - scaled.height()) // 2, scaled)
    p.end()
    return out


class PosterView(QWidget):
    """Artwork with the Discord-style small playback badge in the corner."""

    def __init__(self, width: int, height: int, radius: float = 10, badge_ratio: float = 0.34) -> None:
        super().__init__()
        self.setFixedSize(width, height)
        self._radius = radius
        self._badge_ratio = badge_ratio
        self._art: QPixmap | None = None
        self._badge: QPixmap | None = None
        self._placeholder: QPixmap | None = None
        self._loading = False

    def set_placeholder(self, pixmap: QPixmap) -> None:
        self._placeholder = pixmap
        self.update()

    def set_art(self, pixmap: QPixmap | None) -> None:
        self._art = pixmap
        self._loading = False
        self.update()

    def set_loading(self, loading: bool) -> None:
        self._loading = loading
        self.update()

    def set_badge(self, pixmap: QPixmap | None) -> None:
        self._badge = pixmap
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        source = self._art or self._placeholder
        size = self.size()
        if source:
            p.drawPixmap(0, 0, rounded_pixmap(source, size, self._radius))
        else:
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()), self._radius, self._radius)
            p.fillPath(path, QColor(C['panel_alt']))
        if self._loading and not self._art:
            p.setPen(QColor(C['muted']))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 'Loading…')
        if self._badge:
            d = int(min(size.width(), size.height()) * self._badge_ratio)
            ring = 3
            x, y = size.width() - d - 2, size.height() - d - 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(C['discord']))
            p.drawEllipse(QRectF(x - ring, y - ring, d + ring * 2, d + ring * 2))
            p.drawPixmap(x, y, self._badge.scaled(d, d, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
