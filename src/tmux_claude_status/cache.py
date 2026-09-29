"""Private, atomic cache shared by the Claude Code recorder and the tmux reader."""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any


def cache_path() -> Path:
    override = os.environ.get("TMUX_CLAUDE_STATUS_CACHE")
    if override:
        return Path(override).expanduser()
    base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return base / "tmux-claude-status" / "limits.json"


def read_cache(path: Path) -> tuple[dict[str, Any], float] | None:
    """Return the recorded rate limits and the time they were recorded."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        recorded_at = float(payload["recordedAt"])
        limits = payload["rateLimits"]
        return (limits, recorded_at) if isinstance(limits, dict) else None
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None


def write_cache(path: Path, limits: dict[str, Any]) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".limits-", dir=path.parent, text=True)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"recordedAt": time.time(), "rateLimits": limits}, handle, separators=(",", ":"))
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
