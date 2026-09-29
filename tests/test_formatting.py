import unittest

from tmux_claude_status.formatting import format_session, format_status, tmux_colour

NOW = 1_800_000_000
LIMITS = {
    "five_hour": {"used_percentage": 25, "resets_at": NOW + 3600},
    "seven_day": {"used_percentage": 60.4, "resets_at": NOW + 86400},
}


class FormattingTest(unittest.TestCase):
    def test_remaining_status(self):
        self.assertEqual(format_status(LIMITS, now=NOW), "Claude 5h 75% left · 7d 40% left")

    def test_used_status(self):
        self.assertEqual(format_status(LIMITS, show_used=True, now=NOW), "Claude 5h 25% used · 7d 60% used")

    def test_window_past_reset_is_refilled(self):
        limits = {**LIMITS, "five_hour": {"used_percentage": 90, "resets_at": NOW - 1}}
        self.assertEqual(format_status(limits, now=NOW), "Claude 5h 100% left · 7d 40% left")

    def test_missing_windows(self):
        self.assertEqual(format_status({}, now=NOW), "Claude --")
        self.assertEqual(format_status({"seven_day": LIMITS["seven_day"]}, now=NOW), "Claude 7d 40% left")

    def test_spend_limit_over_budget_clamps(self):
        limits = {"spend_limit": {"used_percentage": 130, "resets_at": NOW + 10}}
        self.assertEqual(format_status(limits, now=NOW), "Claude spend 0% left")

    def test_tmux_thresholds_use_remaining_capacity(self):
        status = format_status(LIMITS, tmux_colours=True, now=NOW)
        self.assertIn("#[fg=green]5h 75% left#[default]", status)
        self.assertIn("#[fg=yellow]7d 40% left#[default]", status)
        self.assertEqual(tmux_colour(19), "red")

    def test_session_line(self):
        session = {"model": {"display_name": "Opus"}, "context_window": {"used_percentage": 23.6}}
        self.assertEqual(format_session(session), "Opus · ctx 24%")
        self.assertEqual(format_session({"context_window": {"used_percentage": None}}), "")


if __name__ == "__main__":
    unittest.main()
