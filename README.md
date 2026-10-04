# tmux-claude-status

Show the remaining Claude Code quota in your tmux status line:

```text
Claude 5h 75% · 7d 40% · Fable 89%
```

Claude Code passes subscription rate limits to its status line command. This tool runs as that command,
records the limits in a private cache, and renders them for tmux. It never reads your credentials.

Per-model weekly limits such as Fable's are not in the status line input. While you use Claude Code,
`record` asks Claude Code for them in the background (`claude -p`, at most every 5 minutes) and they
appear after `7d`.

## Requirements

- Python 3.9+
- Claude Code signed in with a claude.ai Pro or Max subscription (or behind a gateway spend limit)
- tmux 3.x

## Install

1. Record limits from Claude Code. In `~/.claude/settings.json`:

   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "/absolute/path/to/tmux-claude-status/bin/tmux-claude-status record"
     }
   }
   ```

   Inside Claude Code the status line shows the model and context usage.

2. Show them in tmux. Add this after TPM is initialized in `~/.tmux.conf`, so the theme has already set
   `status-right`:

   ```tmux
   run-shell "/absolute/path/to/tmux-claude-status/tmux-claude-status.tmux"
   ```

   With TPM, list it after your theme plugin instead:

   ```tmux
   set -g @plugin 'kanghyki/tmux-claude-status'
   ```

3. Reload: `tmux source-file ~/.tmux.conf`.

The segment is prepended to `status-right` with a coloured marker. When available, reset times appear
beside each window in your local timezone: `5h 75% (HH:MM) · 7d 40% (MM/DD HH:MM)`.
The 5-hour window also includes the date when its reset falls on another day. Options must be set
before the plugin runs:

```tmux
set -g @claude-status-marker '▒'
set -g @claude-status-marker-colour '#d97757'
```

`Claude --` means no limits have been recorded yet: send one message in Claude Code.

## Use the CLI

```sh
./bin/tmux-claude-status
./bin/tmux-claude-status --used
./bin/tmux-claude-status --reset
./bin/tmux-claude-status --json
./bin/tmux-claude-status --strict
./bin/tmux-claude-status refresh   # fetch per-model weekly limits now
```

Environment variables: `TMUX_CLAUDE_STATUS_LABEL`, `TMUX_CLAUDE_STATUS_CACHE`, and
`TMUX_CLAUDE_STATUS_CLAUDE` (the `claude` executable used by `refresh`, default `claude` on `PATH`).

## Development

```sh
make check
```

See [docs/architecture.md](docs/architecture.md) for the design decisions and limits.

## License

MIT
