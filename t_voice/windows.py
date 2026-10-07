"""Small Win32 bridge for an explicit hotkey and clipboard-free Unicode input.

No keyboard hook is installed. The only key-state queries concern modifiers and
the chosen shortcut key. SendInput has no target-window parameter: checking the
foreground window immediately before dispatch reduces, but cannot eliminate, a
concurrent focus change by another application.
"""

from __future__ import annotations

import ctypes
import os
import re
import sys
import unicodedata

from PySide6 import QtCore, QtGui


WORD = ctypes.c_uint16
DWORD = ctypes.c_uint32
LONG = ctypes.c_int32
UINT = ctypes.c_uint32
BOOL = ctypes.c_int32
ULONG_PTR = ctypes.c_size_t
HWND = ctypes.c_void_p

WM_HOTKEY = 0x0312
MOD_NOREPEAT = 0x4000
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
VK_F10 = 0x79
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
MAX_INPUT_CHARACTERS = 50_000
re_hex = re.compile(r"[0-9A-Fa-f]{6}")


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", LONG),
        ("dy", LONG),
        ("mouseData", DWORD),
        ("dwFlags", DWORD),
        ("time", DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", WORD),
        ("wScan", WORD),
        ("dwFlags", DWORD),
        ("time", DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", DWORD), ("wParamL", WORD), ("wParamH", WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    # MOUSEINPUT is required even though we only send keys: Win32 validates the
    # complete INPUT size, which is 40 bytes on x64 and 28 bytes on x86.
    _anonymous_ = ("data",)
    _fields_ = [("type", DWORD), ("data", _INPUTUNION)]


class POINT(ctypes.Structure):
    _fields_ = [("x", LONG), ("y", LONG)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", HWND),
        ("message", UINT),
        ("wParam", ULONG_PTR),
        ("lParam", ctypes.c_ssize_t),
        ("time", DWORD),
        ("pt", POINT),
        ("lPrivate", DWORD),
    ]


def _load_user32():
    if sys.platform != "win32":
        return None
    library = ctypes.WinDLL("user32", use_last_error=True)
    library.GetForegroundWindow.argtypes = []
    library.GetForegroundWindow.restype = HWND
    library.GetWindowThreadProcessId.argtypes = [HWND, ctypes.POINTER(DWORD)]
    library.GetWindowThreadProcessId.restype = DWORD
    library.IsWindow.argtypes = [HWND]
    library.IsWindow.restype = BOOL
    library.GetAsyncKeyState.argtypes = [ctypes.c_int]
    library.GetAsyncKeyState.restype = ctypes.c_int16
    library.SendInput.argtypes = [UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    library.SendInput.restype = UINT
    library.RegisterHotKey.argtypes = [HWND, ctypes.c_int, UINT, UINT]
    library.RegisterHotKey.restype = BOOL
    library.UnregisterHotKey.argtypes = [HWND, ctypes.c_int]
    library.UnregisterHotKey.restype = BOOL
    library.MapVirtualKeyW.argtypes = [UINT, UINT]
    library.MapVirtualKeyW.restype = UINT
    return library


_user32 = _load_user32()


def _load_kernel32():
    if sys.platform != "win32":
        return None
    # A private handle: argtypes set here never leak into ctypes.windll users.
    library = ctypes.WinDLL("kernel32", use_last_error=True)
    library.GetCurrentProcess.argtypes = []
    library.GetCurrentProcess.restype = ctypes.c_void_p
    library.K32EmptyWorkingSet.argtypes = [ctypes.c_void_p]
    library.K32EmptyWorkingSet.restype = BOOL
    return library


_kernel32 = _load_kernel32()


def _load_dwmapi():
    if sys.platform != "win32":
        return None
    try:
        library = ctypes.WinDLL("dwmapi", use_last_error=True)
    except OSError:
        return None
    library.DwmSetWindowAttribute.argtypes = [HWND, DWORD, ctypes.c_void_p, DWORD]
    library.DwmSetWindowAttribute.restype = LONG
    return library


_dwmapi = _load_dwmapi()
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_USE_IMMERSIVE_DARK_MODE_OLD = 19  # Windows 10 before 20H1
DWMWA_CAPTION_COLOR = 35  # Windows 11 only
DWMWA_TEXT_COLOR = 36


def _colorref(color: str) -> int:
    value = color.lstrip("#")[:6]
    if not re_hex.fullmatch(value):
        raise ValueError("Renk #RRGGBB biçiminde olmalı.")
    red, green, blue = int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
    return red | (green << 8) | (blue << 16)


def set_title_bar(hwnd: int, dark: bool, caption: str | None = None, text: str | None = None) -> bool:
    """Match the native Windows title bar to the app theme.

    Returns True when dark/light mode was applied. Caption and text colours are
    a Windows 11 extra; older Windows ignores them without an error.
    """
    if _dwmapi is None or not hwnd:
        return False
    try:
        flag = ctypes.c_int(1 if dark else 0)
        applied = any(
            _dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(flag), ctypes.sizeof(flag)) == 0
            for attribute in (DWMWA_USE_IMMERSIVE_DARK_MODE, DWMWA_USE_IMMERSIVE_DARK_MODE_OLD)
        )
        for attribute, color in ((DWMWA_CAPTION_COLOR, caption), (DWMWA_TEXT_COLOR, text)):
            if color:
                value = DWORD(_colorref(color))
                _dwmapi.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value))
        return applied
    except (OSError, ValueError):
        return False


