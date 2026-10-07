"""Light and dark appearance, following Windows unless the user picks one.

Colours come from the T-Voice logo: deep forest green, warm cream and the mint
of the sound wave. This module only builds palettes and style sheets; it reads
no files and stores nothing. The user's choice is saved by the controller.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6 import QtCore, QtGui, QtWidgets

MODES = ("system", "light", "dark")
MODE_LABELS = {"system": "Sistem", "light": "Açık", "dark": "Koyu"}


@dataclass(frozen=True)
class Palette:
    name: str
    bg: str
    sidebar: str
    surface: str
    surface_alt: str
    raised: str
    border: str
    border_strong: str
    ink: str
    ink_soft: str
    muted: str
    faint: str
    accent: str
    accent_hover: str
    accent_pressed: str
    on_accent: str
    brand: str          # logo square; stays forest green in both themes
    brand_ink: str      # logo letter (cream)
    mint: str           # logo wave
    mint_soft: str      # selected / badge background
    wave_idle: str
    danger: str
    danger_hover: str
    danger_soft: str
    focus: str
    selection: str
    shadow: str

    @property
    def dark(self) -> bool:
        return self.name == "dark"


LIGHT = Palette(
    name="light",
    bg="#F5F3EC", sidebar="#EDEAE0", surface="#FFFFFF", surface_alt="#FAF8F2", raised="#FFFFFF",
    border="#E5E1D5", border_strong="#D2CDBD",
    ink="#15291F", ink_soft="#3A4D42", muted="#77837A", faint="#A5ACA2",
    accent="#1D5A40", accent_hover="#23694B", accent_pressed="#164832", on_accent="#FBF7EC",
    brand="#1D5A40", brand_ink="#F6F0DF", mint="#9ACFAA", mint_soft="#E2EFE2", wave_idle="#DAD6C8",
    danger="#B4513F", danger_hover="#C25E4B", danger_soft="#F7E5DF",
    focus="#4E9A72", selection="#D5EAD9", shadow="#1A2E2414",
)

DARK = Palette(
    name="dark",
    bg="#0F1713", sidebar="#0B120E", surface="#151F1A", surface_alt="#1A2520", raised="#1F2C25",
    border="#25342C", border_strong="#35483D",
    ink="#EEEBDF", ink_soft="#CACDC0", muted="#8E9C90", faint="#5F6E64",
    accent="#9ED7B0", accent_hover="#B4E3C2", accent_pressed="#86C79B", on_accent="#0B1E14",
    brand="#1D5A40", brand_ink="#F6F0DF", mint="#9ED7B0", mint_soft="#1D3529", wave_idle="#2C3B33",
    danger="#E2846F", danger_hover="#EC9884", danger_soft="#3A231D",
    focus="#7CC79A", selection="#24453A", shadow="#00000066",
)


def validate_mode(mode: object) -> str:
    return mode if isinstance(mode, str) and mode in MODES else "system"


def system_prefers_dark() -> bool:
    """Windows' app colour setting, as Qt reports it; light if unknown."""
    app = QtGui.QGuiApplication.instance()
    if app is None:
        return False
    try:
        return QtGui.QGuiApplication.styleHints().colorScheme() == QtCore.Qt.ColorScheme.Dark
    except AttributeError:  # Qt older than 6.5
        return False


def resolve(mode: str, prefers_dark: bool | None = None) -> Palette:
    mode = validate_mode(mode)
    if mode == "system":
        return DARK if (system_prefers_dark() if prefers_dark is None else prefers_dark) else LIGHT
    return DARK if mode == "dark" else LIGHT


def qcolor(value: str) -> QtGui.QColor:
    """#RRGGBB or #RRGGBBAA (CSS order) to QColor."""
    value = value.lstrip("#")
    if len(value) == 8:
        return QtGui.QColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16), int(value[6:8], 16))
    return QtGui.QColor("#" + value)


