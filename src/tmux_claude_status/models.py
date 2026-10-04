"""Per-model weekly windows (e.g. Fable), which Claude Code's status line input leaves out.

Claude Code answers its experimental `get_usage` control request with them, so a headless `claude -p`
is asked in the background, at most once per refresh interval, and the answer is cached beside the
status line limits.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from .cache import cache_path

REFRESH_INTERVAL = 300
REQUEST = {"type": "control_request", "request_id": "usage", "request": {"subtype": "get_usage", "skip_behaviors": True}}


def model_cache_path() -> Path:
    return cache_path().with_name("model-limits.json")


def _attempt_path() -> Path:
    return cache_path().with_name(".model-limits.attempt")


def claude_command() -> list[str]:
    claude = os.environ.get("TMUX_CLAUDE_STATUS_CLAUDE", "claude")
    # No session file, MCP servers or user hooks: this only reads the plan's usage.
    return [
        claude, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
        "--no-session-persistence", "--strict-mcp-config", "--setting-sources", "project",
    ]  # fmt: skip


def _epoch(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def parse_model_limits(output: str) -> list[dict[str, Any]] | None:
    """Windows from a `get_usage` reply, in the status line's shape; None when there is no reply."""
    for line in output.splitlines():
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(message, dict) or message.get("type") != "control_response":
            continue
        response = message.get("response")
        if not isinstance(response, dict):
            continue
        if response.get("request_id") != REQUEST["request_id"] or response.get("subtype") != "success":
            return None
        usage = response.get("response")
        limits = usage.get("rate_limits") if isinstance(usage, dict) else None
        if not isinstance(limits, dict):
            return None
        windows = []
        for window in limits.get("model_scoped") or []:
            if not isinstance(window, dict) or not window.get("display_name"):
                continue
            windows.append(
                {
                    "name": str(window["display_name"]),
                    "used_percentage": window.get("utilization") or 0,
                    "resets_at": _epoch(window.get("resets_at")),
                }
            )
        return windows
    return None


def fetch_model_limits(timeout: float = 60) -> list[dict[str, Any]] | None:
    workdir = model_cache_path().parent
    workdir.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        result = subprocess.run(
            claude_command(),
            input=json.dumps(REQUEST) + "\n",
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=workdir,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_model_limits(result.stdout)


def start_refresh(now: float | None = None) -> bool:
    """Start a detached `refresh` unless one was attempted within the refresh interval."""
    now = time.time() if now is None else now
    attempt = _attempt_path()
    try:
        if now - attempt.stat().st_mtime < REFRESH_INTERVAL:
            return False
    except FileNotFoundError:
        pass
    try:
        attempt.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        attempt.touch(mode=0o600)
        os.utime(attempt, (now, now))
        package_root = str(Path(__file__).resolve().parent.parent)
        pythonpath = os.pathsep.join(filter(None, (package_root, os.environ.get("PYTHONPATH"))))
        subprocess.Popen(
            [sys.executable, "-m", "tmux_claude_status", "refresh"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            env={**os.environ, "PYTHONPATH": pythonpath},
        )
    except OSError:
        return False
    return True
