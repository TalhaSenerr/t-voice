"""T-Voice's local-only desktop interface.

This module deliberately contains no microphone, clipboard, disk or network access.
The application controller owns those actions and connects the public signals.
Colours and the light/dark switch live in ``t_voice.theme``.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping

from PySide6 import QtCore, QtGui, QtWidgets

from t_voice import theme, windows


def _palette() -> theme.Palette:
    return theme.manager().palette


def _label(text: str, name: str = "", wrap: bool = False) -> QtWidgets.QLabel:
    widget = QtWidgets.QLabel(text)
    widget.setObjectName(name)
    widget.setWordWrap(wrap)
    widget.setTextFormat(QtCore.Qt.TextFormat.PlainText)
    return widget


def _button(text: str, name: str = "", icon: str = "") -> QtWidgets.QPushButton:
    widget = QtWidgets.QPushButton(text)
    widget.setObjectName(name)
    widget.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
    if icon:
        widget.setProperty("glyph", icon)
        widget.setIconSize(QtCore.QSize(17, 17))
    return widget


def _paint_glyph(painter: QtGui.QPainter, name: str, color: QtGui.QColor) -> None:
    """Line icons on a 24×24 grid; no external assets or icon fonts."""
    pen = QtGui.QPen(color, 1.7)
    pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
    P = QtCore.QPointF
    if name in ("mic", "dictation"):
        painter.drawRoundedRect(QtCore.QRectF(9, 3, 6, 12), 3, 3)
        path = QtGui.QPainterPath(P(6, 11))
        path.cubicTo(6, 19.5, 18, 19.5, 18, 11)
        painter.drawPath(path)
        painter.drawLine(P(12, 17.5), P(12, 21))
        painter.drawLine(P(9, 21), P(15, 21))
    elif name == "stop":
        painter.setBrush(color)
        painter.drawRoundedRect(QtCore.QRectF(6.5, 6.5, 11, 11), 2.5, 2.5)
    elif name == "shield":
        path = QtGui.QPainterPath(P(12, 2.5))
        for x, y in ((19.5, 5.5), (19, 13.5), (16, 18.5), (12, 21.5), (8, 18.5), (5, 13.5), (4.5, 5.5)):
            path.lineTo(x, y)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawPolyline([P(8.5, 11.5), P(11, 14), P(15.5, 9.5)])
    elif name == "settings":
        painter.drawEllipse(P(12, 12), 3, 3)
        for index in range(8):
            angle = index * math.pi / 4
            painter.drawLine(P(12 + 6.2 * math.cos(angle), 12 + 6.2 * math.sin(angle)),
                             P(12 + 8.6 * math.cos(angle), 12 + 8.6 * math.sin(angle)))
        painter.drawEllipse(P(12, 12), 6.2, 6.2)
    elif name == "book":
        path = QtGui.QPainterPath(P(12, 5.5))
        path.cubicTo(9, 3.5, 6, 3.5, 3.5, 4.5)
        path.lineTo(3.5, 18.5)
        path.cubicTo(6, 17.5, 9, 17.5, 12, 19.5)
        path.cubicTo(15, 17.5, 18, 17.5, 20.5, 18.5)
        path.lineTo(20.5, 4.5)
        path.cubicTo(18, 3.5, 15, 3.5, 12, 5.5)
        path.lineTo(12, 19.5)
        painter.drawPath(path)
    elif name == "copy":
        painter.drawRoundedRect(QtCore.QRectF(8.5, 7.5, 11, 13), 2.5, 2.5)
        painter.drawPolyline([P(15.5, 4.5), P(6.5, 4.5), P(4.5, 6.5), P(4.5, 16.5)])
    elif name == "upload":
        painter.drawLine(P(12, 15), P(12, 3.5))
        painter.drawPolyline([P(7.5, 8), P(12, 3.5), P(16.5, 8)])
        painter.drawPolyline([P(4, 14), P(4, 20.5), P(20, 20.5), P(20, 14)])
    elif name == "save":
        painter.drawLine(P(12, 3.5), P(12, 15))
        painter.drawPolyline([P(7.5, 10.5), P(12, 15), P(16.5, 10.5)])
        painter.drawPolyline([P(4, 16), P(4, 20.5), P(20, 20.5), P(20, 16)])
    elif name == "plus":
        painter.drawLine(P(12, 5), P(12, 19))
        painter.drawLine(P(5, 12), P(19, 12))
    elif name == "trash":
        painter.drawLine(P(4, 6.5), P(20, 6.5))
        painter.drawLine(P(9.5, 3.5), P(14.5, 3.5))
        painter.drawPolyline([P(6, 6.5), P(7, 20.5), P(17, 20.5), P(18, 6.5)])
        painter.drawLine(P(10, 10.5), P(10, 16.5))
        painter.drawLine(P(14, 10.5), P(14, 16.5))
    elif name == "sun":
        painter.drawEllipse(P(12, 12), 4, 4)
        for index in range(8):
            angle = index * math.pi / 4
            painter.drawLine(P(12 + 7 * math.cos(angle), 12 + 7 * math.sin(angle)),
                             P(12 + 9 * math.cos(angle), 12 + 9 * math.sin(angle)))
    elif name == "moon":
        path = QtGui.QPainterPath()
        path.addEllipse(P(12, 12), 8, 8)
        bite = QtGui.QPainterPath()
        bite.addEllipse(P(16.5, 8), 7, 7)
        painter.drawPath(path.subtracted(bite))
    elif name == "monitor":
        painter.drawRoundedRect(QtCore.QRectF(3, 4, 18, 12.5), 2, 2)
        painter.drawLine(P(9, 20.5), P(15, 20.5))
        painter.drawLine(P(12, 16.5), P(12, 20.5))
    elif name == "keyboard":
        painter.drawRoundedRect(QtCore.QRectF(2.5, 6, 19, 12), 2.5, 2.5)
        for x in (6.5, 10, 13.5, 17):
            painter.drawPoint(P(x, 10))
        painter.drawLine(P(8, 14.2), P(16, 14.2))
    elif name == "globe":
        painter.drawEllipse(P(12, 12), 9, 9)
        painter.drawEllipse(P(12, 12), 4, 9)
        painter.drawLine(P(3, 12), P(21, 12))
    elif name == "sparkle":
        path = QtGui.QPainterPath(P(12, 3))
        path.quadTo(13, 11, 21, 12)
        path.quadTo(13, 13, 12, 21)
        path.quadTo(11, 13, 3, 12)
        path.quadTo(11, 11, 12, 3)
        painter.drawPath(path)
    elif name == "cursor":
        painter.drawLine(P(12, 4), P(12, 20))
        painter.drawLine(P(9, 4), P(15, 4))
        painter.drawLine(P(9, 20), P(15, 20))
    elif name == "chip":
        painter.drawRoundedRect(QtCore.QRectF(6, 6, 12, 12), 2, 2)
        for v in (9.5, 14.5):
            for a, b in (((v, 2.5), (v, 6)), ((v, 18), (v, 21.5)), ((2.5, v), (6, v)), ((18, v), (21.5, v))):
                painter.drawLine(P(*a), P(*b))
    elif name == "lock":
        painter.drawRoundedRect(QtCore.QRectF(5, 10.5, 14, 10), 2.5, 2.5)
        path = QtGui.QPainterPath(P(8, 10.5))
        path.lineTo(8, 7.5)
        path.cubicTo(8, 2.5, 16, 2.5, 16, 7.5)
        path.lineTo(16, 10.5)
        painter.drawPath(path)
    elif name == "eye-off":
        path = QtGui.QPainterPath(P(2.5, 12))
        path.cubicTo(7, 4.5, 17, 4.5, 21.5, 12)
        path.cubicTo(17, 19.5, 7, 19.5, 2.5, 12)
        painter.drawPath(path)
        painter.drawEllipse(P(12, 12), 3, 3)
        painter.drawLine(P(4, 20), P(20, 4))
    elif name == "reset":
        painter.drawArc(QtCore.QRectF(4.5, 4.5, 15, 15), 100 * 16, 290 * 16)
        painter.drawPolyline([P(4, 4.5), P(6.5, 8.5), P(10.5, 6.5)])
    elif name == "file":
        painter.drawPolyline([P(14, 3), P(6, 3), P(5, 4), P(5, 20), P(6, 21), P(18, 21), P(19, 20), P(19, 8), P(14, 3), P(14, 8), P(19, 8)])
        painter.drawLine(P(8.5, 13), P(15.5, 13))
        painter.drawLine(P(8.5, 16.5), P(13, 16.5))
    elif name == "check":
        painter.drawPolyline([P(5, 12.5), P(10, 17), P(19, 7.5)])


def _icon(name: str, color: str | QtGui.QColor, size: int = 20) -> QtGui.QIcon:
    pixmap = QtGui.QPixmap(size * 2, size * 2)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    painter.scale(size * 2 / 24, size * 2 / 24)
    _paint_glyph(painter, name, color if isinstance(color, QtGui.QColor) else theme.qcolor(color))
    painter.end()
    pixmap.setDevicePixelRatio(2)
    return QtGui.QIcon(pixmap)


def paint_logo(painter: QtGui.QPainter, rect: QtCore.QRectF, p: theme.Palette) -> None:
    """The T-Voice mark: forest square, cream T, mint sound wave."""
    painter.save()
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    side = min(rect.width(), rect.height())
    box = QtCore.QRectF(rect.center().x() - side / 2, rect.center().y() - side / 2, side, side)
    gradient = QtGui.QLinearGradient(box.topLeft(), box.bottomRight())
    gradient.setColorAt(0, theme.qcolor("#2A6B4D"))
    gradient.setColorAt(1, theme.qcolor("#123E2B"))
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(gradient)
    painter.drawRoundedRect(box, side * 0.27, side * 0.27)
    unit = side / 24
    painter.translate(box.topLeft())
    painter.scale(unit, unit)
    mint = QtGui.QPen(theme.qcolor("#A9DDB8"), 1.05)
    mint.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
    painter.setPen(mint)
    for x, h in ((5.2, 1.8), (7.4, 3.8), (16.6, 3.8), (18.8, 1.8)):
        painter.drawLine(QtCore.QPointF(x, 13.2 - h), QtCore.QPointF(x, 13.2 + h))
    cream = theme.qcolor(p.brand_ink)
    painter.setPen(QtCore.Qt.PenStyle.NoPen)
    painter.setBrush(cream)
    painter.drawRoundedRect(QtCore.QRectF(6.6, 5.6, 10.8, 2.3), 0.5, 0.5)
    painter.drawRoundedRect(QtCore.QRectF(10.85, 5.6, 2.3, 13), 0.5, 0.5)
    pen = QtGui.QPen(cream, 1.05)
    pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    for x, h in ((9.4, 4.8), (14.6, 4.8)):
        painter.drawLine(QtCore.QPointF(x, 13.2 - h), QtCore.QPointF(x, 13.2 + h))
    painter.restore()


class LogoMark(QtWidgets.QWidget):
    def __init__(self, size: int = 36, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAccessibleName("T-Voice")

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        painter = QtGui.QPainter(self)
        paint_logo(painter, QtCore.QRectF(self.rect()), _palette())
        painter.end()


def logo_icon(size: int = 64) -> QtGui.QIcon:
    pixmap = QtGui.QPixmap(size * 2, size * 2)
    pixmap.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pixmap)
    paint_logo(painter, QtCore.QRectF(0, 0, size * 2, size * 2), theme.LIGHT)
    painter.end()
    pixmap.setDevicePixelRatio(2)
    return QtGui.QIcon(pixmap)


class IconTile(QtWidgets.QWidget):
    """Rounded square with a glyph, used at the start of setting rows."""

    def __init__(self, glyph: str, size: int = 36, tone: str = "mint") -> None:
        super().__init__()
        self.glyph, self.tone = glyph, tone
        self.setFixedSize(size, size)

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        p = _palette()
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(theme.qcolor(p.mint_soft if self.tone == "mint" else p.surface_alt))
        painter.drawRoundedRect(QtCore.QRectF(self.rect()), 10, 10)
        side = self.width() * 0.52
        painter.translate((self.width() - side) / 2, (self.height() - side) / 2)
        painter.scale(side / 24, side / 24)
        _paint_glyph(painter, self.glyph, theme.qcolor(p.accent))
        painter.end()


class Keycap(QtWidgets.QLabel):
    """Keyboard key look for the chosen shortcut; text() stays the shortcut label."""

    def __init__(self, text: str = "F10") -> None:
        super().__init__(text)
        self.setObjectName("keycap")
        self.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        self.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)


class ComboBox(QtWidgets.QComboBox):
    """Combo box with a drawn chevron (Qt style sheets cannot draw one)."""

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        super().paintEvent(event)
        p = _palette()
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        pen = QtGui.QPen(theme.qcolor(p.muted if self.isEnabled() else p.faint), 1.6)
        pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        x, y = self.width() - 19, self.height() / 2
        painter.drawPolyline([QtCore.QPointF(x - 4, y - 2), QtCore.QPointF(x, y + 2), QtCore.QPointF(x + 4, y - 2)])
        painter.end()


class ToggleSwitch(QtWidgets.QCheckBox):
    """A checkbox drawn as a switch: same API (setChecked/isChecked/toggled)."""

    def __init__(self, accessible_name: str = "", parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(accessible_name)
        self.setFixedSize(46, 28)
        self._position = 0.0
        self._animation = QtCore.QVariantAnimation(self)
        self._animation.setDuration(140)
        self._animation.setEasingCurve(QtCore.QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._moved)
        self.toggled.connect(self._animate)

    def _moved(self, value: float) -> None:
        self._position = float(value)
        self.update()

    def _animate(self, checked: bool) -> None:
        target = 1.0 if checked else 0.0
        if not self.isVisible():
            self._animation.stop()
            self._position = target
            self.update()
            return
        self._animation.stop()
        self._animation.setStartValue(self._position)
        self._animation.setEndValue(target)
        self._animation.start()

    def hitButton(self, pos: QtCore.QPoint) -> bool:  # noqa: N802
        return self.rect().contains(pos)

    def sizeHint(self) -> QtCore.QSize:  # noqa: N802
        return QtCore.QSize(46, 28)

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        p = _palette()
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        track = QtCore.QRectF(1, 3, 44, 22)
        off, on = theme.qcolor(p.border_strong), theme.qcolor(p.accent)
        t = self._position
        color = QtGui.QColor(
            round(off.red() + (on.red() - off.red()) * t),
            round(off.green() + (on.green() - off.green()) * t),
            round(off.blue() + (on.blue() - off.blue()) * t),
        )
        if not self.isEnabled():
            color.setAlpha(110)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(track, 11, 11)
        knob = theme.qcolor(p.on_accent if p.dark and t > 0.5 else "#FFFFFF")
        painter.setBrush(knob)
        x = track.left() + 3 + (track.width() - 22) * t
        painter.drawEllipse(QtCore.QRectF(x, track.top() + 3, 16, 16))
        if self.hasFocus():
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            painter.setPen(QtGui.QPen(theme.qcolor(p.focus), 2))
            painter.drawRoundedRect(track.adjusted(-1, -1, 1, 1), 12, 12)
        painter.end()


class Segmented(QtWidgets.QFrame):
    """A row of exclusive pill buttons inside one rounded track."""

    def __init__(self, items: list[tuple[str, str]], parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("segmented")
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(2)
        self.group = QtWidgets.QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: dict[str, QtWidgets.QPushButton] = {}
        for index, (key, text) in enumerate(items):
            button = _button(text, "segment")
            button.setCheckable(True)
            self.group.addButton(button, index)
            self.buttons[key] = button
            row.addWidget(button)


class HotkeyCapture(QtWidgets.QPushButton):
    """Click, then press any key (with optional Ctrl/Alt/Shift/Win) to choose the shortcut.

    The key is read from the native virtual-key code, so punctuation, numpad, media and
    non-US layout keys work. Esc cancels; Ctrl/Alt/Shift/Win alone cannot be bound.
    """

    shortcut_changed = QtCore.Signal(str)

    def __init__(self, shortcut: str = "F10") -> None:
        self._shortcut = shortcut
        self._capturing = False
        super().__init__()
        self.setObjectName("hotkey")
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(190)
        self.setCheckable(False)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)
        self.clicked.connect(self._begin_capture)
        self._refresh()

    def shortcut(self) -> str:
        return self._shortcut

    def set_shortcut(self, shortcut: str) -> None:
        self._shortcut = shortcut
        self._capturing = False
        self._refresh()

    def _refresh(self, held: str = "") -> None:
        if self._capturing:
            self.setText(f"{held}+…" if held else "Bir tuşa bas…  (Esc: vazgeç)")
        else:
            self.setText(windows.shortcut_label(self._shortcut))
        if bool(self.property("capturing")) != self._capturing:
            self.setProperty("capturing", self._capturing)
            self.style().unpolish(self)
            self.style().polish(self)

    def _begin_capture(self) -> None:
        self._capturing = True
        self.grabKeyboard()
        self._refresh()

    def _end_capture(self) -> None:
        self._capturing = False
        self.releaseKeyboard()
        self._refresh()

    def focusNextPrevChild(self, _next: bool) -> bool:  # noqa: N802 (Qt API)
        return False if self._capturing else super().focusNextPrevChild(_next)

    def focusOutEvent(self, event: QtGui.QFocusEvent) -> None:  # noqa: N802 (Qt API)
        if self._capturing:
            self._end_capture()
        super().focusOutEvent(event)

    def event(self, event: QtCore.QEvent) -> bool:  # noqa: N802 (Qt API)
        if self._capturing:
            kind = event.type()
            if kind == QtCore.QEvent.Type.ShortcutOverride:
                event.accept()
                return True
            if kind == QtCore.QEvent.Type.KeyPress and not event.isAutoRepeat():
                self._capture_key(event)
                return True
            if kind == QtCore.QEvent.Type.KeyRelease and event.nativeVirtualKey() == 0x2C:
                self._capture_key(event)  # Windows sends no key-down for Print Screen
                return True
        return super().event(event)

    def _capture_key(self, event: QtGui.QKeyEvent) -> None:
        if event.key() == QtCore.Qt.Key.Key_Escape:
            self._end_capture()
            return
        modifiers = 0
        for qt_modifier, flag in (
            (QtCore.Qt.KeyboardModifier.ControlModifier, windows.MOD_CONTROL),
            (QtCore.Qt.KeyboardModifier.AltModifier, windows.MOD_ALT),
            (QtCore.Qt.KeyboardModifier.ShiftModifier, windows.MOD_SHIFT),
            (QtCore.Qt.KeyboardModifier.MetaModifier, windows.MOD_WIN),
        ):
            if event.modifiers() & qt_modifier:
                modifiers |= flag
        virtual_key = int(event.nativeVirtualKey())
        if virtual_key == 0 or virtual_key in windows.MODIFIER_VIRTUAL_KEYS:
            held = windows.format_hotkey(modifiers, 0, "").rstrip("+")
            self._refresh(held)
            return
        shortcut = windows.format_hotkey(modifiers, virtual_key)
        self._shortcut = shortcut
        self._end_capture()
        self.shortcut_changed.emit(shortcut)


class Waveform(QtWidgets.QWidget):
    """Microphone meter: driven by real input level, never simulated speech."""

    def __init__(self, bars: int = 40, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(120, 40)
        self.setAccessibleName("Mikrofon ses seviyesi")
        self._bars = bars
        self._samples = [0.0] * bars
        self._recording = False

    def set_level(self, level: float) -> None:
        if not self._recording:
            return
        try:
            value = float(level)
        except (TypeError, ValueError):
            return
        if not math.isfinite(value):
            return
        self._samples = self._samples[1:] + [max(0.0, min(1.0, value))]
        self.update()

    def set_recording(self, enabled: bool) -> None:
        self._recording = enabled
        if not enabled:
            self._samples = [0.0] * self._bars
        self.update()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        p = _palette()
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        count = len(self._samples)
        pitch = self.width() / count
        bar = max(2.0, min(4.0, pitch * 0.55))
        center = self.height() / 2
        accent, mint, idle = theme.qcolor(p.accent), theme.qcolor(p.mint), theme.qcolor(p.wave_idle)
        for index, sample in enumerate(self._samples):
            height = 4.0 + (self.height() - 6) * min(1.0, math.sqrt(sample) * 1.35)
            if self._recording:
                color = QtGui.QColor(accent if sample > 0.18 else mint)
                color.setAlphaF(0.35 + 0.65 * (index + 1) / count)
            else:
                color = idle
            painter.setBrush(color)
            x = pitch * index + (pitch - bar) / 2
            painter.drawRoundedRect(QtCore.QRectF(x, center - height / 2, bar, height), bar / 2, bar / 2)
        painter.end()


class RecordButton(QtWidgets.QAbstractButton):
    """The large round start/stop control. Animates only while recording or busy."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("recordButton")
        self.setFixedSize(116, 116)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.StrongFocus)
        self._mode = "idle"
        self._phase = 0.0
        self._hover = False
        self._animation = QtCore.QVariantAnimation(self)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.setLoopCount(-1)
        self._animation.valueChanged.connect(self._tick)

    @property
    def mode(self) -> str:
        return self._mode

    def is_animating(self) -> bool:
        return self._animation.state() == QtCore.QAbstractAnimation.State.Running

    def set_mode(self, mode: str) -> None:
        mode = mode if mode in ("idle", "recording", "busy") else "idle"
        if mode == self._mode:
            return
        self._mode = mode
        self._animation.stop()
        self._phase = 0.0
        if mode != "idle":
            self._animation.setDuration(1600 if mode == "recording" else 900)
            self._animation.start()
        self.update()

    def _tick(self, value: float) -> None:
        self._phase = float(value)
        self.update()

    def enterEvent(self, event: QtCore.QEvent) -> None:  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event: QtCore.QEvent) -> None:  # noqa: N802
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def sizeHint(self) -> QtCore.QSize:  # noqa: N802
        return QtCore.QSize(116, 116)

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        p = _palette()
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        center = QtCore.QPointF(self.width() / 2, self.height() / 2)
        radius = 40.0
        recording = self._mode == "recording"
        base = theme.qcolor(p.danger if recording else p.accent)
        if self._hover and self.isEnabled() and self._mode != "busy":
            base = theme.qcolor(p.danger_hover if recording else p.accent_hover)
        if not self.isEnabled() and self._mode != "busy":
            base = theme.qcolor(p.faint)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        if recording:
            for offset in (0.0, 0.5):
                t = (self._phase + offset) % 1.0
                ring = QtGui.QColor(base)
                ring.setAlphaF(0.30 * (1 - t))
                painter.setBrush(ring)
                painter.drawEllipse(center, radius + 17 * t, radius + 17 * t)
        else:
            halo = theme.qcolor(p.mint_soft)
            painter.setBrush(halo)
            painter.drawEllipse(center, radius + 9, radius + 9)
        painter.setBrush(base)
        painter.drawEllipse(center, radius, radius)
        glyph = theme.qcolor(p.on_accent)
        if self._mode == "busy":
            track = QtGui.QColor(glyph)
            track.setAlphaF(0.25)
            pen = QtGui.QPen(track, 3)
            painter.setPen(pen)
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            arc = QtCore.QRectF(center.x() - 15, center.y() - 15, 30, 30)
            painter.drawEllipse(arc)
            pen.setColor(glyph)
            pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawArc(arc, int(-self._phase * 360 * 16), 100 * 16)
        else:
            painter.save()
            painter.translate(center.x() - 15, center.y() - 15)
            painter.scale(30 / 24, 30 / 24)
            _paint_glyph(painter, "stop" if recording else "mic", glyph)
            painter.restore()
        if self.hasFocus():
            painter.setPen(QtGui.QPen(theme.qcolor(p.focus), 2))
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            painter.drawEllipse(center, radius + 4, radius + 4)
        painter.end()