def qt_palette(p: Palette) -> QtGui.QPalette:
    """Native widgets (menus, dialogs, tooltips) follow the same theme."""
    pal = QtGui.QPalette()
    role = QtGui.QPalette.ColorRole
    for r, value in (
        (role.Window, p.bg), (role.WindowText, p.ink), (role.Base, p.surface),
        (role.AlternateBase, p.surface_alt), (role.Text, p.ink), (role.Button, p.surface),
        (role.ButtonText, p.ink), (role.Highlight, p.selection), (role.HighlightedText, p.ink),
        (role.ToolTipBase, p.raised), (role.ToolTipText, p.ink), (role.PlaceholderText, p.faint),
        (role.Link, p.accent), (role.BrightText, p.danger),
    ):
        pal.setColor(r, qcolor(value))
    for r in (role.WindowText, role.Text, role.ButtonText):
        pal.setColor(QtGui.QPalette.ColorGroup.Disabled, r, qcolor(p.faint))
    return pal


FONT = "'Segoe UI Variable Text', 'Segoe UI', sans-serif"
DISPLAY = "'Segoe UI Variable Display', 'Segoe UI Semibold', 'Segoe UI', sans-serif"


def stylesheet(p: Palette) -> str:
    return f"""
QMainWindow, QWidget#root {{ background: {p.bg}; color: {p.ink}; }}
QWidget {{ font-family: {FONT}; font-size: 13px; color: {p.ink}; }}
QWidget#sidebar {{ background: {p.sidebar}; border-right: 1px solid {p.border}; }}
QWidget#page {{ background: {p.bg}; }}
QLabel {{ background: transparent; }}
QLabel#brand {{ font-family: {DISPLAY}; font-size: 19px; font-weight: 700; letter-spacing: -0.3px; }}
QLabel#brandTagline {{ color: {p.muted}; font-size: 11px; }}
QLabel#navSection {{ color: {p.faint}; font-size: 10px; font-weight: 700; letter-spacing: 1.6px; }}
QLabel#pageTitle {{ font-family: {DISPLAY}; font-size: 28px; font-weight: 650; letter-spacing: -0.6px; }}
QLabel#subtitle {{ color: {p.muted}; font-size: 13px; }}
QLabel#muted {{ color: {p.muted}; font-size: 12px; }}
QLabel#micro {{ color: {p.muted}; font-size: 11px; }}
QLabel#warning {{ color: {p.danger}; font-size: 12px; }}
QLabel#sectionTitle {{ font-family: {DISPLAY}; font-size: 15px; font-weight: 600; }}
QLabel#rowTitle {{ font-size: 13px; font-weight: 600; }}
QLabel#cardTitle {{ font-family: {DISPLAY}; font-size: 12px; font-weight: 700; color: {p.muted}; letter-spacing: 1.2px; }}
QLabel#recordTitle {{ font-family: {DISPLAY}; font-size: 26px; font-weight: 650; letter-spacing: -0.5px; }}
QLabel#recordHint {{ font-size: 13px; color: {p.muted}; }}
QLabel#timer {{ font-family: {DISPLAY}; font-size: 30px; font-weight: 300; color: {p.ink_soft}; letter-spacing: 1px; }}
QLabel#keycap {{ border: 1px solid {p.border_strong}; border-bottom: 2px solid {p.border_strong}; border-radius: 6px; padding: 2px 8px; color: {p.ink_soft}; font-size: 11px; font-weight: 600; background: {p.surface_alt}; }}
QLabel#badge {{ color: {p.accent}; background: {p.mint_soft}; border-radius: 10px; padding: 4px 11px; font-size: 10px; font-weight: 700; letter-spacing: 1.2px; }}
QLabel#badge[tone="danger"] {{ color: {p.danger}; background: {p.danger_soft}; }}
QLabel#badge[tone="busy"] {{ color: {p.ink_soft}; background: {p.surface_alt}; }}
QLabel#countPill {{ color: {p.ink_soft}; background: {p.surface_alt}; border: 1px solid {p.border}; border-radius: 10px; padding: 3px 10px; font-size: 11px; font-weight: 600; }}
QLabel#footer {{ color: {p.faint}; font-size: 11px; }}
QLabel#statusMessage {{ color: {p.muted}; font-size: 12px; }}
QLabel#statusMessage[error="true"] {{ color: {p.danger}; }}
QLabel#emptyTitle {{ font-family: {DISPLAY}; font-size: 16px; font-weight: 600; }}
QFrame#card {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 18px; }}
QFrame#heroCard {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 22px; }}
QFrame#line {{ background: {p.border}; border: none; max-height: 1px; }}
QFrame#infoBox {{ background: {p.surface_alt}; border: 1px solid {p.border}; border-radius: 12px; }}
QFrame#privacyCard {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 14px; }}
QFrame#segmented {{ background: {p.surface_alt}; border: 1px solid {p.border}; border-radius: 10px; }}
QFrame#statusBar {{ background: transparent; }}
QPushButton {{ border: 1px solid {p.border_strong}; background: {p.surface}; border-radius: 10px; padding: 9px 16px; font-weight: 600; color: {p.ink}; }}
QPushButton:hover {{ background: {p.surface_alt}; border-color: {p.faint}; }}
QPushButton:pressed {{ background: {p.mint_soft}; }}
QPushButton:focus {{ border: 2px solid {p.focus}; }}
QPushButton:disabled {{ color: {p.faint}; border-color: {p.border}; background: {p.surface_alt}; }}
QPushButton#primary {{ background: {p.accent}; color: {p.on_accent}; border: 1px solid {p.accent}; padding: 10px 20px; }}
QPushButton#primary:hover {{ background: {p.accent_hover}; border-color: {p.accent_hover}; }}
QPushButton#primary:pressed {{ background: {p.accent_pressed}; }}
QPushButton#primary:disabled {{ color: {p.faint}; background: {p.surface_alt}; border-color: {p.border}; }}
QPushButton#nav {{ background: transparent; border: none; border-radius: 10px; text-align: left; padding: 10px 14px; color: {p.muted}; font-size: 13px; font-weight: 500; }}
QPushButton#nav:hover {{ background: {p.surface_alt}; color: {p.ink}; }}
QPushButton#nav:checked {{ background: {p.surface}; color: {p.ink}; font-weight: 650; border: 1px solid {p.border}; }}
QPushButton#nav:focus {{ border: 2px solid {p.focus}; }}
QPushButton#ghost {{ border: 1px solid transparent; background: transparent; color: {p.muted}; padding: 8px 12px; }}
QPushButton#ghost:hover {{ background: {p.surface_alt}; color: {p.ink}; }}
QPushButton#ghost:disabled {{ background: transparent; border-color: transparent; color: {p.faint}; }}
QPushButton#segment {{ border: none; background: transparent; border-radius: 8px; color: {p.muted}; padding: 6px 14px; font-size: 12px; font-weight: 600; }}
QPushButton#segment:hover {{ color: {p.ink}; }}
QPushButton#segment:checked {{ background: {p.surface}; color: {p.ink}; border: 1px solid {p.border}; }}
QPushButton#segment:focus {{ border: 2px solid {p.focus}; }}
QPushButton#hotkey {{ font-family: {DISPLAY}; font-size: 14px; font-weight: 600; padding: 10px 18px; background: {p.surface_alt}; border: 1px solid {p.border_strong}; border-bottom: 3px solid {p.border_strong}; border-radius: 10px; }}
QPushButton#hotkey:hover {{ border-color: {p.focus}; }}
QPushButton#hotkey[capturing="true"] {{ border: 2px solid {p.focus}; background: {p.mint_soft}; color: {p.ink}; }}
QTextEdit {{ background: transparent; border: none; color: {p.ink}; font-size: 17px; selection-background-color: {p.selection}; selection-color: {p.ink}; }}
QComboBox {{ background: {p.surface_alt}; border: 1px solid {p.border_strong}; border-radius: 10px; padding: 8px 34px 8px 12px; min-height: 18px; color: {p.ink}; font-weight: 500; }}
QComboBox:hover {{ border-color: {p.faint}; }}
QComboBox:focus {{ border: 2px solid {p.focus}; }}
QComboBox:disabled {{ color: {p.faint}; }}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox::down-arrow {{ image: none; width: 0px; height: 0px; }}
QComboBox QAbstractItemView {{ background: {p.raised}; color: {p.ink}; border: 1px solid {p.border_strong}; border-radius: 8px; selection-background-color: {p.mint_soft}; selection-color: {p.ink}; padding: 6px; outline: none; }}
QTableWidget {{ background: {p.surface}; color: {p.ink}; border: 1px solid {p.border}; border-radius: 12px; gridline-color: {p.border}; alternate-background-color: {p.surface_alt}; selection-background-color: {p.mint_soft}; selection-color: {p.ink}; font-size: 13px; }}
QTableWidget::item {{ padding: 10px 14px; border-bottom: 1px solid {p.border}; }}
QHeaderView::section {{ background: {p.surface_alt}; border: none; border-bottom: 1px solid {p.border}; padding: 11px 14px; color: {p.muted}; font-size: 10px; font-weight: 700; letter-spacing: 1.2px; }}
QTableCornerButton::section {{ background: {p.surface_alt}; border: none; }}
QLineEdit {{ background: {p.surface}; color: {p.ink}; border: 2px solid {p.focus}; border-radius: 6px; padding: 4px 6px; selection-background-color: {p.selection}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px 2px; }}
QScrollBar::handle:vertical {{ background: {p.border_strong}; min-height: 32px; border-radius: 3px; }}
QScrollBar::handle:vertical:hover {{ background: {p.faint}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ height: 0; }}
QToolTip {{ color: {p.ink}; background: {p.raised}; border: 1px solid {p.border_strong}; border-radius: 6px; padding: 6px 8px; }}
QMenu {{ background: {p.raised}; color: {p.ink}; border: 1px solid {p.border_strong}; border-radius: 10px; padding: 6px; }}
QMenu::item {{ padding: 7px 22px 7px 14px; border-radius: 6px; }}
QMenu::item:selected {{ background: {p.mint_soft}; }}
QMenu::separator {{ height: 1px; background: {p.border}; margin: 5px 8px; }}
"""