def trim_working_set() -> bool:
    """Hand this process's idle pages back to Windows.

    Nothing is unloaded: the model stays ready and Windows restores a page the
    moment it is touched again. Loading the GPU model leaves ~1 GB of freed but
    still resident memory behind; this is what makes the idle footprint small.
    Pages written to the page file are protected only by disk encryption.
    """
    if _kernel32 is None:
        return False
    try:
        return bool(_kernel32.K32EmptyWorkingSet(_kernel32.GetCurrentProcess()))
    except (OSError, AttributeError):
        return False


def foreground_window() -> int:
    """Return the actual foreground HWND without changing window focus."""
    if _user32 is None:
        return 0
    return int(_user32.GetForegroundWindow() or 0)


def _window_process_id(hwnd: int) -> int:
    if _user32 is None or not hwnd:
        return 0
    process_id = DWORD()
    if not _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id)):
        return 0
    return int(process_id.value)


def is_own_window(hwnd: int) -> bool:
    """Identify all windows of this process, including dialogs and overlays."""
    return bool(hwnd) and _window_process_id(hwnd) == os.getpid()


def keys_released(trigger_key: int = VK_F10) -> bool:
    """Check only shortcut/modifier state; never capture typed characters."""
    if _user32 is None:
        return True
    # Ctrl, Alt, Shift, left/right Windows and the active shortcut key. A held modifier can turn
    # otherwise ordinary text into an application action.
    keys = (0x11, 0x12, 0x10, 0x5B, 0x5C, trigger_key)
    return all(not (_user32.GetAsyncKeyState(key) & 0x8000) for key in keys)


def safe_input_text(text: str) -> str:
    """Flatten whitespace and remove control/format characters before typing.

    Emoji joiners are preserved; isolated UTF-16 surrogates and bidi controls
    are discarded. No Enter, Tab, Escape or other control input is generated.
    """
    characters: list[str] = []
    for character in text:
        if character.isspace():
            characters.append(" ")
        elif unicodedata.category(character).startswith("C"):
            if character in ("\u200c", "\u200d"):
                characters.append(character)
        else:
            characters.append(character)
    return " ".join("".join(characters).split())


def _unicode_inputs(text: str):
    encoded = text.encode("utf-16-le")
    units = [int.from_bytes(encoded[index:index + 2], "little")
             for index in range(0, len(encoded), 2)]
    events = (INPUT * (len(units) * 2))()
    for index, unit in enumerate(units):
        for offset, flags in enumerate((KEYEVENTF_UNICODE,
                                        KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)):
            event = events[index * 2 + offset]
            event.type = INPUT_KEYBOARD
            event.ki = KEYBDINPUT(0, unit, flags, 0, 0)
    return events


