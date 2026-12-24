"""Settings storage (in %APPDATA%/PoE2Advisor)."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

APP_NAME = "PoE2Advisor"
USER_AGENT = "PoE2Advisor/0.2 (personal build helper)"


def app_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    p = Path(base) / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def cache_dir() -> Path:
    p = app_dir() / "cache"
    p.mkdir(parents=True, exist_ok=True)
    return p


def manual_profile_path() -> Path:
    return app_dir() / "manual_character.json"


def goals_path() -> Path:
    return app_dir() / "goals.json"


DEFAULT_MODELS = {
    "gemini": "gemini-3.5-flash-lite",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-4-5",
    "ollama": "llama3.1",
}


@dataclass
class Settings:
    language: str = "uk"  # "uk" | "en"
    provider: str = "gemini"
    api_keys: dict = field(default_factory=dict)
    models: dict = field(default_factory=lambda: dict(DEFAULT_MODELS))
    ollama_url: str = "http://localhost:11434"
    league: str = ""
    budget_amount: float = 10.0
    budget_currency: str = "exalted"
    watch_clipboard: bool = True
    show_popup: bool = True
    watch_client_log: bool = True
    client_log_path: str = ""
    last_pob_code: str = ""
    active_source: str = "manual"  # "manual" | "oauth" | "pob"
    oauth_client_id: str = ""
    oauth_access_token: str = ""
    oauth_refresh_token: str = ""
    oauth_token_expiry: float = 0.0
    oauth_contact_email: str = ""
    oauth_last_character: str = ""

    @property
    def model(self) -> str:
        return self.models.get(self.provider) or DEFAULT_MODELS.get(self.provider, "")

    @property
    def api_key(self) -> str:
        return self.api_keys.get(self.provider, "")


def _path() -> Path:
    return app_dir() / "config.json"


def load() -> Settings:
    s = Settings()
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        for k, v in data.items():
            if hasattr(s, k):
                setattr(s, k, v)
        merged = dict(DEFAULT_MODELS)
        merged.update(s.models or {})
        s.models = merged
    except Exception:
        pass
    return s


def save(s: Settings) -> None:
    _path().write_text(json.dumps(asdict(s), ensure_ascii=False, indent=2), encoding="utf-8")