class MainWindow(QtWidgets.QMainWindow):
    record_requested = QtCore.Signal()
    cancel_requested = QtCore.Signal()
    import_requested = QtCore.Signal()
    clear_requested = QtCore.Signal()
    copy_requested = QtCore.Signal()
    save_requested = QtCore.Signal()
    settings_changed = QtCore.Signal(dict)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("T-Voice")
        self.setMinimumSize(960, 660)
        self.resize(1120, 760)
        self.setWindowIcon(logo_icon())
        self._state = "idle"
        self._applying = False
        self._raw = ""
        self._cleaned = ""
        self._selected_model = "turbo-ov"
        self._has_models = False
        self._duration = 0.0
        self._theme_mode = "system"
        self._settings_timer = QtCore.QTimer(self)
        self._settings_timer.setSingleShot(True)
        self._settings_timer.setInterval(350)
        self._settings_timer.timeout.connect(self._emit_settings)

        # Styling before the children exist is far cheaper than re-polishing them.
        self.setStyleSheet(theme.stylesheet(theme.manager().palette))
        root = QtWidgets.QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QtWidgets.QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.pages = QtWidgets.QStackedWidget()
        outer.addWidget(self._build_sidebar())
        outer.addWidget(self.pages, 1)
        self.pages.addWidget(self._build_dictation())
        self.pages.addWidget(self._build_glossary())
        self.pages.addWidget(self._build_settings())
        self.nav_buttons[0].setChecked(True)
        theme.manager().changed.connect(self._apply_theme)
        self._apply_theme(theme.manager().palette, restyle=False)
        self.apply_settings({})
        self.set_state("idle")
        self._refresh_result_controls()
        # Start in the text area, not on a nav button with a focus ring.
        self.editor.setFocus(QtCore.Qt.FocusReason.OtherFocusReason)

    # ---------------------------------------------------------------- theme
    def _apply_theme(self, palette: theme.Palette, restyle: bool = True) -> None:
        if restyle:
            self.setStyleSheet(theme.stylesheet(palette))
        colors = {"": palette.ink_soft, "nav": palette.muted, "ghost": palette.muted, "primary": palette.on_accent,
                  "segment": palette.muted}
        for button in self.findChildren(QtWidgets.QPushButton):
            glyph = button.property("glyph")
            if glyph:
                icon = _icon(str(glyph), colors.get(button.objectName(), palette.ink_soft))
                disabled = _icon(str(glyph), palette.faint)
                icon.addPixmap(disabled.pixmap(QtCore.QSize(20, 20)), QtGui.QIcon.Mode.Disabled)
                button.setIcon(icon)
        self._refresh_theme_button(palette)
        for widget in self.findChildren(QtWidgets.QWidget):
            if isinstance(widget, (LogoMark, IconTile, ToggleSwitch, Waveform, RecordButton, ComboBox)):
                widget.update()
        self._apply_title_bar(palette)

    def _apply_title_bar(self, palette: theme.Palette | None = None) -> None:
        palette = palette or theme.manager().palette
        if self.testAttribute(QtCore.Qt.WidgetAttribute.WA_WState_Created):
            windows.set_title_bar(int(self.winId()), palette.dark, palette.bg, palette.ink)

    def showEvent(self, event: QtGui.QShowEvent) -> None:  # noqa: N802
        super().showEvent(event)
        self._apply_title_bar()

    def _refresh_theme_button(self, palette: theme.Palette) -> None:
        if not hasattr(self, "theme_button"):
            return
        glyph = {"system": "monitor", "light": "sun", "dark": "moon"}[self._theme_mode]
        self.theme_button.setIcon(_icon(glyph, palette.muted))
        self.theme_button.setToolTip(f"Görünüm: {theme.MODE_LABELS[self._theme_mode]} · değiştirmek için tıkla")
        for mode, button in self.theme_segments.buttons.items():
            button.setChecked(mode == self._theme_mode)

    def _theme_chosen(self, mode: str) -> None:
        mode = theme.validate_mode(mode)
        if mode == self._theme_mode:
            self._refresh_theme_button(theme.manager().palette)
            return
        self._theme_mode = mode
        theme.manager().set_mode(mode)
        self._refresh_theme_button(theme.manager().palette)
        self._settings_updated()

    def _cycle_theme(self) -> None:
        order = theme.MODES
        self._theme_chosen(order[(order.index(self._theme_mode) + 1) % len(order)])

    # -------------------------------------------------------------- sidebar
    def _build_sidebar(self) -> QtWidgets.QWidget:
        panel = QtWidgets.QWidget()
        panel.setObjectName("sidebar")
        panel.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground, True)
        panel.setFixedWidth(232)
        layout = QtWidgets.QVBoxLayout(panel)
        layout.setContentsMargins(18, 24, 18, 18)
        layout.setSpacing(4)
        brand = QtWidgets.QHBoxLayout()
        brand.setSpacing(11)
        brand.addWidget(LogoMark(38))
        names = QtWidgets.QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(_label("T-Voice", "brand"))
        names.addWidget(_label("Yerel dikte · TR + EN", "brandTagline"))
        brand.addLayout(names, 1)
        layout.addLayout(brand)
        layout.addSpacing(30)
        section = _label("ÇALIŞMA ALANI", "navSection")
        section.setContentsMargins(6, 0, 0, 6)
        layout.addWidget(section)
        self.nav_buttons = []
        self.nav_group = QtWidgets.QButtonGroup(self)
        self.nav_group.setExclusive(True)
        for index, (title, icon) in enumerate((("Dikte", "dictation"), ("Sözlük", "book"), ("Ayarlar", "settings"))):
            button = _button(title, "nav", icon)
            button.setCheckable(True)
            button.setMinimumHeight(42)
            button.setIconSize(QtCore.QSize(18, 18))
            button.clicked.connect(lambda checked=False, page=index: self.pages.setCurrentIndex(page))
            self.nav_group.addButton(button, index)
            self.nav_buttons.append(button)
            layout.addWidget(button)
        layout.addStretch()

        privacy = QtWidgets.QFrame()
        privacy.setObjectName("privacyCard")
        privacy_layout = QtWidgets.QVBoxLayout(privacy)
        privacy_layout.setContentsMargins(14, 13, 14, 13)
        privacy_layout.setSpacing(6)
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(IconTile("lock", 26))
        top.addWidget(_label("Tamamen cihazında", "rowTitle"), 1)
        privacy_layout.addLayout(top)
        privacy_layout.addWidget(_label("Ses buluta gönderilmez, geçmiş tutulmaz.", "micro", True))
        layout.addWidget(privacy)
        layout.addSpacing(10)
        bottom = QtWidgets.QHBoxLayout()
        self.model_status = _label("YEREL MODEL", "footer")
        self.model_status.setWordWrap(True)
        bottom.addWidget(self.model_status, 1)
        self.theme_button = _button("", "ghost")
        self.theme_button.setFixedSize(34, 34)
        self.theme_button.setIconSize(QtCore.QSize(18, 18))
        self.theme_button.setAccessibleName("Görünümü değiştir")
        self.theme_button.clicked.connect(self._cycle_theme)
        bottom.addWidget(self.theme_button)
        layout.addLayout(bottom)
        return panel

    def _new_page(self, title: str, subtitle: str) -> tuple[QtWidgets.QWidget, QtWidgets.QVBoxLayout, QtWidgets.QHBoxLayout]:
        page = QtWidgets.QWidget()
        page.setObjectName("page")
        layout = QtWidgets.QVBoxLayout(page)
        layout.setContentsMargins(36, 30, 36, 18)
        layout.setSpacing(18)
        header = QtWidgets.QHBoxLayout()
        titles = QtWidgets.QVBoxLayout()
        titles.setSpacing(4)
        titles.addWidget(_label(title, "pageTitle"))
        titles.addWidget(_label(subtitle, "subtitle", True))
        header.addLayout(titles, 1)
        layout.addLayout(header)
        return page, layout, header

    # ------------------------------------------------------------- dictation
    def _build_dictation(self) -> QtWidgets.QWidget:
        page, layout, _ = self._new_page("Konuşarak yaz", "Yazacağın alana tıkla, kısayola bas, konuş. Bitirince metin oraya yazılır.")

        hero = QtWidgets.QFrame()
        hero.setObjectName("heroCard")
        hero_row = QtWidgets.QHBoxLayout(hero)
        hero_row.setContentsMargins(22, 20, 28, 20)
        hero_row.setSpacing(22)
        self.record_button = RecordButton()
        self.record_button.setAccessibleName("Kaydı başlat veya bitir")
        self.record_button.clicked.connect(self.record_requested)
        hero_row.addWidget(self.record_button, 0, QtCore.Qt.AlignmentFlag.AlignVCenter)

        texts = QtWidgets.QVBoxLayout()
        texts.setSpacing(7)
        texts.addStretch()
        self.record_badge = _label("HAZIR", "badge")
        texts.addWidget(self.record_badge, 0, QtCore.Qt.AlignmentFlag.AlignLeft)
        self._hotkey_shortcut = "F10"
        self.record_title = _label("Konuşmaya hazır", "recordTitle")
        texts.addWidget(self.record_title)
        self.record_hint = _label("Metin, seçtiğin alana yazılır.", "recordHint", True)
        texts.addWidget(self.record_hint)
        keys = QtWidgets.QHBoxLayout()
        keys.setSpacing(8)
        self.shortcut_badge = Keycap("F10")
        keys.addWidget(self.shortcut_badge)
        self.shortcut_caption = _label("ile başlat · tekrar bas, bitir", "micro")
        keys.addWidget(self.shortcut_caption)
        self.cancel_button = _button("İptal", "ghost")
        self.cancel_button.clicked.connect(self.cancel_requested)
        self.cancel_button.hide()
        keys.addWidget(self.cancel_button)
        keys.addStretch()
        texts.addSpacing(4)
        texts.addLayout(keys)
        texts.addStretch()
        hero_row.addLayout(texts, 1)

        meter = QtWidgets.QVBoxLayout()
        meter.setSpacing(6)
        meter.addStretch()
        self.waveform = Waveform()
        self.waveform.setFixedSize(250, 58)
        meter.addWidget(self.waveform, 0, QtCore.Qt.AlignmentFlag.AlignRight)
        self.elapsed_label = _label("00:00", "timer")
        self.elapsed_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignRight)
        meter.addWidget(self.elapsed_label)
        meter.addStretch()
        hero_row.addLayout(meter)
        layout.addWidget(hero)

        result_card = QtWidgets.QFrame()
        result_card.setObjectName("card")
        result_layout = QtWidgets.QVBoxLayout(result_card)
        result_layout.setContentsMargins(24, 18, 24, 18)
        result_layout.setSpacing(14)
        result_header = QtWidgets.QHBoxLayout()
        result_header.setSpacing(10)
        result_header.addWidget(_label("METİN", "cardTitle"))
        self.edit_hint = _label("Düzenleyebilirsin", "micro")
        result_header.addWidget(self.edit_hint)
        result_header.addStretch()
        tabs = Segmented([("clean", "Düzenlenmiş"), ("raw", "Ham metin")])
        self.result_tabs = tabs.group
        self.clean_tab, self.raw_tab = tabs.buttons["clean"], tabs.buttons["raw"]
        self.clean_tab.setChecked(True)
        self.result_tabs.idClicked.connect(self._switch_result)
        result_header.addWidget(tabs)
        result_layout.addLayout(result_header)
        self.editor = QtWidgets.QTextEdit()
        self.editor.setAcceptRichText(False)
        self.editor.setAccessibleName("Düzenlenebilir konuşma metni")
        self.editor.setPlaceholderText("Konuşman burada görünecek.")
        self.editor.setMinimumHeight(140)
        self.editor.document().setDocumentMargin(2)
        self.editor.textChanged.connect(self._editor_changed)
        result_layout.addWidget(self.editor, 1)
        line = QtWidgets.QFrame()
        line.setObjectName("line")
        line.setFixedHeight(1)
        result_layout.addWidget(line)
        result_footer = QtWidgets.QHBoxLayout()
        result_footer.setSpacing(8)
        self.word_count = _label("0 kelime", "micro")
        result_footer.addWidget(self.word_count)
        result_footer.addStretch()
        self.clear_button = _button("Temizle", "ghost", "trash")
        self.clear_button.clicked.connect(self.clear_requested)
        result_footer.addWidget(self.clear_button)
        self.save_button = _button(".txt kaydet", "", "save")
        self.save_button.clicked.connect(self.save_requested)
        result_footer.addWidget(self.save_button)
        self.copy_button = _button("Metni kopyala", "primary", "copy")
        self.copy_button.clicked.connect(self.copy_requested)
        result_footer.addWidget(self.copy_button)
        result_layout.addLayout(result_footer)
        layout.addWidget(result_card, 1)

        footer = QtWidgets.QHBoxLayout()
        self.status_label = _label("Hazır. Ses ve metin geçmişi tutulmaz.", "statusMessage", True)
        self.status_label.setAccessibleName("Uygulama durumu")
        footer.addWidget(self.status_label, 1)
        layout.addLayout(footer)
        return page

    # -------------------------------------------------------------- glossary
    def _build_glossary(self) -> QtWidgets.QWidget:
        page, layout, header = self._new_page("Kelime sözlüğü", "İsimler ve İngilizce terimler için tercih ettiğin yazımı ekle.")
        add_button = _button("Kelime ekle", "primary", "plus")
        add_button.clicked.connect(self._add_term)
        header.addWidget(add_button, 0, QtCore.Qt.AlignmentFlag.AlignVCenter)
        card = QtWidgets.QFrame()
        card.setObjectName("card")
        card_layout = QtWidgets.QVBoxLayout(card)
        card_layout.setContentsMargins(24, 20, 24, 20)
        card_layout.setSpacing(14)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(_label("KİŞİSEL SÖZLÜĞÜN", "cardTitle"))
        row.addStretch()
        self.term_count = _label("0 kelime", "countPill")
        row.addWidget(self.term_count)
        card_layout.addLayout(row)
        card_layout.addWidget(_label("Terimler modele ipucu olur. Alternatif yazımlar, sonuçta tercih ettiğin yazımla değiştirilir.", "muted", True))
        self.glossary_stack = QtWidgets.QStackedWidget()
        self.glossary = QtWidgets.QTableWidget(0, 2)
        self.glossary.setHorizontalHeaderLabels(["TERCİH EDİLEN YAZIM", "ALTERNATİF YAZIMLAR"])
        self.glossary.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.glossary.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeMode.Stretch)
        self.glossary.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter)
        self.glossary.verticalHeader().setVisible(False)
        self.glossary.verticalHeader().setDefaultSectionSize(46)
        self.glossary.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows)
        self.glossary.setAlternatingRowColors(True)
        self.glossary.setShowGrid(False)
        self.glossary.setAccessibleName("Kişisel kelime sözlüğü; ilk sütun tercih edilen yazım, ikinci sütun alternatif yazımlar")
        self.glossary.itemChanged.connect(self._settings_updated)
        self.glossary_stack.addWidget(self._build_glossary_empty())
        self.glossary_stack.addWidget(self.glossary)
        card_layout.addWidget(self.glossary_stack, 1)
        info = QtWidgets.QFrame()
        info.setObjectName("infoBox")
        info_layout = QtWidgets.QHBoxLayout(info)
        info_layout.setContentsMargins(14, 11, 14, 11)
        info_layout.setSpacing(12)
        info_layout.addWidget(IconTile("sparkle", 30))
        info_text = QtWidgets.QVBoxLayout()
        info_text.setSpacing(2)
        info_text.addWidget(_label("Örnek: GitHub  →  alternatif yazımlar: git hap, git hub", "rowTitle", True))
        info_text.addWidget(_label("Alternatifleri virgülle ayır. Bir hücreye çift tıklayarak düzenleyebilirsin.", "micro", True))
        info_layout.addLayout(info_text, 1)
        card_layout.addWidget(info)
        actions = QtWidgets.QHBoxLayout()
        actions.addWidget(_label("Değişiklikler bu Windows hesabına bağlı olarak şifrelenir.", "micro", True), 1)
        remove = _button("Seçileni sil", "ghost", "trash")
        remove.clicked.connect(self._remove_terms)
        actions.addWidget(remove)
        card_layout.addLayout(actions)
        layout.addWidget(card, 1)
        layout.addWidget(_label("Değişiklikler sonraki çözümlemede uygulanır. Her terimin doğru tanınacağı garanti edilemez.", "footer", True))
        return page

    def _build_glossary_empty(self) -> QtWidgets.QWidget:
        empty = QtWidgets.QWidget()
        column = QtWidgets.QVBoxLayout(empty)
        column.setSpacing(10)
        column.addStretch()
        column.addWidget(IconTile("book", 56), 0, QtCore.Qt.AlignmentFlag.AlignHCenter)
        title = _label("Henüz kelime eklemedin", "emptyTitle")
        title.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        column.addWidget(title)
        text = _label("GitHub, TypeScript ya da sık geçen isimleri ekle; model onları daha doğru yazar.", "muted", True)
        text.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        column.addWidget(text)
        first = _button("İlk kelimeyi ekle", "", "plus")
        first.clicked.connect(self._add_term)
        column.addSpacing(4)
        column.addWidget(first, 0, QtCore.Qt.AlignmentFlag.AlignHCenter)
        column.addStretch()
        return empty

    # -------------------------------------------------------------- settings
    def _setting_row(self, glyph: str, title: str, description: str, control: QtWidgets.QWidget | None) -> QtWidgets.QHBoxLayout:
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(16)
        row.addWidget(IconTile(glyph), 0, QtCore.Qt.AlignmentFlag.AlignTop)
        copy = QtWidgets.QVBoxLayout()
        copy.setSpacing(3)
        copy.addWidget(_label(title, "rowTitle"))
        copy.addWidget(_label(description, "muted", True))
        row.addLayout(copy, 1)
        if control is not None:
            row.addWidget(control, 0, QtCore.Qt.AlignmentFlag.AlignVCenter)
        return row

    def _settings_card(self, title: str) -> tuple[QtWidgets.QFrame, QtWidgets.QVBoxLayout]:
        card = QtWidgets.QFrame()
        card.setObjectName("card")
        column = QtWidgets.QVBoxLayout(card)
        column.setContentsMargins(24, 20, 24, 22)
        column.setSpacing(18)
        column.addWidget(_label(title, "cardTitle"))
        return card, column

    @staticmethod
    def _divider() -> QtWidgets.QFrame:
        line = QtWidgets.QFrame()
        line.setObjectName("line")
        line.setFixedHeight(1)
        return line

    def _build_settings(self) -> QtWidgets.QWidget:
        page, layout, _ = self._new_page("Ayarlar", "Tercihlerin otomatik kaydedilir.")
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QtWidgets.QWidget()
        cards = QtWidgets.QVBoxLayout(content)
        cards.setContentsMargins(0, 0, 8, 8)
        cards.setSpacing(16)

        appearance, column = self._settings_card("GÖRÜNÜM")
        self.theme_segments = Segmented([(mode, theme.MODE_LABELS[mode]) for mode in theme.MODES])
        for mode, button in self.theme_segments.buttons.items():
            button.setProperty("glyph", {"system": "monitor", "light": "sun", "dark": "moon"}[mode])
            button.setIconSize(QtCore.QSize(15, 15))
            button.clicked.connect(lambda checked=False, m=mode: self._theme_chosen(m))
        self.theme_segments.setAccessibleName("Görünüm")
        column.addLayout(self._setting_row("sun", "Tema", "Sistem, Windows'un açık/koyu ayarını izler.", self.theme_segments))
        cards.addWidget(appearance)

        speech, column = self._settings_card("KONUŞMA")
        self.model_combo = ComboBox()
        self.model_combo.setMinimumWidth(230)
        self.model_combo.setAccessibleName("Yerel konuşma modeli")
        self.model_combo.addItem("Model bulunamadı", "turbo-ov")
        self.model_combo.currentIndexChanged.connect(self._settings_updated)
        column.addLayout(self._setting_row("chip", "Konuşma modeli", "Turbo, Intel ekran kartını kullanır. Small daha az bellek kullanır.", self.model_combo))
        column.addWidget(self._divider())
        self.language_combo = ComboBox()
        self.language_combo.setMinimumWidth(230)
        self.language_combo.setAccessibleName("Konuşma dili")
        self.language_combo.addItem("Türkçe + İngilizce", "tr")
        self.language_combo.addItem("Otomatik dil algılama", "auto")
        self.language_combo.addItem("İngilizce", "en")
        self.language_combo.currentIndexChanged.connect(self._settings_updated)
        column.addLayout(self._setting_row("globe", "Konuşma dili", "Türkçe cümlelerde İngilizce terimleri de kullanabilirsin.", self.language_combo))
        column.addWidget(self._divider())
        self.cleanup_checkbox = ToggleSwitch("Duraksama seslerini temizle")
        self.cleanup_checkbox.setChecked(True)
        self.cleanup_checkbox.toggled.connect(self._settings_updated)
        column.addLayout(self._setting_row("sparkle", "Duraksama seslerini temizle", "‘Eee’, ‘hımm’, ‘umm’ gibi sesleri metinden çıkarır. Ham metni Dikte ekranında karşılaştırabilirsin.", self.cleanup_checkbox))
        cards.addWidget(speech)

        typing, column = self._settings_card("KISAYOL VE YAZMA")
        self.hotkey_edit = HotkeyCapture("F10")
        self.hotkey_edit.setAccessibleName("Bas konuş kısayolu")
        self.hotkey_edit.shortcut_changed.connect(self._hotkey_chosen)
        self.hotkey_reset = _button("Varsayılan", "ghost", "reset")
        self.hotkey_reset.setToolTip("Varsayılan kısayola (F10) dön")
        self.hotkey_reset.setAccessibleName("Kısayolu F10'a sıfırla")
        self.hotkey_reset.clicked.connect(lambda: self._hotkey_chosen("F10", True))
        hotkey_control = QtWidgets.QWidget()
        hotkey_box = QtWidgets.QHBoxLayout(hotkey_control)
        hotkey_box.setContentsMargins(0, 0, 0, 0)
        hotkey_box.setSpacing(6)
        hotkey_box.addWidget(self.hotkey_edit)
        hotkey_box.addWidget(self.hotkey_reset)
        column.addLayout(self._setting_row(
            "keyboard", "Bas konuş kısayolu",
            "Tıkla, sonra istediğin tuşa bas: harf, rakam, F1–F24, noktalama, sayısal tuş takımı veya medya tuşu; "
            "istersen Ctrl, Alt, Shift ya da Windows ile birleştir. Esc vazgeçer. "
            "Bazı dizüstülerde Fn tuşu donanımca eklenir; uygulama Windows'a iletilen tuşu algılar.",
            hotkey_control,
        ))
        self.hotkey_warning = _label("", "warning", True)
        self.hotkey_warning.hide()
        column.addWidget(self.hotkey_warning)
        column.addWidget(self._divider())
        self.insert_checkbox = ToggleSwitch("Kısayolla konuştuğum metni seçtiğim alana yaz")
        self.insert_checkbox.toggled.connect(self._privacy_updated)
        column.addLayout(self._setting_row(
            "cursor", "Seçtiğim alana otomatik yaz",
            "Önce yazacağın alana tıkla, kısayolunla başlatıp bitir. Kapalıysa metin yalnızca T-Voice içinde gösterilir. Hassas alanlarda kapalı tut.",
            self.insert_checkbox,
        ))
        cards.addWidget(typing)

        files, column = self._settings_card("DOSYA")
        self.import_button = _button("Ses dosyası aç", "", "upload")
        self.import_button.setToolTip("Bilgisayarındaki bir ses dosyasını yerel olarak yazıya çevir")
        self.import_button.clicked.connect(self.import_requested)
        column.addLayout(self._setting_row("file", "Dosyadan yazıya", "Kaydettiğin bir ses dosyasını cihazında çözümle (en fazla 10 dakika).", self.import_button))
        cards.addWidget(files)

        privacy, column = self._settings_card("GİZLİLİK")
        for glyph, title, detail in (
            ("shield", "İşleme tamamen cihazında", "Konuşma yerel modelle çözümlenir. T-Voice sesini bir sunucuya göndermez, kullanım analitiği toplamaz."),
            ("eye-off", "Ses ve metin geçmişi yok", "Mikrofon sesi bellekte işlenir. Metin yalnızca kaydettiğin dosyada veya yazdırdığın uygulamada kalır."),
            ("lock", "Tercihlerin şifrelenir", "Ayarlar ve sözlük Windows hesabına bağlı şifrelemeyle korunur. Metin yalnızca sen kopyaladığında panoya yazılır."),
        ):
            column.addLayout(self._setting_row(glyph, title, detail, None))
        note = QtWidgets.QFrame()
        note.setObjectName("infoBox")
        note_layout = QtWidgets.QVBoxLayout(note)
        note_layout.setContentsMargins(14, 12, 14, 12)
        note_layout.setSpacing(3)
        note_layout.addWidget(_label("Güvenliğin gerçek sınırı", "rowTitle"))
        note_layout.addWidget(_label("Hiçbir uygulama %100 güvenlik garanti edemez. İşletim sistemi belleği veya sayfa dosyası, zararlı yazılımlar, panoya kopyalanan metin ve kaydettiğin dosyalar bu korumanın dışındadır.", "muted", True))
        column.addWidget(note)
        cards.addWidget(privacy)
        cards.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        layout.addWidget(_label("Tercihler otomatik kaydedilir. Ses modelleri cihazında hazır bulunmalıdır.", "footer", True))
        return page

    # ----------------------------------------------------------- behaviour
    @QtCore.Slot()
    def _settings_updated(self, *_args: object) -> None:
        if self._applying:
            return
        current = self.model_combo.currentData()
        if current:
            self._selected_model = str(current)
        self._settings_timer.start()
        self._refresh_term_count()
        self._refresh_model_label()

    def _hotkey_chosen(self, shortcut: str, from_reset: bool = False) -> None:
        if from_reset:
            self.hotkey_edit.set_shortcut(shortcut)
        self._refresh_hotkey_warning(shortcut)
        self._settings_updated()

    def _refresh_hotkey_warning(self, shortcut: str) -> None:
        typing = windows.is_typing_key(shortcut)
        self.hotkey_warning.setVisible(typing)
        if typing:
            self.hotkey_warning.setText(
                f"Dikkat: {windows.shortcut_label(shortcut)} tek başına bir yazı/gezinme tuşu. "
                "T-Voice açıkken bu tuş diğer uygulamalarda çalışmaz; Ctrl, Alt veya Shift ile birleştirmek daha rahattır."
            )

    def _emit_settings(self) -> None:
        if not self._applying:
            self.settings_changed.emit(self.get_settings())

    def _privacy_updated(self, _checked: bool) -> None:
        if not self._applying:
            if self._state == "idle":
                self.set_state("idle")
            self._settings_timer.stop()
            self._emit_settings()

    def _refresh_term_count(self) -> None:
        count = sum(bool(self.glossary.item(row, 0) and self.glossary.item(row, 0).text().strip()) for row in range(self.glossary.rowCount()))
        self.term_count.setText(f"{count} kelime")
        self.glossary_stack.setCurrentIndex(1 if self.glossary.rowCount() else 0)

    def _refresh_model_label(self) -> None:
        name = self.model_combo.currentText()
        self.model_status.setText(name if self._has_models else "Yerel model gerekli")
        self.model_status.setToolTip(f"Yerel konuşma modeli: {name}" if self._has_models else "")

    def _add_term(self) -> None:
        self.glossary_stack.setCurrentIndex(1)
        row = self.glossary.rowCount()
        self.glossary.insertRow(row)
        self.glossary.setItem(row, 0, QtWidgets.QTableWidgetItem(""))
        self.glossary.setItem(row, 1, QtWidgets.QTableWidgetItem(""))
        self.glossary.setCurrentCell(row, 0)
        self.glossary.editItem(self.glossary.item(row, 0))

    def _remove_terms(self) -> None:
        rows = {item.row() for item in self.glossary.selectedIndexes()}
        for row in sorted(rows, reverse=True):
            self.glossary.removeRow(row)
        if rows:
            self._settings_updated()
        self._refresh_term_count()

    def _switch_result(self, index: int) -> None:
        self.editor.blockSignals(True)
        self.editor.setReadOnly(index == 1)
        self.editor.setPlainText(self._raw if index == 1 else self._cleaned)
        self.editor.blockSignals(False)
        self.editor.setAccessibleName("Ham konuşma metni" if index else "Düzenlenebilir konuşma metni")
        self.edit_hint.setText("Orijinal çözümleme" if index else "Düzenleyebilirsin")
        self._refresh_result_controls()

    def _editor_changed(self) -> None:
        if self.clean_tab.isChecked():
            self._cleaned = self.editor.toPlainText()
        self._refresh_result_controls()

    def _refresh_result_controls(self) -> None:
        text = self.editor.toPlainText()
        words = len(re.findall(r"\S+", text))
        suffix = f"  ·  {self._duration:.1f} sn ses" if self._duration else ""
        self.word_count.setText(f"{words} kelime{suffix}")
        present = bool(text.strip())
        self.copy_button.setEnabled(present)
        self.save_button.setEnabled(present)
        self.clear_button.setEnabled(bool(self._raw or self._cleaned))

    def apply_settings(self, settings: Mapping[str, object]) -> None:
        """Load preferences without generating settings_changed signals."""
        self._applying = True
        self._settings_timer.stop()
        try:
            self._selected_model = str(settings.get("model", "turbo-ov"))
            self._hotkey_shortcut = str(settings.get("hotkey", "F10"))
            self.hotkey_edit.set_shortcut(self._hotkey_shortcut)
            self._refresh_hotkey_warning(self._hotkey_shortcut)
            self.shortcut_badge.setText(windows.shortcut_label(self._hotkey_shortcut))
            index = self.model_combo.findData(self._selected_model)
            if index >= 0:
                self.model_combo.setCurrentIndex(index)
            language = self.language_combo.findData(str(settings.get("language", "tr")))
            self.language_combo.setCurrentIndex(max(0, language))
            self.cleanup_checkbox.setChecked(bool(settings.get("cleanup", True)))
            self.insert_checkbox.setChecked(bool(settings.get("auto_insert", True)))
            self._theme_mode = theme.validate_mode(settings.get("theme", "system"))
            theme.manager().set_mode(self._theme_mode)
            self._refresh_theme_button(theme.manager().palette)
            raw_terms = settings.get("terms", [])
            terms = [str(term) for term in raw_terms if str(term).strip()] if isinstance(raw_terms, (list, tuple)) else []
            replacements = settings.get("replacements", {})
            aliases: dict[str, list[str]] = {}
            if isinstance(replacements, Mapping):
                for alias, preferred in replacements.items():
                    name = str(preferred)
                    aliases.setdefault(name, []).append(str(alias))
                    if name not in terms:
                        terms.append(name)
            self.glossary.setRowCount(0)
            for name in dict.fromkeys(terms):
                row = self.glossary.rowCount()
                self.glossary.insertRow(row)
                self.glossary.setItem(row, 0, QtWidgets.QTableWidgetItem(name))
                self.glossary.setItem(row, 1, QtWidgets.QTableWidgetItem(", ".join(aliases.get(name, []))))
        finally:
            self._applying = False
        self._refresh_term_count()
        self._refresh_model_label()
        self.set_state(self._state)

    def get_settings(self) -> dict:
        terms: list[str] = []
        replacements: dict[str, str] = {}
        for row in range(self.glossary.rowCount()):
            term_item = self.glossary.item(row, 0)
            alias_item = self.glossary.item(row, 1)
            term = term_item.text().strip() if term_item else ""
            if not term:
                continue
            if term not in terms:
                terms.append(term)
            aliases = alias_item.text() if alias_item else ""
            for alias in re.split(r"[,;\n]", aliases):
                alias = alias.strip()
                if alias and alias.casefold() != term.casefold():
                    replacements[alias] = term
        return {
            "model": self._selected_model,
            "hotkey": self.hotkey_edit.shortcut() or "F10",
            "language": self.language_combo.currentData() or "tr",
            "cleanup": self.cleanup_checkbox.isChecked(),
            "auto_insert": self.insert_checkbox.isChecked(),
            "theme": self._theme_mode,
            "terms": terms,
            "replacements": replacements,
        }

    def set_models(self, models: dict[str, str]) -> None:
        self._applying = True
        self._has_models = bool(models)
        try:
            self.model_combo.clear()
            if models:
                for key, display in models.items():
                    self.model_combo.addItem(display, key)
                index = self.model_combo.findData(self._selected_model)
                self.model_combo.setCurrentIndex(max(0, index))
                self._selected_model = str(self.model_combo.currentData())
                self.model_combo.setEnabled(True)
            else:
                self.model_combo.addItem("Model bulunamadı", self._selected_model)
                self.model_combo.setEnabled(False)
        finally:
            self._applying = False
        self._refresh_model_label()

    def set_state(self, state: str, message: str = "") -> None:
        self._state = state
        recording = state == "recording"
        busy = state in ("loading", "transcribing")
        self.record_button.setEnabled(not busy)
        self.record_button.set_mode("recording" if recording else "busy" if busy else "idle")
        shortcut = windows.shortcut_label(self._hotkey_shortcut)
        self.shortcut_badge.setText(shortcut)
        self.record_button.setToolTip(f"Kaydı başlat veya bitir · {shortcut}")
        self.record_button.setText(f"Bitir · {shortcut}" if recording else f"Başlat · {shortcut}")
        self.record_button.setProperty("recording", recording)
        self.shortcut_caption.setText("ile bitir" if recording else "ile başlat · tekrar bas, bitir")
        self.cancel_button.setVisible(recording or busy)
        self.import_button.setEnabled(not recording and not busy)
        self.language_combo.setEnabled(not recording and not busy)
        self.model_combo.setEnabled(not recording and not busy and self._has_models)
        self.waveform.set_recording(recording)
        states = {
            "idle": ("HAZIR", "", "Konuşmaya hazır", "Metin, seçtiğin alana yazılır." if self.insert_checkbox.isChecked() else "Metin burada gösterilir; kopyalayıp kullanabilirsin."),
            "loading": ("HAZIRLANIYOR", "busy", "Model hazırlanıyor", "İlk kullanım için yerel model yükleniyor."),
            "recording": ("DİNLİYOR", "danger", "Konuşabilirsin", "Ses bu cihazda kalır. Bitirince metne dönüşür."),
            "transcribing": ("YAZIYA ÇEVİRİYOR", "busy", "Metnin hazırlanıyor", "Ses, cihazındaki modelle işleniyor."),
            "error": ("SORUN OLUŞTU", "danger", "Tekrar deneyebilirsin", "Aşağıdaki durum mesajını kontrol et."),
        }
        badge, tone, title, hint = states.get(state, states["idle"])
        self.record_badge.setText(badge)
        if self.record_badge.property("tone") != tone:
            self.record_badge.setProperty("tone", tone)
            self.record_badge.style().unpolish(self.record_badge)
            self.record_badge.style().polish(self.record_badge)
        self.record_title.setText(title)
        self.record_hint.setText(hint)
        if message:
            self.show_status(message, state == "error")
        if recording:
            self.set_elapsed(0)
        if busy or recording:
            self.pages.setCurrentIndex(0)
            self.nav_buttons[0].setChecked(True)

    def set_level(self, level: float) -> None:
        self.waveform.set_level(level)

    def set_elapsed(self, seconds: float) -> None:
        seconds = max(0, int(seconds))
        self.elapsed_label.setText(f"{seconds // 60:02d}:{seconds % 60:02d}")

    def set_result(self, raw: str, cleaned: str, duration: float = 0) -> None:
        self._raw = raw
        self._cleaned = cleaned
        self._duration = max(0, duration)
        self.clean_tab.setChecked(True)
        self._switch_result(0)
        self.pages.setCurrentIndex(0)
        self.nav_buttons[0].setChecked(True)

    def editor_text(self) -> str:
        """Text currently displayed, including edits; copy/export follows active tab."""
        return self.editor.toPlainText()

    def clear_result(self) -> None:
        self._raw = ""
        self._cleaned = ""
        self._duration = 0
        self.clean_tab.setChecked(True)
        self._switch_result(0)
        self.set_elapsed(0)

    def show_status(self, message: str, error: bool = False) -> None:
        self.status_label.setText(message)
        self.status_label.setProperty("error", error)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)


