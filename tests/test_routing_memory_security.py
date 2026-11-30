from pathlib import Path

import sys
from types import SimpleNamespace

import config
from core.intent_classifier import IntentClassifier
from core.memory import Memory
from core.executor import TaskExecutor
from modules.automation_module import file_operation
from security.auth import (
    is_intent_allowed,
    validate_safe_path,
    verify_enrolled_owner,
)


def test_intent_classifier_routes_local_system_action():
    result = IntentClassifier().classify("shutdown")

    assert result["intent"] == "system_control"
    assert result["entities"]["action"] == "shutdown"


def test_memory_keeps_short_term_conversation(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEMORY_DIR", tmp_path)
    memory = Memory()
    memory.remember_command("open calculator", "open_app", "Opened Calculator")

    assert memory.get_conversation_window(1) == [
        {"role": "user", "content": "open calculator"},
        {"role": "assistant", "content": "Opened Calculator"},
    ]
    reloaded = Memory()
    assert reloaded.get_recent_commands(1)[0]["command"] == "open calculator"


def test_unlisted_intents_never_dispatch():
    executor = TaskExecutor()
    executor._loaded = True
    executed = []
    executor.register(
        "unlisted_action",
        {"handler": lambda entities: executed.append(entities), "dangerous": False},
    )

    response = executor.execute({"intent": "unlisted_action", "entities": {}})

    assert "not permitted" in response
    assert executed == []
    assert is_intent_allowed("chat")
    assert not is_intent_allowed("unlisted_action")


def test_sensitive_action_requires_positive_confirmation(monkeypatch):
    monkeypatch.setattr(config, "REQUIRE_CONFIRMATION_FOR_DANGEROUS", True)
    executor = TaskExecutor()
    executor._loaded = True
    executed = []
    executor.register(
        "send_email",
        {
            "handler": lambda entities: executed.append(entities) or "sent",
            "description": "Send an email",
        },
    )
    executor.set_confirm_callback(lambda prompt: False)

    assert executor.execute(
        {"intent": "send_email", "entities": {"recipient": "person@example.com"}}
    ) == "Action cancelled."
    assert executed == []

    executor.set_confirm_callback(lambda prompt: True)
    assert executor.execute(
        {"intent": "send_email", "entities": {"recipient": "person@example.com"}}
    ) == "sent"
    assert executed == [{"recipient": "person@example.com"}]


def test_file_automation_is_dry_run_safe_until_confirmed(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "REQUIRE_CONFIRMATION_FOR_DANGEROUS", True)
    target = tmp_path / "report.txt"
    executor = TaskExecutor()
    executor._loaded = True
    executor.register(
        "file_operation",
        {
            "handler": lambda entities: file_operation(
                action=entities["action"],
                filename=entities["filename"],
            ),
            "description": "File and folder operations",
            "dangerous": True,
        },
    )
    intent = {
        "intent": "file_operation",
        "entities": {"action": "create_file", "filename": str(target)},
    }

    executor.set_confirm_callback(lambda prompt: False)
    assert executor.execute(intent) == "Action cancelled."
    assert not target.exists()

    executor.set_confirm_callback(lambda prompt: True)
    assert "created successfully" in executor.execute(intent)
    assert target.is_file()


def test_path_policy_rejects_empty_and_root_paths():
    assert validate_safe_path("")[0] is False
    ok, _ = validate_safe_path(Path(Path.cwd().anchor))
    assert not ok


def test_enrolled_face_management_requires_owner_verification(monkeypatch):
    monkeypatch.setattr(config, "FACE_AUTH_ENABLED", True)
    monkeypatch.setitem(
        sys.modules,
        "face_recognition_module",
        SimpleNamespace(
            is_trained=lambda: True,
            authenticate=lambda: {"authenticated": False, "reason": "not recognized"},
        ),
    )

    assert not verify_enrolled_owner()
