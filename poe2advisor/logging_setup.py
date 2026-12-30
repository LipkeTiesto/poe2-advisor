"""Structured rotating file logging with secret redaction for PoE2 Advisor."""
from __future__ import annotations

import logging
import logging.handlers
import re
import sys
import threading
from pathlib import Path

from . import config

_SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"AIza[0-9A-Za-z_-]{20,}"), "[REDACTED]"),
    (re.compile(r"sk-[A-Za-z0-9_-]{16,}"), "[REDACTED]"),
    (re.compile(r"dpapi:[A-Za-z0-9+/=]{12,}"), "[REDACTED]"),
    (re.compile(r"(Bearer\s+)[^\s'\"]+", re.IGNORECASE), r"\1[REDACTED]"),
    (
        re.compile(r"((?:access_token|refresh_token|x-api-key|api_key)\s*[:=]\s*[\"']?)[^\s\"',}]+", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
]

_ORIG_EXCEPTHOOK = None
_ORIG_THREAD_EXCEPTHOOK = None
_HOOKS_INSTALLED = False
_HANDLER_TAG = "_poe2_managed"
_LOG_NAME = "poe2advisor"


def redact_secrets(text: str) -> str:
    """Scrub API keys, DPAPI blobs, Bearer tokens, and token key/value fields."""
    if not text:
        return text
    out = str(text)
    for pat, repl in _SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


class _SecretRedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            redacted = redact_secrets(rendered)
            if redacted != rendered:
                record.msg = redacted
                record.args = ()
        except Exception:
            if isinstance(record.msg, str):
                record.msg = redact_secrets(record.msg)
        if record.exc_text:
            record.exc_text = redact_secrets(record.exc_text)
        return True


def _managed_handlers() -> list[logging.Handler]:
    pkg_logger = logging.getLogger(_LOG_NAME)
    return [h for h in list(pkg_logger.handlers) if getattr(h, _HANDLER_TAG, False)]


def close_logging() -> None:
    """Flush, close, and detach managed rotating log handlers."""
    import contextlib

    pkg_logger = logging.getLogger(_LOG_NAME)
    for h in _managed_handlers():
        with contextlib.suppress(Exception):
            h.flush()
        try:
            h.close()
        finally:
            pkg_logger.removeHandler(h)


def flush_logging() -> None:
    """Flush all managed rotating log handlers."""
    import contextlib

    for h in _managed_handlers():
        with contextlib.suppress(Exception):
            h.flush()


def _install_exception_hooks() -> None:
    global _ORIG_EXCEPTHOOK, _ORIG_THREAD_EXCEPTHOOK, _HOOKS_INSTALLED
    if _HOOKS_INSTALLED:
        return
    _HOOKS_INSTALLED = True
    _ORIG_EXCEPTHOOK = sys.excepthook
    _ORIG_THREAD_EXCEPTHOOK = getattr(threading, "excepthook", None)

    def _sys_hook(exc_type, exc_value, exc_tb):
        logging.getLogger(f"{_LOG_NAME}.uncaught").error(
            "Uncaught exception", exc_info=(exc_type, exc_value, exc_tb)
        )
        if _ORIG_EXCEPTHOOK is not None:
            _ORIG_EXCEPTHOOK(exc_type, exc_value, exc_tb)

    def _thread_hook(args):
        logging.getLogger(f"{_LOG_NAME}.uncaught").error(
            "Uncaught exception in thread %s",
            getattr(args.thread, "name", "unknown"),
            exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
        )
        if _ORIG_THREAD_EXCEPTHOOK is not None:
            _ORIG_THREAD_EXCEPTHOOK(args)

    sys.excepthook = _sys_hook
    if _ORIG_THREAD_EXCEPTHOOK is not None:
        threading.excepthook = _thread_hook


def setup_logging(
    log_dir: Path | None = None,
    level: int = logging.INFO,
    max_bytes: int = 2 * 1024 * 1024,
    backup_count: int = 5,
    install_hooks: bool = False,
) -> Path:
    """Configure rotating UTF-8 file logging on the ``poe2advisor`` package logger."""
    target_dir = Path(log_dir) if log_dir is not None else config.logs_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    log_file = target_dir / "app.log"

    close_logging()

    pkg_logger = logging.getLogger(_LOG_NAME)
    pkg_logger.setLevel(level)
    pkg_logger.propagate = False

    handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
        delay=True,
    )
    handler.setLevel(level)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(name)s | %(threadName)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    handler.addFilter(_SecretRedactFilter())
    setattr(handler, _HANDLER_TAG, True)
    pkg_logger.addHandler(handler)

    if install_hooks:
        _install_exception_hooks()

    return log_file
