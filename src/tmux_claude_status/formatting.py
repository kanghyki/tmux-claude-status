"""Turn Claude Code rate-limit windows into compact status segments."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any

# Claude Code status line `rate_limits` keys, in display order.
WINDOWS = (("five_hour", "5h"), ("seven_day", "7d"), ("spend_limit", "spend"))


def used_percent(window: dict[str, Any], now: float) -> float:
    """A window whose reset time has passed has been refilled since it was recorded."""
    resets_at = window.get("resets_at")
    if isinstance(resets_at, (int, float)) and resets_at <= now:
        return 0.0
    return float(window.get("used_percentage") or 0)


def tmux_colour(remaining: int) -> str:
    if remaining < 20:
        return "red"
    if remaining < 50:
        return "yellow"
    return "green"


def format_status(
    limits: dict[str, Any],
    *,
    label: str = "Claude",
    show_used: bool = False,
    show_reset: bool = False,
    tmux_colours: bool = False,
    now: float | None = None,
) -> str:
    now = time.time() if now is None else now
    chunks: list[str] = []
    for key, name in WINDOWS:
        window = limits.get(key)
        if not isinstance(window, dict):
            continue
        used = used_percent(window, now)
        remaining = round(max(0.0, min(100.0, 100.0 - used)))
        percent = round(used) if show_used else remaining
        value = f"{name} {percent}%" + (" used" if show_used else "")
        if tmux_colours:
            value = f"#[fg={tmux_colour(remaining)}]{value}#[default]"
        reset_at = window.get("resets_at") if show_reset and key in ("five_hour", "seven_day") else None
        if isinstance(reset_at, (int, float)) and reset_at > now:
            reset_local = datetime.fromtimestamp(reset_at).astimezone()
            date_needed = key == "seven_day" or reset_local.date() != datetime.fromtimestamp(now).astimezone().date()
            reset_format = "%m/%d %H:%M" if date_needed else "%H:%M"
            value += f" ({reset_local.strftime(reset_format)})"
        chunks.append(value)

    if not chunks:
        return f"{label} --"
    return f"{label} " + " · ".join(chunks)


def format_session(session: dict[str, Any]) -> str:
    """Line shown inside Claude Code while the recorder is its status line command."""
    model = session.get("model")
    parts = [model.get("display_name")] if isinstance(model, dict) and model.get("display_name") else []
    context = session.get("context_window")
    percent = context.get("used_percentage") if isinstance(context, dict) else None
    if isinstance(percent, (int, float)):
        parts.append(f"ctx {round(percent)}%")
    return " · ".join(parts)
