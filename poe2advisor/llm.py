"""Minimal multi-provider LLM client (Gemini, OpenAI, Anthropic, Ollama) over plain HTTP.
Supports optional multimodal images via message["images"] = [(mime_type, base64_str), ...]
and automatic retries with backoff on transient errors.
"""
from __future__ import annotations

import json
import threading
import time

import requests

PROVIDERS = ["gemini", "openai", "anthropic", "ollama"]
PROVIDER_NAMES = {
    "gemini": "Google Gemini",
    "openai": "OpenAI (ChatGPT)",
    "anthropic": "Anthropic Claude",
    "ollama": "Ollama (local)",
}
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class LLMError(Exception):
    def __init__(self, message: str, status_code: int | None = None, retryable: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.retryable = retryable


class LLMCancelled(LLMError):
    def __init__(self, message: str = "Cancelled"):
        super().__init__(message, status_code=None, retryable=False)


def _ensure_utf8(r: requests.Response) -> None:
    """Override missing or RFC-2616 ISO-8859-1 fallback encoding to UTF-8.

    JSON (RFC 8259) and Server-Sent Events (text/event-stream) are always UTF-8,
    but requests defaults text/* responses without a charset parameter to
    ISO-8859-1, turning Cyrillic and Unicode punctuation into mojibake.
    """
    enc = getattr(r, "encoding", None)
    if not enc or (isinstance(enc, str) and enc.lower() in ("iso-8859-1", "latin-1", "latin1")):
        r.encoding = "utf-8"


def _check(r: requests.Response):
    _ensure_utf8(r)
    if r.status_code >= 400:
        try:
            j = r.json()
            msg = j.get("error", {}).get("message") if isinstance(j.get("error"), dict) else j.get("error")
        except Exception:
            msg = r.text[:300]
        retry_after = None
        if r.headers:
            ra = r.headers.get("Retry-After")
            if ra:
                try:
                    retry_after = float(ra)
                except ValueError:
                    retry_after = None
        err = LLMError(f"HTTP {r.status_code}: {msg}", status_code=r.status_code,
                       retryable=r.status_code in RETRYABLE_STATUS)
        err.retry_after = retry_after  # type: ignore[attr-defined]
        raise err


def _raise_event_error(ev: dict) -> None:
    """Providers report a failure in the middle of a stream as an event with HTTP 200."""
    err = ev.get("error")
    if err:
        msg = err.get("message") if isinstance(err, dict) else err
        raise LLMError(str(msg or err), retryable=True)


def _build_payload(settings, system: str, messages: list[dict], stream: bool = False) -> tuple[str, dict, dict, int]:
    """Return (url, headers, json_body, timeout_mult) for the configured provider."""
    p, key, model = settings.provider, settings.api_key, settings.model
    if p != "ollama" and not key:
        raise LLMError("API key is not set (Settings).", retryable=False)
    if p == "gemini":
        contents = []
        for m in messages:
            parts: list[dict] = [{"text": m["content"]}]
            for mime, b64 in m.get("images") or []:
                parts.append({"inline_data": {"mime_type": mime, "data": b64}})
            contents.append({
                "role": "model" if m["role"] == "assistant" else "user",
                "parts": parts,
            })
        endpoint = "streamGenerateContent?alt=sse" if stream else "generateContent"
        return (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:{endpoint}",
            {"x-goog-api-key": key, "Content-Type": "application/json"},
            {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
             "generationConfig": {"temperature": 0.4}},
            1,
        )
    if p == "openai":
        out_msgs = [{"role": "system", "content": system}]
        for m in messages:
            imgs = m.get("images") or []
            if imgs:
                content: list[dict] = [{"type": "text", "text": m["content"]}]
                for mime, b64 in imgs:
                    content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}})
                out_msgs.append({"role": m["role"], "content": content})
            else:
                out_msgs.append({"role": m["role"], "content": m["content"]})
        body: dict = {"model": model, "messages": out_msgs}
        if stream:
            body["stream"] = True
        return (
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {key}"},
            body,
            1,
        )
    if p == "anthropic":
        out_msgs = []
        for m in messages:
            imgs = m.get("images") or []
            if imgs:
                blocks: list[dict] = [
                    {"type": "image", "source": {"type": "base64", "media_type": mime, "data": b64}}
                    for mime, b64 in imgs
                ]
                blocks.append({"type": "text", "text": m["content"]})
                out_msgs.append({"role": m["role"], "content": blocks})
            else:
                out_msgs.append({"role": m["role"], "content": m["content"]})
        body = {"model": model, "system": system, "messages": out_msgs, "max_tokens": 12000}
        if stream:
            body["stream"] = True
        return (
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            body,
            1,
        )
    if p == "ollama":
        out_msgs = [{"role": "system", "content": system}]
        for m in messages:
            msg: dict = {"role": m["role"], "content": m["content"]}
            imgs = m.get("images") or []
            if imgs:
                msg["images"] = [b64 for _, b64 in imgs]
            out_msgs.append(msg)
        return (
            settings.ollama_url.rstrip("/") + "/api/chat",
            {},
            {"model": model, "stream": bool(stream), "messages": out_msgs},
            2,
        )
    raise LLMError(f"Unknown provider {p}", retryable=False)


