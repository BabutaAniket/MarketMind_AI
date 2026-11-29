import json
from types import SimpleNamespace
from urllib.error import HTTPError

import litellm
import pytest
from openai import OpenAIError

from marketmind import llm_client
from marketmind.llm_client import chat, configured_model_status


def test_ollama_chat_uses_litellm_route_and_json_mode(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen3:4b")
    seen = {}

    def fake_completion(**kwargs):
        seen.update(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok":true}'))])

    monkeypatch.setattr(litellm, "completion", fake_completion)
    result = chat([{"role": "user", "content": "test"}], json_mode=True)
    assert result == '{"ok":true}'
    assert seen["model"] == "ollama_chat/qwen3:4b"
    assert seen["api_base"] == "http://localhost:11434"
    assert seen["response_format"] == {"type": "json_object"}


def test_openrouter_requires_explicit_credentials(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        chat([{"role": "user", "content": "test"}], provider="openrouter")


def test_provider_failures_are_reported_without_fallback(monkeypatch):
    def fail(**kwargs):
        raise OpenAIError("model server unavailable")

    monkeypatch.setattr(litellm, "completion", fail)
    with pytest.raises(RuntimeError, match="model server unavailable"):
        chat([{"role": "user", "content": "test"}])


def test_openrouter_status_reports_readiness_without_exposing_credentials(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openrouter")
    monkeypatch.setenv("OPENROUTER_MODEL", "test/model")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-returned")
    status = configured_model_status()
    assert status["configured"] is True
    assert status["connection_tested"] is False
    assert "test-key-not-returned" not in str(status)


def test_empty_model_reply_is_retried_then_reported_with_finish_reason(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    replies = iter(["", '{"ok":true}'])

    def fake_completion(**kwargs):
        content = next(replies)
        return SimpleNamespace(choices=[SimpleNamespace(finish_reason="length", message=SimpleNamespace(content=content))])

    monkeypatch.setattr(litellm, "completion", fake_completion)
    assert chat([{"role": "user", "content": "test"}], json_mode=True) == '{"ok":true}'

    monkeypatch.setattr(
        litellm,
        "completion",
        lambda **kwargs: SimpleNamespace(
            choices=[SimpleNamespace(finish_reason="length", message=SimpleNamespace(content=""))]
        ),
    )
    with pytest.raises(RuntimeError, match="finish reason: length"):
        chat([{"role": "user", "content": "test"}])


def _openrouter_env(monkeypatch, key="live-check-key"):
    monkeypatch.setenv("LLM_PROVIDER", "openrouter")
    monkeypatch.setenv("OPENROUTER_MODEL", "test/model")
    monkeypatch.setenv("OPENROUTER_API_KEY", key)
    monkeypatch.delenv("MARKETMIND_SKIP_CONNECTION_CHECK", raising=False)
    llm_client._CONNECTION_CACHE.clear()


class _Body:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def test_openrouter_connection_check_reports_connected(monkeypatch):
    _openrouter_env(monkeypatch)
    monkeypatch.setattr(
        llm_client,
        "urlopen",
        lambda request, timeout: _Body({"data": [{"id": "test/model"}]}),
    )
    status = llm_client.verified_model_status()
    assert status["configured"] is True and status["connection_tested"] is True
    assert "live-check-key" not in str(status)


def test_openrouter_connection_check_reports_rejected_key_and_unknown_model(monkeypatch):
    _openrouter_env(monkeypatch, key="bad-key")

    def reject(request, timeout):
        raise HTTPError(request.full_url, 401, "Unauthorized", {}, None)

    monkeypatch.setattr(llm_client, "urlopen", reject)
    status = llm_client.verified_model_status()
    assert status["configured"] is False
    assert "rejected" in status["connection_detail"]

    _openrouter_env(monkeypatch, key="other-key")
    monkeypatch.setattr(llm_client, "urlopen", lambda request, timeout: _Body({"data": [{"id": "another/model"}]}))
    status = llm_client.verified_model_status()
    assert status["configured"] is False
    assert "not offered" in status["connection_detail"]