def insert_text(text: str, target_hwnd: int, trigger_key: int = VK_F10) -> tuple[bool, str]:
    """Type into an unchanged external foreground window, without clipboard.

    A success reports that Windows accepted the input events, not that every
    application supports Unicode input. A rejected or partial send is never
    retried automatically, because that could duplicate text.
    """
    if _user32 is None:
        return False, "Başka uygulamaya yazma yalnızca Windows'ta kullanılabilir."
    if not isinstance(text, str):
        return False, "Yazılacak metin geçersiz."
    if len(text) > MAX_INPUT_CHARACTERS:
        return False, "Metin otomatik yazma için çok uzun; T-Voice editöründe tutuldu."
    clean_text = safe_input_text(text)
    if not clean_text:
        return False, "Yazılacak bir metin yok."
    if not isinstance(target_hwnd, int) or target_hwnd <= 0:
        return False, "Hedef pencere bulunamadı; metin T-Voice editöründe tutuldu."
    if not _user32.IsWindow(target_hwnd) or not _window_process_id(target_hwnd):
        return False, "Hedef pencere kapandı; metin T-Voice editöründe tutuldu."
    if is_own_window(target_hwnd):
        return False, "Metin T-Voice editöründe hazır."
    if foreground_window() != target_hwnd:
        return False, "Etkin pencere değişti; metin T-Voice editöründe tutuldu."
    if not keys_released(trigger_key):
        return False, "Kısayol tuşlarını bırakın; metin T-Voice editöründe tutuldu."

    events = _unicode_inputs(clean_text)
    # Recheck after allocation so a slow/large conversion cannot send text to a
    # newly foregrounded window. No SetForegroundWindow or clipboard fallback.
    if foreground_window() != target_hwnd or not keys_released(trigger_key):
        return False, "Odak veya tuş durumu değişti; metin T-Voice editöründe tutuldu."
    ctypes.set_last_error(0)
    sent = int(_user32.SendInput(len(events), events, ctypes.sizeof(INPUT)))
    if sent != len(events):
        error = ctypes.get_last_error()
        detail = f" Windows hata kodu: {error}." if error else ""
        return False, (
            f"Windows metnin tamamını gönderemedi ({sent}/{len(events)} olay). "
            "Hedef uygulamanın yönetici yetkisi veya giriş kısıtlaması olabilir. "
            "Otomatik tekrar yapılmadı; metni kontrol edin." + detail
        )
    return True, "Metin etkin uygulamaya yazıldı."


class _HotkeyFilter(QtCore.QAbstractNativeEventFilter):
    def __init__(self, manager: "HotkeyManager"):
        super().__init__()
        self.manager = manager

    def nativeEventFilter(self, event_type, message):  # noqa: N802 (Qt API)
        if bytes(event_type) not in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            return False, 0
        # Shiboken VoidPtr can be false-y because its reported buffer length is
        # zero even when its address is valid. Inspect the address, not bool().
        if not self.manager.registered or message is None or int(message) == 0:
            return False, 0
        native_message = MSG.from_address(int(message))
        if (native_message.message == WM_HOTKEY
                and native_message.wParam == self.manager._hotkey_id):
            self.manager.triggered.emit()
            return True, 0
        return False, 0


_MODIFIER_NAMES = {
    "ctrl": MOD_CONTROL, "control": MOD_CONTROL,
    "alt": MOD_ALT,
    "shift": MOD_SHIFT,
    "win": MOD_WIN, "meta": MOD_WIN, "windows": MOD_WIN,
}
# Virtual keys that are only modifiers: RegisterHotKey cannot bind them alone.
MODIFIER_VIRTUAL_KEYS = frozenset({0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5})
# Keys people type or navigate with. Binding one without a modifier takes it away from every
# other application, so the settings page warns about them.
_TYPING_KEYS = (
    frozenset({0x08, 0x09, 0x0D, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E})
    | frozenset(range(0x30, 0x5B)) | frozenset(range(0x60, 0x70)) | frozenset(range(0xBA, 0xE0))
)