def _chat_once(
    settings,
    system: str,
    messages: list[dict],
    timeout: int,
    cancel_event: threading.Event | None = None,
) -> str:
    if cancel_event is not None and cancel_event.is_set():
        raise LLMCancelled("Cancelled")
    p = settings.provider
    url, headers, body, mult = _build_payload(settings, system, messages, stream=False)
    kwargs: dict = {"json": body, "timeout": timeout * mult}
    if headers:
        kwargs["headers"] = headers
    r = requests.post(url, **kwargs)
    if cancel_event is not None and cancel_event.is_set():
        raise LLMCancelled("Cancelled")
    _check(r)
    j = r.json()
    if p == "gemini":
        try:
            return "".join(part.get("text", "") for part in j["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError) as exc:
            raise LLMError(f"Empty response: {str(j)[:300]}", retryable=True) from exc
    if p == "openai":
        text = j["choices"][0]["message"].get("content")
        if not text:
            raise LLMError(f"Empty response: {str(j)[:300]}", retryable=True)
        return text
    if p == "anthropic":
        return "".join(b.get("text", "") for b in j.get("content", []) if b.get("type", "text") == "text")
    if p == "ollama":
        return j["message"]["content"]
    raise LLMError(f"Unknown provider {p}", retryable=False)


def _chat_stream_once(
    settings,
    system: str,
    messages: list[dict],
    timeout: int,
    on_chunk,
    cancel_event: threading.Event | None = None,
) -> str:
    if cancel_event is not None and cancel_event.is_set():
        raise LLMCancelled("Cancelled")
    p = settings.provider
    url, headers, body, mult = _build_payload(settings, system, messages, stream=True)
    kwargs: dict = {"json": body, "timeout": timeout * mult, "stream": True}
    if headers:
        kwargs["headers"] = headers
    r = requests.post(url, **kwargs)
    chunks: list[str] = []
    with r:
        if cancel_event is not None and cancel_event.is_set():
            raise LLMCancelled("Cancelled")
        _check(r)
        for raw in r.iter_lines(decode_unicode=False):
            if cancel_event is not None and cancel_event.is_set():
                raise LLMCancelled("Cancelled")
            if not raw:
                continue
            line = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
            line = line.lstrip("\ufeff").strip()
            if not line:
                continue
            delta = ""
            if p == "ollama":
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                _raise_event_error(ev)
                delta = str(((ev.get("message") or {}).get("content")) or "")
            else:
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload or payload == "[DONE]":
                    continue
                try:
                    ev = json.loads(payload)
                except ValueError:
                    continue
                _raise_event_error(ev)
                if p == "gemini":
                    cands = ev.get("candidates") or []
                    if cands:
                        parts = ((cands[0].get("content") or {}).get("parts")) or []
                        delta = "".join(str(part.get("text") or "") for part in parts)
                elif p == "openai":
                    choices = ev.get("choices") or []
                    if choices:
                        delta = str(((choices[0].get("delta") or {}).get("content")) or "")
                elif p == "anthropic":
                    if ev.get("type") == "content_block_delta":
                        d = ev.get("delta") or {}
                        if d.get("type") == "text_delta":
                            delta = str(d.get("text") or "")
            if delta:
                chunks.append(delta)
                if on_chunk:
                    on_chunk(delta, "".join(chunks))
    full = "".join(chunks)
    if not full:
        raise LLMError("Empty streamed response", retryable=True)
    return full


def chat(
    settings,
    system: str,
    messages: list[dict],
    timeout: int = 180,
    retries: int = 2,
    on_retry=None,
    on_chunk=None,
    cancel_event: threading.Event | None = None,
) -> str:
    """messages: [{"role": "user"|"assistant", "content": str, "images"?: [(mime, b64)]}].
    Automatically retries transient failures (HTTP 429/5xx, timeout, connection errors).
    When on_chunk(delta, full_text) is supplied, streams tokens via SSE/NDJSON and does not retry after partial output.
    """
    total = max(1, 1 + int(retries))
    last_err: Exception | None = None
    for attempt in range(1, total + 1):
        if cancel_event is not None and cancel_event.is_set():
            raise LLMCancelled("Cancelled")
        emitted = False

        def _wrapped_chunk(delta: str, full: str) -> None:
            nonlocal emitted
            emitted = True
            on_chunk(delta, full)

        try:
            if on_chunk is not None:
                return _chat_stream_once(settings, system, messages, timeout, _wrapped_chunk, cancel_event=cancel_event)
            return _chat_once(settings, system, messages, timeout, cancel_event=cancel_event)
        except LLMCancelled:
            raise
        except LLMError as e:
            last_err = e
            if emitted or not e.retryable or attempt >= total:
                raise
            ra = getattr(e, "retry_after", None)
            delay = min(15.0, max(1.0, ra)) if ra else 2.0 * attempt
            if on_retry:
                on_retry(attempt + 1, total, str(e))
            if cancel_event is not None:
                if cancel_event.wait(delay):
                    raise LLMCancelled("Cancelled") from None
            else:
                time.sleep(delay)
        except (requests.Timeout, requests.ConnectionError) as e:
            last_err = LLMError(f"Network/timeout error: {e}", retryable=True)
            if emitted or attempt >= total:
                raise last_err from e
            delay = 2.0 * attempt
            if on_retry:
                on_retry(attempt + 1, total, str(last_err))
            if cancel_event is not None:
                if cancel_event.wait(delay):
                    raise LLMCancelled("Cancelled") from None
            else:
                time.sleep(delay)
    raise last_err or LLMError("Unknown LLM error")


def list_models(provider: str, key: str, ollama_url: str = "") -> list[str]:
    if provider == "gemini":
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                         headers={"x-goog-api-key": key}, params={"pageSize": 200}, timeout=20)
        _check(r)
        return sorted(m["name"].split("/", 1)[1] for m in r.json().get("models", [])
                      if "generateContent" in m.get("supportedGenerationMethods", []))
    if provider == "openai":
        r = requests.get("https://api.openai.com/v1/models",
                         headers={"Authorization": f"Bearer {key}"}, timeout=20)
        _check(r)
        return sorted(m["id"] for m in r.json().get("data", [])
                      if m["id"].startswith(("gpt", "o", "chatgpt")))
    if provider == "anthropic":
        r = requests.get("https://api.anthropic.com/v1/models",
                         headers={"x-api-key": key, "anthropic-version": "2023-06-01"}, timeout=20)
        _check(r)
        return [m["id"] for m in r.json().get("data", [])]
    if provider == "ollama":
        r = requests.get((ollama_url or "http://localhost:11434").rstrip("/") + "/api/tags", timeout=10)
        _check(r)
        return [m["name"] for m in r.json().get("models", [])]
    return []
