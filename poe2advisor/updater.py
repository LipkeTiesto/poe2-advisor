"""Silent GitHub Release update checker."""
from __future__ import annotations

import re

import requests

from . import __version__
from .config import USER_AGENT

REPO = "LipkeTiesto/poe2-advisor"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases/latest"


def parse_version(v: str) -> tuple[int, ...]:
    """Extract numeric version tuple from tag/version string (e.g. 'v0.4.1-beta' -> (0, 4, 1))."""
    s = str(v or "").strip().lstrip("vV")
    m = re.match(r"^(\d+(?:\.\d+)*)", s)
    if not m:
        return (0,)
    return tuple(int(p) for p in m.group(1).split("."))


def is_newer(latest: str, current: str) -> bool:
    a = parse_version(latest)
    b = parse_version(current)
    width = max(len(a), len(b))
    a = a + (0,) * (width - len(a))
    b = b + (0,) * (width - len(b))
    return a > b


def check_latest_release(current_version: str | None = None, timeout: int = 8) -> dict | None:
    """Query GitHub latest release API; return metadata dict or None on any failure."""
    cur = current_version or __version__
    try:
        r = requests.get(
            RELEASES_API,
            headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
            timeout=timeout,
        )
        if r.status_code != 200:
            return None
        data = r.json()
        tag = str(data.get("tag_name") or "").strip()
        if not tag:
            return None
        html_url = str(data.get("html_url") or f"https://github.com/{REPO}/releases/latest")
        exe_url = html_url
        first_exe = ""
        for asset in data.get("assets") or []:
            name = str(asset.get("name") or "").lower()
            url = str(asset.get("browser_download_url") or "")
            if name.endswith(".exe") and url:
                if "setup" in name:
                    exe_url = url
                    break
                if not first_exe:
                    first_exe = url
        else:
            if first_exe:
                exe_url = first_exe
        return {
            "available": is_newer(tag, cur),
            "latest": tag,
            "current": cur,
            "url": html_url,
            "download_url": exe_url,
        }
    except Exception:
        return None
