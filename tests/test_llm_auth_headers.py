from types import SimpleNamespace

import config
from ai.llm_client import LLMClient
from setup_wizard import validate_gemini_key, validate_groq_key, validate_openai_key


def _successful_response():
    return SimpleNamespace(
        status_code=200,
        json=lambda: {"choices": [{"message": {"content": "ok"}}]},
        raise_for_status=lambda: None,
    )


def test_groq_client_uses_bearer_key(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(config, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(config, "GROQ_MODEL", "test-model")
    client = LLMClient()
    captured = {}

    def fake_post(url, **kwargs):
        captured.update(kwargs)
        return _successful_response()

    monkeypatch.setattr("ai.llm_client.requests.post", fake_post)

    assert client._groq_chat("hello") == "ok"
    assert captured["headers"]["Authorization"] == "Bearer test-groq-key"


def test_openai_compatible_client_uses_bearer_key(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(config, "OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setattr(config, "OPENAI_BASE_URL", "https://example.test/v1")
    monkeypatch.setattr(config, "OPENAI_MODEL", "test-model")
    client = LLMClient()
    captured = {}

    def fake_post(url, **kwargs):
        captured.update(kwargs)
        return _successful_response()

    monkeypatch.setattr("ai.llm_client.requests.post", fake_post)

    assert client._openai_chat("hello") == "ok"
    assert captured["headers"]["Authorization"] == "Bearer test-openai-key"


def test_gemini_rest_sends_key_in_header_not_url(monkeypatch):
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setattr(config, "GEMINI_MODEL", "test-model")
    client = LLMClient()
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return SimpleNamespace(
            json=lambda: {
                "candidates": [
                    {"content": {"parts": [{"text": "ok"}]}}
                ]
            },
            raise_for_status=lambda: None,
        )

    monkeypatch.setattr("ai.llm_client.requests.post", fake_post)

    assert client._gemini_rest("hello") == "ok"
    assert "test-gemini-key" not in captured["url"]
    assert captured["headers"]["x-goog-api-key"] == "test-gemini-key"


def test_provider_key_validators_send_credentials_in_headers(monkeypatch):
    calls = []

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return SimpleNamespace(status_code=200, text="", json=lambda: {})

    monkeypatch.setattr("requests.post", fake_post)

    assert validate_groq_key("groq-test-key")[0]
    assert validate_gemini_key("gemini-test-key")[0]
    assert validate_openai_key(
        "openai-test-key", base_url="https://example.test/v1"
    )[0]

    assert calls[0][1]["headers"]["Authorization"] == "Bearer groq-test-key"
    assert "gemini-test-key" not in calls[1][0]
    assert calls[1][1]["headers"]["x-goog-api-key"] == "gemini-test-key"
    assert calls[2][1]["headers"]["Authorization"] == "Bearer openai-test-key"