class ThemeManager(QtCore.QObject):
    """One shared theme for every window; re-emits when Windows switches."""

    changed = QtCore.Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._mode = "system"
        self._palette = resolve("system")
        self._app_palette: Palette | None = None
        hints = QtGui.QGuiApplication.styleHints() if QtGui.QGuiApplication.instance() else None
        signal = getattr(hints, "colorSchemeChanged", None)
        if signal is not None:
            signal.connect(self._system_changed)

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def palette(self) -> Palette:
        return self._palette

    def set_mode(self, mode: object) -> Palette:
        self._mode = validate_mode(mode)
        self._apply(resolve(self._mode))
        return self._palette

    def _system_changed(self, *_args: object) -> None:
        if self._mode == "system":
            self._apply(resolve("system"))

    def _apply(self, palette: Palette, force: bool = False) -> None:
        changed = palette != self._palette
        self._palette = palette
        app = QtWidgets.QApplication.instance()
        # An application-wide style sheet re-polishes every widget: only when needed.
        if app is not None and (changed or force or self._app_palette is not palette):
            self._app_palette = palette
            app.setPalette(qt_palette(palette))
            app.setStyleSheet(f"QToolTip {{ color: {palette.ink}; background: {palette.raised}; border: 1px solid {palette.border_strong}; padding: 6px 8px; }}"
                              f"QMenu {{ background: {palette.raised}; color: {palette.ink}; border: 1px solid {palette.border_strong}; padding: 6px; }}"
                              f"QMenu::item {{ padding: 7px 22px 7px 14px; }} QMenu::item:selected {{ background: {palette.mint_soft}; }}")
        if changed or force:
            self.changed.emit(palette)

    def refresh(self) -> None:
        """Re-apply the current palette (e.g. after windows were created)."""
        self._apply(resolve(self._mode), force=True)


_manager: ThemeManager | None = None


def manager() -> ThemeManager:
    global _manager
    if _manager is None:
        _manager = ThemeManager()
    return _manager


__all__ = [
    "MODES", "MODE_LABELS", "Palette", "LIGHT", "DARK", "validate_mode", "system_prefers_dark",
    "resolve", "qcolor", "qt_palette", "stylesheet", "ThemeManager", "manager",
]