class RecordingIndicator(QtWidgets.QFrame):
    """Small recording controls that leave the external text field focused.

    The controller owns visibility and lifetime. This widget never activates
    itself and never infers that a recording exists from its visibility.
    """

    stop_requested = QtCore.Signal()
    cancel_requested = QtCore.Signal()

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        flags = (
            QtCore.Qt.WindowType.Tool
            | QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.WindowStaysOnTopHint
            | QtCore.Qt.WindowType.WindowDoesNotAcceptFocus
        )
        super().__init__(parent, flags)
        self.setObjectName("floatingIndicator")
        self.setWindowTitle("T-Voice kayıt göstergesi")
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.setFixedSize(520, 64)
        self.setAccessibleName("T-Voice kayıt durumu ve denetimleri")
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(12, 10, 12, 10)
        row.setSpacing(10)
        self.logo = LogoMark(32)
        row.addWidget(self.logo)
        self.dot = _label("●")
        self.dot.setFixedWidth(10)
        row.addWidget(self.dot)
        self.status_text = _label("T-Voice dinliyor", "indicatorText", True)
        row.addWidget(self.status_text, 1)
        self.waveform = Waveform(18)
        self.waveform.setFixedSize(64, 26)
        row.addWidget(self.waveform)
        self.elapsed_label = _label("00:00", "indicatorTimer")
        self.elapsed_label.setMinimumWidth(38)
        self.elapsed_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self.elapsed_label)
        self.stop_button = _button("Bitir · F10", "indicatorStop")
        self.stop_button.setIconSize(QtCore.QSize(12, 12))
        self.stop_button.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.stop_button.setToolTip("Kaydı bitir ve metne dönüştür · F10")
        self.stop_button.setAccessibleName("Kaydı bitir ve metne dönüştür")
        self.stop_button.clicked.connect(self.stop_requested)
        row.addWidget(self.stop_button)
        self.cancel_button = _button("İptal", "indicatorCancel")
        self.cancel_button.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.cancel_button.setAccessibleName("Kaydı veya çözümlemeyi iptal et")
        self.cancel_button.clicked.connect(self.cancel_requested)
        row.addWidget(self.cancel_button)
        self._dot_tone = "accent"
        theme.manager().changed.connect(self._apply_theme)
        self._apply_theme(theme.manager().palette)
        self.set_state("recording")

    def _apply_theme(self, p: theme.Palette) -> None:
        self.setStyleSheet(theme.stylesheet(p) + f"""
            QLabel#indicatorText {{ color: {p.ink}; font-size: 13px; font-weight: 600; }}
            QLabel#indicatorText[error="true"] {{ color: {p.danger}; }}
            QLabel#indicatorTimer {{ color: {p.muted}; font-size: 12px; font-weight: 600; }}
            QPushButton#indicatorStop {{ background: {p.danger}; color: {p.on_accent}; border: none; border-radius: 9px; padding: 8px 12px; font-size: 12px; font-weight: 650; }}
            QPushButton#indicatorStop:hover {{ background: {p.danger_hover}; }}
            QPushButton#indicatorCancel {{ background: transparent; color: {p.muted}; border: 1px solid {p.border_strong}; border-radius: 9px; padding: 8px 12px; font-size: 12px; }}
            QPushButton#indicatorCancel:hover {{ background: {p.surface_alt}; color: {p.ink}; }}
        """)
        self.stop_button.setIcon(_icon("stop", p.on_accent, 12))
        self._paint_dot()
        self.update()

    def _paint_dot(self) -> None:
        p = theme.manager().palette
        color = p.danger if self._dot_tone == "danger" else p.accent
        self.dot.setStyleSheet(f"color: {color}; font-size: 12px; background: transparent;")

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        p = theme.manager().palette
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setBrush(theme.qcolor(p.raised))
        painter.setPen(QtGui.QPen(theme.qcolor(p.border_strong), 1))
        painter.drawRoundedRect(QtCore.QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 18, 18)
        painter.end()

    def _resize(self, active: bool) -> None:
        """Wide with controls, compact for a short notice; stays bottom-centred."""
        width = 520 if active else 400
        if self.width() != width:
            self.setFixedSize(width, 64)
            if self.isVisible():
                self._place()

    def _place(self) -> None:
        screen = QtGui.QGuiApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            self.move(
                available.x() + (available.width() - self.width()) // 2,
                available.y() + available.height() - self.height() - 22,
            )

    def showEvent(self, event: QtGui.QShowEvent) -> None:  # noqa: N802
        self._place()
        super().showEvent(event)

    def nativeEvent(self, event_type, message):  # noqa: N802
        # MA_NOACTIVATE also prevents a mouse click on the floating controls
        # from stealing the text target, while still delivering the click.
        if bytes(event_type) == b"windows_generic_MSG":
            import ctypes.wintypes

            native_message = ctypes.wintypes.MSG.from_address(int(message))
            if native_message.message == 0x0021:  # WM_MOUSEACTIVATE
                return True, 3  # MA_NOACTIVATE
        return super().nativeEvent(event_type, message)

    def set_state(self, state: str) -> None:
        recording = state == "recording"
        active = state in ("recording", "loading", "transcribing")
        self.status_text.setProperty("error", False)
        self.status_text.style().unpolish(self.status_text)
        self.status_text.style().polish(self.status_text)
        self.status_text.setText(
            "T-Voice dinliyor" if recording else "Hazırlanıyor" if state == "loading" else "Yazıya çeviriyor" if state == "transcribing" else "T-Voice hazır"
        )
        self._resize(active)
        self.stop_button.setVisible(recording)
        self.cancel_button.setVisible(active)
        self.elapsed_label.setVisible(active)
        self.waveform.setVisible(recording)
        self.waveform.set_recording(recording)
        self._dot_tone = "danger" if recording else "accent"
        self._paint_dot()

    def set_level(self, level: float) -> None:
        self.waveform.set_level(level)

    def set_hotkey(self, shortcut: str) -> None:
        shortcut = windows.shortcut_label(shortcut)
        self.stop_button.setText(f"Bitir · {shortcut}")
        self.stop_button.setToolTip(f"Kaydı bitir ve metne dönüştür · {shortcut}")

    def show_feedback(self, message: str, error: bool = False) -> None:
        """Present a result notice without taking focus or changing visibility.

        The controller supplies a short status, never transcript content, and
        owns the duration so new recordings cannot be hidden by an old timer.
        """
        self.status_text.setText(message)
        self.status_text.setProperty("error", error)
        self.status_text.style().unpolish(self.status_text)
        self.status_text.style().polish(self.status_text)
        self._resize(False)
        self.stop_button.hide()
        self.cancel_button.hide()
        self.elapsed_label.hide()
        self.waveform.hide()
        self.waveform.set_recording(False)
        self._dot_tone = "danger" if error else "accent"
        self._paint_dot()

    def set_elapsed(self, seconds: float) -> None:
        elapsed = max(0, int(seconds))
        self.elapsed_label.setText(f"{elapsed // 60:02d}:{elapsed % 60:02d}")
