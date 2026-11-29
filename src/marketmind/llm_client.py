"""LiteLLM routes for the local Ollama model and optional OpenRouter models."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
from threading import Lock
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from openai import OpenAIError

from marketmind.settings import load_config


def ollama_status() -> dict:
    llm = load_config()["llm"]
    base = llm["ollama_url"].split("/api/")[0]
    try:
        with urlopen(f"{base}/api/tags", timeout=3) as response:
            models = [item.get("name") for item in json.loads(response.read().decode("utf-8")).get("models", [])]
    except (URLError, OSError, ValueError):
        return {"reachable": False, "model": llm["ollama_model"], "model_installed": False}
    return {"reachable": True, "model": llm["ollama_model"], "model_installed": llm["ollama_model"] in models}


def configured_model_status() -> dict:
    llm = load_config()["llm"]
    provider = llm["provider"]
    if provider == "ollama":
        status = ollama_status()
        return {
            **status,
            "provider": provider,
            "configured": status["reachable"] and status["model_installed"],
            "connection_tested": True,
        }
    if provider == "openrouter":
        model = str(llm.get("openrouter_model", "")).strip()
        configured = bool(os.getenv("OPENROUTER_API_KEY", "").strip() and model)
        return {
            "provider": provider,
            "model": model,
            "model_installed": configured,
            "reachable": None,
            "configured": configured,
            "connection_tested": False,
        }
    return {
        "provider": provider,
        "model": "",
        "model_installed": False,
        "reachable": False,
        "configured": False,
        "connection_tested": False,
    }


_CONNECTION_CACHE: dict[tuple[str, str], tuple[float, dict]] = {}
_CONNECTION_LOCK = Lock()
CONNECTION_TTL_SECONDS = 300
CONNECTION_FAILURE_TTL_SECONDS = 30


def _check_openrouter_connection(model: str, api_key: str) -> dict:
    """Validate the API key and model id against OpenRouter without generating any tokens."""
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
    try:
        with urlopen(Request("https://openrouter.ai/api/v1/key", headers=headers), timeout=5) as response:
            response.read()
    except HTTPError as exc:
        reason = "the API key was rejected" if exc.code in {401, 403} else f"OpenRouter returned HTTP {exc.code}"
        return {"reachable": True, "ok": False, "detail": reason}
    except (URLError, OSError, TimeoutError):
        return {"reachable": False, "ok": False, "detail": "OpenRouter could not be reached"}
    try:
        with urlopen(Request("https://openrouter.ai/api/v1/models", headers=headers), timeout=8) as response:
            model_ids = {item.get("id") for item in json.loads(response.read().decode("utf-8")).get("data", [])}
    except (HTTPError, URLError, OSError, TimeoutError, ValueError):
        return {"reachable": True, "ok": True, "detail": "key accepted; model id not verified"}
    if model_ids and model not in model_ids:
        return {"reachable": True, "ok": False, "detail": f"model '{model}' is not offered by OpenRouter"}
    return {"reachable": True, "ok": True, "detail": "connected"}


def verified_model_status() -> dict:
    """Configured-model status plus a cached live connection test for remote providers."""
    status = configured_model_status()
    if status["provider"] != "openrouter" or not status["configured"]:
        return status
    if os.getenv("MARKETMIND_SKIP_CONNECTION_CHECK") == "1":
        return status
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    key = (status["model"], sha256(api_key.encode()).hexdigest())
    now = time.monotonic()
    with _CONNECTION_LOCK:
        cached = _CONNECTION_CACHE.get(key)
        if cached and cached[0] > now:
            result = cached[1]
        else:
            result = _check_openrouter_connection(status["model"], api_key)
            ttl = CONNECTION_TTL_SECONDS if result["ok"] else CONNECTION_FAILURE_TTL_SECONDS
            _CONNECTION_CACHE[key] = (now + ttl, result)
    return {
        **status,
        "reachable": result["reachable"],
        "configured": result["ok"],
        "connection_tested": True,
        "connection_detail": result["detail"],
    }


_USAGE: ContextVar[list[dict] | None] = ContextVar("marketmind_llm_usage", default=None)


@contextmanager
def track_usage() -> Iterator[list[dict]]:
    """Collect tokens and cost for every model call made inside the block (used by the experiment harness)."""
    records: list[dict] = []
    token = _USAGE.set(records)
    try:
        yield records
    finally:
        _USAGE.reset(token)


def _record_usage(result) -> None:
    records = _USAGE.get()
    usage = getattr(result, "usage", None)
    if records is None or usage is None:
        return
    records.append(
        {
            "prompt_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
            "completion_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
            "cost": float(getattr(usage, "cost", 0) or 0),
        }
    )


def chat(
    messages: list[dict],
    *,
    provider: str | None = None,
    model: str | None = None,
    json_mode: bool = False,
    temperature: float | None = None,
) -> str:
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    from litellm import completion

    config = load_config()
    llm = config["llm"]
    routes = config.get("litellm", {}).get("routes", {})
    selected_provider = provider or llm["provider"]
    if selected_provider == "ollama":
        selected_model = model or llm["ollama_model"]
        route = routes.get("ollama", {})
        model_id = route.get("model", "ollama_chat/{model}").format(model=selected_model)
        api_base = route.get("api_base") or llm["ollama_url"].split("/api/")[0]
        kwargs = {"model": model_id, "api_base": api_base}
    elif selected_provider == "openrouter":
        selected_model = model or llm.get("openrouter_model", "")
        api_key = os.getenv("OPENROUTER_API_KEY", "")
        if not api_key or not selected_model:
            raise RuntimeError("OpenRouter requires OPENROUTER_API_KEY and OPENROUTER_MODEL.")
        route = routes.get("openrouter", {})
        model_id = route.get("model_prefix", "openrouter/") + selected_model
        kwargs = {"model": model_id, "api_key": api_key}
        if route.get("api_base"):
            kwargs["api_base"] = route["api_base"]
    else:
        raise ValueError(f"Unsupported LLM provider: {selected_provider}")

    content = ""
    finish_reason = None
    for _attempt in range(2):
        try:
            result = completion(
                **kwargs,
                messages=messages,
                temperature=float(llm.get("temperature", 0.2) if temperature is None else temperature),
                timeout=int(llm.get("timeout_seconds", 240)),
                max_tokens=int(llm.get("num_predict", 4000)),
                num_retries=2,
                response_format={"type": "json_object"} if json_mode else None,
            )
        except OpenAIError as exc:
            raise RuntimeError(f"LiteLLM provider request failed: {exc}") from exc
        choice = result.choices[0]
        _record_usage(result)
        finish_reason = getattr(choice, "finish_reason", None)
        content = choice.message.content
        if isinstance(content, str) and content.strip():
            return content.strip()
    raise RuntimeError(f"LLM provider returned an empty response (finish reason: {finish_reason}).")
