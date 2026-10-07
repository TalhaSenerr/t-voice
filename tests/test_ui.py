"""Theme and redesigned widgets: offscreen, no microphone, model, disk or network."""

from __future__ import annotations

import math

import pytest
from PySide6 import QtCore, QtGui, QtWidgets

from t_voice import storage, theme, ui, windows


@pytest.fixture(scope="module")
def qt_app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture(autouse=True)
def reset_theme(qt_app):
    theme.manager().set_mode("system")
    yield
    theme.manager().set_mode("system")


@pytest.fixture
def window(qt_app):
    w = ui.MainWindow()
    w.set_models({"turbo-ov": "Turbo", "small": "Small"})
    yield w
    w._settings_timer.stop()
    w.close()
    w.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.DeferredDelete)


def pump(app, ms=0):
    deadline = QtCore.QDeadlineTimer(ms)
    app.processEvents()
    while not deadline.hasExpired():
        app.processEvents()


# --- theme -------------------------------------------------------------------

@pytest.mark.parametrize("value", [None, "", "DARK", "Dark ", 5, "../dark", "system;drop", ["dark"], {"dark": 1}])
def test_invalid_theme_modes_fall_back_to_system(value):
    assert theme.validate_mode(value) == "system"


def test_resolve_follows_windows_only_in_system_mode():
    assert theme.resolve("system", prefers_dark=True) is theme.DARK
    assert theme.resolve("system", prefers_dark=False) is theme.LIGHT
    assert theme.resolve("light", prefers_dark=True) is theme.LIGHT
    assert theme.resolve("dark", prefers_dark=False) is theme.DARK
    assert theme.resolve("nonsense", prefers_dark=True) is theme.DARK  # unknown → system


def test_palettes_are_complete_and_distinct():
    for palette in (theme.LIGHT, theme.DARK):
        for value in vars(palette).values():
            if value in ("light", "dark"):
                continue
            assert QtGui.QColor.isValidColorName(value[:7]), value
    assert theme.LIGHT.bg != theme.DARK.bg and theme.LIGHT.ink != theme.DARK.ink
    assert theme.DARK.dark and not theme.LIGHT.dark


def test_qcolor_reads_css_alpha_order():
    color = theme.qcolor("#11223344")
    assert (color.red(), color.green(), color.blue(), color.alpha()) == (0x11, 0x22, 0x33, 0x44)
    assert theme.qcolor("#ABCDEF").name() == "#abcdef"


def test_stylesheet_uses_the_palette():
    light, dark = theme.stylesheet(theme.LIGHT), theme.stylesheet(theme.DARK)
    assert theme.LIGHT.bg in light and theme.DARK.bg not in light
    assert theme.DARK.bg in dark and theme.DARK.accent in dark


def test_manager_emits_only_on_real_change(qt_app):
    seen = []
    manager = theme.manager()
    manager.set_mode("light")  # "system" may already be dark on this PC
    manager.changed.connect(seen.append)
    try:
        manager.set_mode("light")
        manager.set_mode("dark")
        manager.set_mode("dark")
        manager.set_mode("light")
        assert seen == [theme.DARK, theme.LIGHT]
        assert qt_app.palette().color(QtGui.QPalette.ColorRole.Window) == theme.qcolor(theme.LIGHT.bg)
    finally:
        manager.changed.disconnect(seen.append)


# --- settings persistence ---------------------------------------------------------

@pytest.mark.parametrize("value,expected", [("dark", "dark"), ("light", "light"), ("system", "system"),
                                            ("DARK", "system"), (1, "system"), (None, "system"), ("'; rm", "system")])
def test_storage_validates_theme(value, expected):
    assert storage.validate_settings({"theme": value})["theme"] == expected


def test_storage_default_theme_is_system():
    assert storage.validate_settings({})["theme"] == "system"


def test_window_reports_and_applies_theme(window, qt_app):
    window.apply_settings({"theme": "dark"})
    assert window.get_settings()["theme"] == "dark"
    assert theme.manager().palette is theme.DARK
    assert window.theme_segments.buttons["dark"].isChecked()
    assert theme.DARK.bg in window.styleSheet()
    window.apply_settings({"theme": "<script>"})
    assert window.get_settings()["theme"] == "system"


def test_choosing_theme_saves_once_and_restyles(window, qt_app):
    emitted = []
    window.settings_changed.connect(emitted.append)
    window.apply_settings({"theme": "light"})
    window.theme_segments.buttons["dark"].click()
    window.theme_segments.buttons["dark"].click()  # same choice again: no second save
    window._settings_timer.stop()
    window._emit_settings()
    assert [s["theme"] for s in emitted] == ["dark"]
    assert theme.DARK.bg in window.styleSheet()


def test_sidebar_theme_button_cycles_all_modes(window):
    window.apply_settings({"theme": "system"})
    order = []
    for _ in range(3):
        window.theme_button.click()
        order.append(window.get_settings()["theme"])
    assert order == ["light", "dark", "system"]
    window._settings_timer.stop()


# --- widgets -------------------------------------------------------------------

def test_toggle_switch_behaves_like_a_checkbox(qt_app):
    switch = ui.ToggleSwitch("Deneme")
    toggled = []
    switch.toggled.connect(toggled.append)
    switch.click()
    switch.click()
    switch.setChecked(True)
    assert toggled == [True, False, True]
    assert switch.isChecked() and switch.accessibleName() == "Deneme"
    assert switch.hitButton(QtCore.QPoint(1, 1)) and not switch.hitButton(QtCore.QPoint(200, 200))
    switch.setEnabled(False)
    switch.click()
    assert switch.isChecked()
    switch.grab()  # paints without error in both states


