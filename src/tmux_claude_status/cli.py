"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys

from .cache import cache_path, read_cache, write_cache
from .formatting import format_session, format_status


def parser() -> argparse.ArgumentParser:
    command = argparse.ArgumentParser(description="Show Claude Code usage limits for a tmux status line")
    command.add_argument(
        "command",
        nargs="?",
        choices=("show", "record"),
        default="show",
        help="show: render the cached limits (default); record: run as the Claude Code statusLine command",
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
    return format_session(session)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)

    if args.command == "record":
        # Claude Code shows whatever this prints; failures must never break its status line.
        print(record(sys.stdin.read()))
        return 0

    cached = read_cache(cache_path())
    if cached is None:
        if args.strict:
            print("tmux-claude-status: no rate limits recorded yet", file=sys.stderr)
            return 1
        print(f"{args.label} --")
        return 0

    limits, recorded_at = cached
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
