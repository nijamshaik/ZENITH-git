import json

import pytest

import config
import jarvis
import setup_wizard


def test_config_rejects_template_api_keys(monkeypatch, tmp_path):
    settings_path = tmp_path / "settings.json"
    monkeypatch.setattr(config, "SETTINGS_FILE", settings_path)
    for name in (
        "GROQ_API_KEY",
        "GEMINI_API_KEY",
        "OPENAI_API_KEY",
        "SMTP_EMAIL",
        "SMTP_PASSWORD",
    ):
        monkeypatch.setenv(name, "your_example_key_here")
        monkeypatch.setattr(config, name, getattr(config, name))

    config.reload_config()

    assert config.GROQ_API_KEY == ""
    assert config.GEMINI_API_KEY == ""
    assert config.OPENAI_API_KEY == ""
    assert config.SMTP_EMAIL == ""
    assert config.SMTP_PASSWORD == ""


def test_offline_setup_is_marked_complete(monkeypatch, tmp_path):
    settings_path = tmp_path / "settings.json"
    settings_path.write_text(
        json.dumps({"SETUP_COMPLETED": True, "FACE_AUTH_ENABLED": False}),
        encoding="utf-8",
    )
    monkeypatch.setattr(config, "SETTINGS_FILE", settings_path)
    monkeypatch.setattr(setup_wizard, "SETTINGS_FILE", settings_path)
    monkeypatch.setattr(setup_wizard, "load_settings", config.load_settings)
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")

    assert setup_wizard.is_setup_completed()


def test_legacy_offline_setup_is_accepted(monkeypatch, tmp_path):
    settings_path = tmp_path / "settings.json"
    settings_path.write_text(json.dumps({"USER_NAME": "Test User"}), encoding="utf-8")
    monkeypatch.setattr(config, "SETTINGS_FILE", settings_path)
    monkeypatch.setattr(setup_wizard, "SETTINGS_FILE", settings_path)
    monkeypatch.setattr(setup_wizard, "load_settings", config.load_settings)
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")

    assert setup_wizard.is_setup_completed()


def test_main_rejects_python_below_supported_minimum(monkeypatch):
    monkeypatch.setattr(jarvis.sys, "version_info", (3, 10))

    with pytest.raises(SystemExit, match="requires Python 3.11 or newer"):
        jarvis.main()