def test_record_button_animates_only_while_active(qt_app):
    button = ui.RecordButton()
    assert button.mode == "idle" and not button.is_animating()
    button.set_mode("recording")
    assert button.is_animating()
    button.set_mode("busy")
    assert button.mode == "busy" and button.is_animating()
    button.set_mode("idle")
    assert not button.is_animating()
    button.set_mode("explode")
    assert button.mode == "idle" and not button.is_animating()
    for mode in ("idle", "recording", "busy"):
        button.set_mode(mode)
        assert not button.grab().isNull()
    button.set_mode("idle")


def test_window_states_drive_record_button(window):
    pressed = []
    window.record_requested.connect(lambda: pressed.append(True))
    window.record_button.click()
    assert pressed == [True]
    window.set_state("recording")
    assert window.record_button.mode == "recording" and window.record_button.is_animating()
    assert window.record_badge.text() == "DİNLİYOR" and window.record_badge.property("tone") == "danger"
    window.set_state("transcribing")
    assert window.record_button.mode == "busy" and not window.record_button.isEnabled()
    window.set_state("idle")
    assert not window.record_button.is_animating() and window.record_button.isEnabled()


@pytest.mark.parametrize("level", [float("nan"), float("inf"), -5, "loud", None])
def test_waveform_ignores_invalid_levels(qt_app, level):
    wave = ui.Waveform(8)
    wave.set_recording(True)
    wave.set_level(level)
    assert all(math.isfinite(s) and 0 <= s <= 1 for s in wave._samples)


def test_waveform_clamps_and_stays_silent_when_not_recording(qt_app):
    wave = ui.Waveform(4)
    wave.set_level(0.9)
    assert wave._samples == [0.0] * 4  # never shows activity without a recording
    wave.set_recording(True)
    wave.set_level(7.0)
    assert wave._samples[-1] == 1.0
    wave.set_recording(False)
    assert wave._samples == [0.0] * 4


def test_glossary_shows_empty_state_until_a_term_exists(window):
    assert window.glossary_stack.currentIndex() == 0
    window._add_term()
    assert window.glossary_stack.currentIndex() == 1
    window.glossary.selectRow(0)
    window._remove_terms()
    assert window.glossary_stack.currentIndex() == 0
    window.apply_settings({"terms": ["GitHub"]})
    assert window.glossary_stack.currentIndex() == 1
    assert window.term_count.text() == "1 kelime"
    window._settings_timer.stop()


def test_indicator_level_meter_and_compact_notice(qt_app):
    indicator = ui.RecordingIndicator()
    indicator.set_state("recording")
    assert indicator.width() == 520 and not indicator.waveform.isHidden()
    indicator.set_level(0.8)
    assert indicator.waveform._samples[-1] == pytest.approx(0.8)
    indicator.show_feedback("Metin yazıldı.")
    assert indicator.width() == 400 and indicator.waveform.isHidden()
    indicator.set_level(0.8)  # meter stopped: late audio callbacks change nothing
    assert indicator.waveform._samples == [0.0] * len(indicator.waveform._samples)
    theme.manager().set_mode("dark")
    assert theme.DARK.raised in indicator.styleSheet() or theme.DARK.ink in indicator.styleSheet()
    indicator.close()
    indicator.deleteLater()


def test_logo_icon_and_mark_render(qt_app):
    assert not ui.logo_icon(32).isNull()
    for palette in ("light", "dark"):
        theme.manager().set_mode(palette)
        assert not ui.LogoMark(30).grab().isNull()


# --- native title bar -----------------------------------------------------------------

class FakeDwm:
    def __init__(self, result=0):
        self.calls, self.result = [], result

    def DwmSetWindowAttribute(self, hwnd, attribute, pointer, size):
        value = ctypes_value(pointer, size)
        self.calls.append((hwnd, attribute, value))
        return self.result


def ctypes_value(pointer, size):
    import ctypes
    return ctypes.cast(pointer, ctypes.POINTER(ctypes.c_uint32)).contents.value


def test_title_bar_sets_dark_mode_and_colours(monkeypatch):
    fake = FakeDwm()
    monkeypatch.setattr(windows, "_dwmapi", fake)
    assert windows.set_title_bar(0x1234, True, "#112233", "#AABBCC") is True
    attributes = {attribute: value for _, attribute, value in fake.calls}
    assert attributes[windows.DWMWA_USE_IMMERSIVE_DARK_MODE] == 1
    assert attributes[windows.DWMWA_CAPTION_COLOR] == 0x332211  # COLORREF is BGR
    assert attributes[windows.DWMWA_TEXT_COLOR] == 0xCCBBAA
    assert all(hwnd == 0x1234 for hwnd, _, _ in fake.calls)


@pytest.mark.parametrize("caption", ["red", "#12", "#GG0000", "javascript:"])
def test_title_bar_rejects_bad_colours_without_raising(monkeypatch, caption):
    monkeypatch.setattr(windows, "_dwmapi", FakeDwm())
    assert windows.set_title_bar(0x1234, False, caption) is False


def test_title_bar_needs_window_and_dwm(monkeypatch):
    monkeypatch.setattr(windows, "_dwmapi", FakeDwm())
    assert windows.set_title_bar(0, True) is False
    monkeypatch.setattr(windows, "_dwmapi", None)
    assert windows.set_title_bar(0x1234, True) is False
    monkeypatch.setattr(windows, "_dwmapi", FakeDwm(result=-2147024809))  # E_INVALIDARG
    assert windows.set_title_bar(0x1234, True) is False
