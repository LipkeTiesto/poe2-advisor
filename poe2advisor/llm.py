"""Minimal multi-provider LLM client (Gemini, OpenAI, Anthropic, Ollama) over plain HTTP.
Supports optional multimodal images via message["images"] = [(mime_type, base64_str), ...].
"""
from __future__ import annotations

import requests

PROVIDERS = ["gemini", "openai", "anthropic", "ollama"]
PROVIDER_NAMES = {
    "gemini": "Google Gemini",
    "openai": "OpenAI (ChatGPT)",
    "anthropic": "Anthropic Claude",
    "ollama": "Ollama (local)",
}


class LLMError(Exception):
    pass


def _check(r: requests.Response):
    if r.status_code >= 400:
        try:
            j = r.json()
            msg = j.get("error", {}).get("message") if isinstance(j.get("error"), dict) else j.get("error")
        except Exception:
            msg = r.text[:300]
        raise LLMError(f"HTTP {r.status_code}: {msg}")


def chat(settings, system: str, messages: list[dict], timeout: int = 180) -> str:
    """messages: [{"role": "user"|"assistant", "content": str, "images"?: [(mime, b64)]}]"""
    p, key, model = settings.provider, settings.api_key, settings.model
    if p != "ollama" and not key:
        raise LLMError("API key is not set (Settings).")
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
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            json={"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
                  "generationConfig": {"temperature": 0.4}},
            timeout=timeout)
        _check(r)
        j = r.json()
        try:
            return "".join(part.get("text", "") for part in j["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError):
            raise LLMError(f"Empty response: {str(j)[:300]}")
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
        r = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "messages": out_msgs},
            timeout=timeout)
        _check(r)
        return r.json()["choices"][0]["message"]["content"]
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
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
            json={"model": model, "system": system, "messages": out_msgs, "max_tokens": 6000},
            timeout=timeout)
        _check(r)
        return "".join(b.get("text", "") for b in r.json().get("content", []))
    if p == "ollama":
        out_msgs = [{"role": "system", "content": system}]
        for m in messages:
            msg: dict = {"role": m["role"], "content": m["content"]}
            imgs = m.get("images") or []
            if imgs:
                msg["images"] = [b64 for _, b64 in imgs]
            out_msgs.append(msg)
        r = requests.post(
            settings.ollama_url.rstrip("/") + "/api/chat",
            json={"model": model, "stream": False, "messages": out_msgs},
            timeout=timeout * 2)
        _check(r)
        return r.json()["message"]["content"]
    raise LLMError(f"Unknown provider {p}")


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
        r = requests.get(ollama_url.rstrip("/") + "/api/tags", timeout=10)
        _check(r)
        return [m["name"] for m in r.json().get("models", [])]
    return []
