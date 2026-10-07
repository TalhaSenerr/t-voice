import json
import os
import pytest
from t_voice.storage import load_settings, save_settings, validate_settings


@pytest.mark.skipif(os.name != "nt", reason="Windows DPAPI")
def test_preferences_are_encrypted_and_roundtrip(tmp_path):
    path = tmp_path / "preferences.dpapi"
    settings = {"terms": ["private-secret-unique"], "language": "en", "auto_insert": True,
                "hotkey": "Ctrl+Alt+F9"}
    save_settings(settings, path)
    assert b"private-secret-unique" not in path.read_bytes()
    assert load_settings(path)["terms"] == settings["terms"]
    assert load_settings(path)["auto_insert"] is True
    assert load_settings(path)["hotkey"] == "Ctrl+Alt+F9"
    assert not path.with_suffix(".tmp").exists()


def test_invalid_settings_cannot_enable_insertion():
    value = validate_settings({"auto_insert": "true", "language": "xx", "model": "../../bad",
                               "terms": [None, "GitHub", "GitHub"], "replacements": {"": "x"}})
    assert value["auto_insert"] is False
    assert value["model"] == "turbo-ov"
    assert value["language"] == "tr"
    assert value["terms"] == ["GitHub"]
    assert not value["replacements"]


@pytest.mark.skipif(os.name != "nt", reason="Windows DPAPI")
def test_tampered_preferences_fail_closed(tmp_path):
    path = tmp_path / "preferences.dpapi"
    path.write_bytes(b'not a protected DPAPI blob')
    with pytest.raises(OSError):
        load_settings(path)


def test_new_settings_enable_the_requested_one_key_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert validate_settings({})["auto_insert"] is True
    assert load_settings()["auto_insert"] is True


@pytest.mark.parametrize("invalid", [None, "true", 1, 0, [], {}])
def test_explicit_invalid_insertion_settings_fail_closed(invalid):
    assert validate_settings({"auto_insert": invalid})["auto_insert"] is False


def test_settings_use_only_the_t_voice_data_directory(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert load_settings()["hotkey"] == "F10"
    assert (tmp_path / "T-Voice").is_dir()
    assert not (tmp_path / "preferences.dpapi").exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows DPAPI")
def test_previous_data_settings_migrate_without_deleting_the_backup(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    previous = tmp_path / "T-Voice" / "previous-data" / "preferences.dpapi"
    previous.parent.mkdir(parents=True)
    settings = {"model": "medium", "terms": ["PostgreSQL"], "hotkey": "Ctrl+Alt+F9",
                "auto_insert": False}
    save_settings(settings, previous)
    original = previous.read_bytes()

    migrated = load_settings()

    assert migrated == {**validate_settings(settings), "auto_insert": True}
    assert load_settings()["hotkey"] == "Ctrl+Alt+F9"
    assert previous.read_bytes() == original
    assert (tmp_path / "T-Voice" / "preferences.dpapi").is_file()
