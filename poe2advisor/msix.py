"""MSIX / Microsoft Store package runtime detection helpers."""
from __future__ import annotations

import ctypes
import functools
import logging
import os
import sys
from pathlib import Path

log = logging.getLogger(__name__)

ERROR_SUCCESS = 0
ERROR_INSUFFICIENT_BUFFER = 122
APPMODEL_ERROR_NO_PACKAGE = 15700


def _query_package_family_name(kernel32) -> str:
    """Query GetCurrentPackageFamilyName via the supplied kernel32 handle/mock."""
    try:
        length = ctypes.c_uint32(0)
        rc = kernel32.GetCurrentPackageFamilyName(ctypes.byref(length), None)
        if rc == APPMODEL_ERROR_NO_PACKAGE or rc not in (ERROR_SUCCESS, ERROR_INSUFFICIENT_BUFFER):
            return ""
        if length.value <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(length.value)
        rc = kernel32.GetCurrentPackageFamilyName(ctypes.byref(length), buf)
        if rc != ERROR_SUCCESS:
            return ""
        return str(buf.value or "").strip()
    except Exception as exc:
        log.debug("GetCurrentPackageFamilyName check failed: %s", exc)
        return ""


@functools.lru_cache(maxsize=1)
def _detect_package_family_name() -> str:
    if sys.platform != "win32" or not hasattr(ctypes, "windll"):
        return ""
    return _query_package_family_name(ctypes.windll.kernel32)


def package_family_name(kernel32=None) -> str:
    """Return the MSIX package family name when running packaged, or empty string otherwise."""
    if kernel32 is not None:
        return _query_package_family_name(kernel32)
    return _detect_package_family_name()


def clear_cache() -> None:
    """Clear cached package family name detection (used by unit tests)."""
    _detect_package_family_name.cache_clear()


def is_packaged() -> bool:
    """Return True when running inside an MSIX / Microsoft Store package identity."""
    return bool(package_family_name())


def local_state_dir(pfn: str | None = None, local_appdata: str | None = None) -> Path | None:
    """Return the unvirtualized LocalState/PoE2Advisor directory for a packaged app, or None."""
    eff_pfn = (package_family_name() if pfn is None else pfn).strip()
    eff_local = (os.environ.get("LOCALAPPDATA", "") if local_appdata is None else local_appdata).strip()
    if not eff_pfn or not eff_local:
        return None
    return Path(eff_local) / "Packages" / eff_pfn / "LocalState" / "PoE2Advisor"
