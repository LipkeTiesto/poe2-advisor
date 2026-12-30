"""GitHub Release update checker, verified downloader, and detached installer launcher."""
from __future__ import annotations

import hashlib
import logging
import os
import re
import subprocess
import urllib.parse
from pathlib import Path

import requests

from . import __version__, config
from .config import USER_AGENT

log = logging.getLogger(__name__)

REPO = "LipkeTiesto/poe2-advisor"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases/latest"
_CHUNK_SIZE = 65536


class UpdateError(Exception):
    """Raised when downloading, verifying, or launching an update fails."""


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


def is_allowed_download_url(url: str, allowed_suffixes: tuple[str, ...] = (".exe",)) -> bool:
    """Allow only HTTPS downloads from github.com or *.githubusercontent.com matching suffixes."""
    try:
        parsed = urllib.parse.urlparse(str(url or ""))
    except Exception:
        return False
    if parsed.scheme.lower() != "https":
        return False
    host = (parsed.hostname or "").lower()
    if host != "github.com" and not host.endswith(".githubusercontent.com"):
        return False
    return parsed.path.lower().endswith(tuple(s.lower() for s in allowed_suffixes))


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
        asset_name = ""
        asset_size = 0
        sha256_url = ""
        first_exe = ("", "", 0)
        for asset in data.get("assets") or []:
            raw_name = str(asset.get("name") or "")
            name = raw_name.lower()
            url = str(asset.get("browser_download_url") or "")
            size = int(asset.get("size") or 0)
            if name == "sha256sums.txt" and url:
                sha256_url = url
                continue
            if name.endswith(".exe") and url:
                if "setup" in name and not asset_name:
                    exe_url = url
                    asset_name = raw_name
                    asset_size = size
                elif not first_exe[0]:
                    first_exe = (url, raw_name, size)
        if not asset_name and first_exe[0]:
            exe_url, asset_name, asset_size = first_exe
        return {
            "available": is_newer(tag, cur),
            "latest": tag,
            "current": cur,
            "url": html_url,
            "download_url": exe_url,
            "asset_name": asset_name,
            "asset_size": asset_size,
            "sha256_url": sha256_url,
            "notes": str(data.get("body") or "").strip()[:1500],
            "is_installer": bool(asset_name.lower().endswith(".exe")),
        }
    except Exception as exc:
        log.warning("Failed to check latest GitHub release: %s", exc)
        return None


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(_CHUNK_SIZE)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def parse_sha256sums(text: str, asset_name: str) -> str:
    target = Path(asset_name or "").name.lower()
    if not target:
        return ""
    for line in str(text or "").splitlines():
        m = re.match(r"^\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", line)
        if not m:
            continue
        digest, fname = m.group(1), m.group(2)
        if Path(fname).name.lower() == target:
            return digest.lower()
    return ""


def fetch_expected_sha256(sha256_url: str, asset_name: str, timeout: int = 10) -> str:
    if not sha256_url or not asset_name or not is_allowed_download_url(sha256_url, (".txt",)):
        return ""
    try:
        r = requests.get(sha256_url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
        if r.status_code != 200:
            return ""
        return parse_sha256sums(r.text, asset_name)
    except Exception as exc:
        log.warning("Failed to fetch SHA256SUMS.txt: %s", exc)
        return ""


def _cleanup_old_updates(target_dir: Path, keep_name: str) -> None:
    """Remove older cached PoE2Advisor installer executables and stray .part files."""
    try:
        for entry in target_dir.iterdir():
            if not entry.is_file() or entry.name == keep_name:
                continue
            low = entry.name.lower()
            if low.endswith(".part") or (low.startswith("poe2advisor-setup-") and low.endswith(".exe")):
                try:
                    entry.unlink(missing_ok=True)
                except OSError:
                    pass
    except OSError:
        pass


def download_installer(
    info: dict,
    dest_dir: Path | None = None,
    on_progress=None,
    timeout: int = 120,
    require_sha256: bool = True,
) -> Path:
    url = str((info or {}).get("download_url") or "")
    if not is_allowed_download_url(url, (".exe",)):
        raise UpdateError("Invalid or unsupported installer download URL.")
    raw_name = str(info.get("asset_name") or "") or Path(urllib.parse.urlparse(url).path).name
    safe_name = Path(raw_name).name
    if not safe_name.lower().endswith(".exe"):
        tag = re.sub(r"[^A-Za-z0-9._-]", "", str(info.get("latest") or "latest")) or "latest"
        safe_name = f"PoE2Advisor-Setup-{tag}.exe"
    target_dir = Path(dest_dir) if dest_dir is not None else (config.cache_dir() / "updates")
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / safe_name
    part = target.with_name(target.name + ".part")

    sha_url = str(info.get("sha256_url") or "")
    expected_sha = ""
    if require_sha256:
        if not sha_url:
            raise UpdateError("Release is missing SHA256SUMS.txt; refusing unverified download.")
        expected_sha = fetch_expected_sha256(sha_url, safe_name)
        if not expected_sha:
            raise UpdateError("Failed to fetch or verify SHA256 checksum for installer.")
    elif sha_url:
        expected_sha = fetch_expected_sha256(sha_url, safe_name)
        if not expected_sha:
            raise UpdateError("Failed to fetch or verify SHA256 checksum for installer.")

    if target.is_file() and expected_sha and file_sha256(target) == expected_sha:
        sz = target.stat().st_size
        if on_progress:
            on_progress(sz, sz)
        return target

    downloaded = 0
    h = hashlib.sha256()
    try:
        with requests.get(url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=timeout) as r:
            if r.status_code != 200:
                raise UpdateError(f"Download failed (HTTP {r.status_code})")
            total = int(r.headers.get("Content-Length") or info.get("asset_size") or 0)
            with part.open("wb") as f:
                for chunk in r.iter_content(chunk_size=_CHUNK_SIZE):
                    if not chunk:
                        continue
                    f.write(chunk)
                    h.update(chunk)
                    downloaded += len(chunk)
                    if on_progress:
                        on_progress(downloaded, total)
        if downloaded == 0:
            raise UpdateError("Downloaded file is empty.")
        if expected_sha and h.hexdigest().lower() != expected_sha:
            raise UpdateError("SHA256 verification failed for downloaded installer.")
        os.replace(part, target)
        _cleanup_old_updates(target_dir, safe_name)
        return target
    except Exception:
        part.unlink(missing_ok=True)
        raise


def launch_installer(installer_path: Path) -> None:
    """Start the installer without any window: it waits for this process, updates the app and reopens it."""
    path = installer_path if isinstance(installer_path, Path) else Path(installer_path)
    if not path.is_file():
        raise UpdateError("Installer file not found.")
    if os.name != "nt":
        raise UpdateError("Automatic installer launch is only supported on Windows.")
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(
        [str(path), "/VERYSILENT", "/CLOSEAPPLICATIONS", "/NORESTART", f"/UPDATEPID={os.getpid()}"],
        # The installer starts the new exe: PyInstaller must not take it for a child of this one.
        env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"},
        creationflags=flags,
        close_fds=True,
    )
