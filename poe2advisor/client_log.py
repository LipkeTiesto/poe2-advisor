"""Auto-detect and tail PoE2 Client.txt to track character level-ups safely."""
from __future__ import annotations

import contextlib
import ctypes
import logging
import re
import threading
import time
from pathlib import Path

from .tree import normalize_class_ascendancy

log = logging.getLogger(__name__)

LEVEL_UP_RE = re.compile(r"\]\s*:\s*([^\(\r\n:]+?)\s*\(([^)\r\n]+)\)\s+is now level\s+(\d+)\b")


def parse_level_up_line(line: str) -> tuple[str, str, int] | None:
    m = LEVEL_UP_RE.search(line)
    if not m:
        return None
    name = m.group(1).strip()
    cls = m.group(2).strip()
    try:
        lvl = int(m.group(3))
    except ValueError:
        return None
    if not name or lvl < 1 or lvl > 100:
        return None
    return name, cls, lvl


def _steam_roots() -> list[Path]:
    roots: list[Path] = []
    # Check Windows registry for SteamPath
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            val, _ = winreg.QueryValueEx(k, "SteamPath")
            if val:
                roots.append(Path(val))
    except Exception as exc:
        log.debug("Steam registry lookup skipped: %s", exc)
    for default in (r"C:\Program Files (x86)\Steam", r"C:\Steam"):
        p = Path(default)
        if p not in roots:
            roots.append(p)

    expanded: list[Path] = list(roots)
    for r in list(roots):
        vdf = r / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            try:
                txt = vdf.read_text(encoding="utf-8", errors="replace")
                for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                    lib = Path(m.group(1).replace("\\\\", "\\"))
                    if lib not in expanded:
                        expanded.append(lib)
            except Exception as exc:
                log.debug("Failed to parse Steam libraryfolders.vdf %s: %s", vdf, exc)
    return expanded


def _available_drives() -> str:
    if not hasattr(ctypes, "windll"):
        return ""
    try:
        bitmask = ctypes.windll.kernel32.GetLogicalDrives()
        drives = "".join(chr(ord("A") + i) for i in range(26) if bitmask & (1 << i))
        return drives or "CDEFGA"
    except Exception as exc:
        log.debug("GetLogicalDrives failed: %s", exc)
        return "CDEFGA"


def detect_client_log() -> Path | None:
    """Locate PoE2's logs/Client.txt across Steam libraries and standalone installs."""
    candidates: list[Path] = []
    for root in _steam_roots():
        candidates.append(root / "steamapps" / "common" / "Path of Exile 2" / "logs" / "Client.txt")
    for standalone in (
        r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2\logs\Client.txt",
        r"C:\Program Files\Grinding Gear Games\Path of Exile 2\logs\Client.txt",
    ):
        candidates.append(Path(standalone))
    for drive in _available_drives():
        candidates.append(Path(f"{drive}:\\SteamLibrary\\steamapps\\common\\Path of Exile 2\\logs\\Client.txt"))

    seen: set[str] = set()
    for p in candidates:
        key = str(p).lower()
        if key in seen:
            continue
        seen.add(key)
        with contextlib.suppress(OSError):
            if p.is_file():
                return p
    return None


def scan_recent_characters(path: Path, max_bytes: int = 512_000) -> list[dict]:
    """Scan tail of Client.txt and return unique characters ordered by most recent level-up."""
    if not path or not path.is_file():
        return []
    try:
        size = path.stat().st_size
        with path.open("rb") as f:
            if size > max_bytes:
                f.seek(size - max_bytes)
            chunk = f.read().decode("utf-8", errors="replace")
    except Exception as exc:
        log.warning("Failed to scan Client.txt %s: %s", path, exc)
        return []

    latest: dict[str, dict] = {}
    order: list[str] = []
    for line in chunk.splitlines():
        parsed = parse_level_up_line(line)
        if not parsed:
            continue
        name, cls, lvl = parsed
        key = name.lower()
        norm_cls, norm_asc = normalize_class_ascendancy(cls, "")
        prev = latest.get(key)
        if prev is None:
            latest[key] = {
                "name": name,
                "class_name": norm_cls,
                "ascendancy": norm_asc,
                "raw_class": cls,
                "level": lvl,
            }
            order.append(key)
        else:
            prev["name"] = name
            prev["class_name"] = norm_cls
            prev["ascendancy"] = norm_asc
            prev["raw_class"] = cls
            prev["level"] = max(prev["level"], lvl)
            order.remove(key)
            order.append(key)
    return [latest[k] for k in reversed(order)]


class ClientLogWatcher:
    """Tails PoE2 Client.txt on a daemon thread and invokes on_level_up for new level-up lines."""

    def __init__(self, path: Path, on_level_up, interval: float = 1.0):
        self._path = Path(path)
        self._on_level_up = on_level_up
        self._interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._offset = 0

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        try:
            self._offset = self._path.stat().st_size
        except OSError:
            self._offset = 0
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                if self._path.is_file():
                    size = self._path.stat().st_size
                    if size < self._offset:
                        # Log truncated or rotated
                        self._offset = 0
                    if size > self._offset:
                        with self._path.open("rb") as f:
                            f.seek(self._offset)
                            data = f.read()
                        # The game may still be writing the last line: leave it for the next pass.
                        data = data[:data.rfind(b"\n") + 1]
                        self._offset += len(data)
                        for line in data.decode("utf-8", errors="replace").splitlines():
                            parsed = parse_level_up_line(line)
                            if parsed:
                                self._on_level_up(*parsed)
            except Exception as exc:
                log.warning("ClientLogWatcher error: %s", exc)
            time.sleep(self._interval)
