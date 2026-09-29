# Architecture

`tmux-claude-status` is a push-recorder plus a pull-reader around one private cache file.

```text
Claude Code status line event
      |
      v
tmux-claude-status record  --(rate_limits)-->  private JSON cache
      |                                               |
      v                                               v
line shown inside Claude Code             tmux-claude-status (tmux status-right)
```

## Decisions

- Use the documented Claude Code status line input (`rate_limits.five_hour`, `seven_day`,
  `spend_limit`), not OAuth credentials, private endpoints or transcript parsing. Nothing secret is read
  or cached.
- Claude Code has no command that returns quota on demand, so the status line command records it and tmux
  only reads the cache. tmux redraws never start Claude Code or touch the network.
- A window whose `resets_at` has passed is shown as fully available: the reset is known to have happened
  even if no Claude Code session has run since.
- An input without `rate_limits` (before the first API response, or an API-key account) leaves the cache
  untouched so the last known values remain visible.
- Show remaining capacity by default. `--used` reverses it. tmux colour directives are emitted only on
  request because `#()` does not interpret ANSI styling.

## Limits

Values update only while some Claude Code session is producing status line events. Usage from claude.ai
or other devices appears once a local session next receives an API response.

Claude Code accepts one `statusLine` command. `record` prints the model and context usage so the in-app
line stays useful; a different in-app line needs a wrapper that pipes the same stdin to `record`.