def _build_key_names() -> dict[int, str]:
    names = {0x70 + n: f"F{n + 1}" for n in range(24)}
    names.update({ord(c): c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"})
    names.update({0x60 + n: f"Numpad {n}" for n in range(10)})
    names.update({
        0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x13: "Pause", 0x14: "CapsLock",
        0x20: "Space", 0x21: "PageUp", 0x22: "PageDown", 0x23: "End", 0x24: "Home",
        0x25: "Left", 0x26: "Up", 0x27: "Right", 0x28: "Down", 0x2C: "PrintScreen",
        0x2D: "Insert", 0x2E: "Delete", 0x5D: "Menu", 0x6A: "Numpad Multiply",
        0x6B: "Numpad Add", 0x6D: "Numpad Subtract", 0x6E: "Numpad Decimal",
        0x6F: "Numpad Divide", 0x90: "NumLock", 0x91: "ScrollLock",
        0xA6: "BrowserBack", 0xA7: "BrowserForward", 0xAD: "VolumeMute", 0xAE: "VolumeDown",
        0xAF: "VolumeUp", 0xB0: "MediaNext", 0xB1: "MediaPrevious", 0xB2: "MediaStop",
        0xB3: "MediaPlayPause",
    })
    return names


_KEY_NAMES = _build_key_names()
_KEY_BY_NAME = {name.casefold(): vk for vk, name in _KEY_NAMES.items()}
# Qt portable-text spellings written by earlier T-Voice versions.
_KEY_BY_NAME.update({"pgup": 0x21, "pgdown": 0x22, "del": 0x2E, "ins": 0x2D, "return": 0x0D,
                     "print": 0x2C, "sysreq": 0x2C})


def key_name(virtual_key: int) -> str:
    """Stable, layout-independent name used when a shortcut is stored."""
    return _KEY_NAMES.get(virtual_key, f"VK_{virtual_key:02X}")


def format_hotkey(modifiers: int, virtual_key: int, name: str | None = None) -> str:
    parts = [label for flag, label in ((MOD_CONTROL, "Ctrl"), (MOD_ALT, "Alt"), (MOD_SHIFT, "Shift"), (MOD_WIN, "Win"))
             if modifiers & flag]
    return "+".join(parts + [key_name(virtual_key) if name is None else name])


def parse_hotkey(shortcut: str) -> tuple[int, int]:
    """Convert a stored shortcut such as ``Ctrl+Alt+F9`` into (modifiers, virtual key).

    Any single key Windows lets a program register is accepted: letters, digits, F1-F24,
    punctuation (``VK_BA``), numpad, navigation and media keys, alone or combined with
    Ctrl/Alt/Shift/Win. Modifier keys cannot be bound on their own because that would need
    a keyboard hook.
    """
    text = str(shortcut or "").strip()
    if not text or "," in text:
        raise ValueError("Tek bir kısayol tuşu seç.")
    *modifier_parts, key_part = [part.strip() for part in text.split("+")]
    modifiers = 0
    for part in modifier_parts:
        flag = _MODIFIER_NAMES.get(part.casefold())
        if flag is None:
            raise ValueError("Bu kısayol tanınmadı; tuşu yeniden seç.")
        modifiers |= flag
    folded = key_part.casefold()
    virtual_key = _KEY_BY_NAME.get(folded, 0)
    if not virtual_key and folded.startswith("vk_") and len(folded) == 5:
        try:
            virtual_key = int(folded[3:], 16)
        except ValueError:
            virtual_key = 0
    if not virtual_key or virtual_key in MODIFIER_VIRTUAL_KEYS or virtual_key > 0xFE:
        raise ValueError("Bu tuş Windows genel kısayolu olarak kullanılamıyor.")
    return modifiers, virtual_key


def is_typing_key(shortcut: str) -> bool:
    """True when the shortcut has no modifier and would take a key people type with."""
    try:
        modifiers, virtual_key = parse_hotkey(shortcut)
    except ValueError:
        return False
    return not modifiers and virtual_key in _TYPING_KEYS


def shortcut_label(shortcut: str) -> str:
    """Display text; punctuation keys appear as the user's keyboard prints them."""
    try:
        modifiers, virtual_key = parse_hotkey(shortcut)
    except ValueError:
        return str(shortcut)
    name = key_name(virtual_key)
    if name.startswith("VK_") and _user32 is not None:
        character = _user32.MapVirtualKeyW(virtual_key, 2) & 0x7FFFFFFF  # MAPVK_VK_TO_CHAR
        if character:
            name = chr(character).upper()
    return format_hotkey(modifiers, virtual_key, name)


class HotkeyManager(QtCore.QObject):
    """Register the user-chosen shortcut (F10 by default) on the Qt GUI thread without a keyboard hook."""

    triggered = QtCore.Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._hotkey_id = 0x4455
        self._filter = _HotkeyFilter(self)
        self._app = None
        self._quit_connected = False
        self.registered = False
        self.last_error = ""
        self.shortcut = "F10"
        self.virtual_key = VK_F10

    def start(self, shortcut: str = "F10") -> bool:
        if self.registered:
            if shortcut == self.shortcut:
                return True
            self.stop()
        self.shortcut = shortcut
        app = QtCore.QCoreApplication.instance()
        if _user32 is None or app is None:
            self.last_error = "Genel kısayol için çalışan bir Windows uygulaması gerekli."
            return False
        if QtCore.QThread.currentThread() != app.thread():
            self.last_error = "Genel kısayol ana uygulama iş parçacığında başlatılmalı."
            return False
        try:
            modifiers, virtual_key = parse_hotkey(shortcut)
        except ValueError as exc:
            self.last_error = str(exc)
            return False
        if not _user32.RegisterHotKey(
            None, self._hotkey_id, modifiers | MOD_NOREPEAT, virtual_key
        ):
            self.last_error = f"{shortcut_label(shortcut)} başka bir uygulama tarafından kullanılıyor olabilir."
            return False
        self._app = app
        self.registered = True
        self.virtual_key = virtual_key
        app.installNativeEventFilter(self._filter)
        if not self._quit_connected:
            app.aboutToQuit.connect(self.stop)
            self._quit_connected = True
        self.last_error = ""
        return True

    @QtCore.Slot()
    def stop(self) -> None:
        if not self.registered:
            return
        if _user32 is not None:
            _user32.UnregisterHotKey(None, self._hotkey_id)
        if self._app is not None:
            self._app.removeNativeEventFilter(self._filter)
        self.registered = False
