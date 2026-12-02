"""Bounded, PII-redacted recent conversation context for campaign requests."""

from __future__ import annotations

from typing import Any

from marketmind.guardrails import redact_pii

MAX_HISTORY_MESSAGES = 12
MAX_HISTORY_CHARS = 6000


def trim_conversation_history(messages: list[dict[str, Any]]) -> tuple[list[dict[str, str]], dict[str, int]]:
    """Keep the newest complete user/assistant messages within a fixed prompt budget."""
    selected: list[dict[str, str]] = []
    used_chars = 0
    for message in reversed(messages):
        if not isinstance(message, dict) or message.get("role") not in {"user", "assistant"}:
            continue
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            continue
        content = redact_pii(content.strip())
        if len(selected) >= MAX_HISTORY_MESSAGES or used_chars + len(content) > MAX_HISTORY_CHARS:
            break
        selected.append({"role": message["role"], "content": content})
        used_chars += len(content)

    selected.reverse()
    return selected, {
        "provided_messages": len(messages),
        "retained_messages": len(selected),
        "retained_characters": used_chars,
    }
