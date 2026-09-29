#!/usr/bin/env sh
set -eu

plugin_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
marker=$(tmux show-option -gqv @claude-status-marker)
[ -n "$marker" ] || marker='▒'
marker_colour=$(tmux show-option -gqv @claude-status-marker-colour)
[ -n "$marker_colour" ] || marker_colour='#d97757'

current_status=$(tmux show-option -gqv status-right)
case "$current_status" in
    *tmux-claude-status*) ;;
    *)
        claude_status="#('$plugin_dir/bin/tmux-claude-status' --tmux-colors --reset)"
        badge="#[fg=$marker_colour]$marker#[default]"
        tmux set-option -g status-right "$badge $claude_status $current_status"
        ;;
esac
