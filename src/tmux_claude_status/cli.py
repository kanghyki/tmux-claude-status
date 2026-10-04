"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys

from .cache import cache_path, read_cache, write_cache
from .formatting import format_session, format_status
from .models import fetch_model_limits, model_cache_path, start_refresh


def parser() -> argparse.ArgumentParser:
    command = argparse.ArgumentParser(description="Show Claude Code usage limits for a tmux status line")
    command.add_argument(
        "command",
        nargs="?",
        choices=("show", "record", "refresh"),
        default="show",
        help=(
            "show: render the cached limits (default); record: run as the Claude Code statusLine command; "
            "refresh: fetch per-model weekly limits such as Fable (record starts it in the background)"
        ),
    )
    command.add_argument("--label", default=os.getenv("TMUX_CLAUDE_STATUS_LABEL", "Claude"))
    command.add_argument("--used", action="store_true", help="show used percent instead of remaining percent")
    command.add_argument("--reset", action="store_true", help="show the 5-hour and 7-day window reset times")
    command.add_argument("--tmux-colors", action="store_true", help="emit tmux colour directives")
    command.add_argument("--json", action="store_true", help="print the cached rate limits")
    command.add_argument("--strict", action="store_true", help="fail instead of rendering an unavailable marker")
    return command


def record(stdin: str) -> str:
    """Store `rate_limits` from Claude Code's status line input and return the in-session line."""
    try:
        session = json.loads(stdin)
    except json.JSONDecodeError:
        return ""
    if not isinstance(session, dict):
        return ""
    limits = session.get("rate_limits")
    if isinstance(limits, dict) and limits:
        try:
            write_cache(cache_path(), limits)
        except OSError:
            pass
        start_refresh()
    return format_session(session)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)

    if args.command == "record":
        # Claude Code shows whatever this prints; failures must never break its status line.
        print(record(sys.stdin.read()))
        return 0

    if args.command == "refresh":
        windows = fetch_model_limits()
        if windows is None:
            print("tmux-claude-status: Claude Code returned no usage data", file=sys.stderr)
            return 1
        write_cache(model_cache_path(), {"model_scoped": windows})
        return 0

    cached = read_cache(cache_path())
    if cached is None:
        if args.strict:
            print("tmux-claude-status: no rate limits recorded yet", file=sys.stderr)
            return 1
        print(f"{args.label} --")
        return 0

    limits, recorded_at = cached
    model_cached = read_cache(model_cache_path())
    if model_cached is not None:
        limits = {**limits, **model_cached[0]}
    if args.json:
        print(json.dumps({"recordedAt": recorded_at, "rateLimits": limits}, ensure_ascii=False, sort_keys=True))
    else:
        print(
            format_status(
                limits,
                label=args.label,
                show_used=args.used,
                show_reset=args.reset,
                tmux_colours=args.tmux_colors,
            )
        )
    return 0
