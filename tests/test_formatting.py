import unittest
from datetime import datetime

from tmux_claude_status.formatting import format_session, format_status, tmux_colour

NOW = 1_800_000_000
LIMITS = {
    "five_hour": {"used_percentage": 25, "resets_at": NOW + 3600},
    "seven_day": {"used_percentage": 60.4, "resets_at": NOW + 86400},
}


class FormattingTest(unittest.TestCase):
    def test_remaining_status(self):
        self.assertEqual(format_status(LIMITS, now=NOW), "Claude 5h 75% · 7d 40%")

    def test_used_status(self):
        self.assertEqual(format_status(LIMITS, show_used=True, now=NOW), "Claude 5h 25% used · 7d 60% used")

    def test_reset_times_are_shown_beside_each_window(self):
        short = datetime.fromtimestamp(NOW + 3600).strftime("%H:%M")
        weekly = datetime.fromtimestamp(NOW + 86400).strftime("%m/%d %H:%M")
        self.assertEqual(
            format_status(LIMITS, show_reset=True, now=NOW),
            f"Claude 5h 75% ({short}) · 7d 40% ({weekly})",
        )

    def test_five_hour_reset_tomorrow_includes_date(self):
        now = datetime(2026, 9, 29, 23).timestamp()
        reset_at = datetime(2026, 9, 30, 2).timestamp()
        limits = {"five_hour": {"used_percentage": 25, "resets_at": reset_at}}
        self.assertEqual(format_status(limits, show_reset=True, now=now), "Claude 5h 75% (09/30 02:00)")

    def test_past_reset_time_is_hidden(self):
        limits = {**LIMITS, "seven_day": {"used_percentage": 60, "resets_at": NOW - 1}}
        self.assertEqual(format_status(limits, show_reset=True, now=NOW).split(" · ")[1], "7d 100%")

    def test_window_past_reset_is_refilled(self):
        limits = {**LIMITS, "five_hour": {"used_percentage": 90, "resets_at": NOW - 1}}
        self.assertEqual(format_status(limits, now=NOW), "Claude 5h 100% · 7d 40%")

    def test_missing_windows(self):
        self.assertEqual(format_status({}, now=NOW), "Claude --")
        self.assertEqual(format_status({"seven_day": LIMITS["seven_day"]}, now=NOW), "Claude 7d 40%")

    def test_spend_limit_over_budget_clamps(self):
        limits = {"spend_limit": {"used_percentage": 130, "resets_at": NOW + 10}}
        self.assertEqual(format_status(limits, now=NOW), "Claude spend 0%")

    def test_model_weekly_windows_follow_seven_day(self):
        limits = {
            **LIMITS,
            "model_scoped": [{"name": "Fable", "used_percentage": 11, "resets_at": NOW + 86400}],
            "spend_limit": {"used_percentage": 10, "resets_at": NOW + 10},
        }
        self.assertEqual(format_status(limits, now=NOW), "Claude 5h 75% · 7d 40% · Fable 89% · spend 90%")
        weekly = datetime.fromtimestamp(NOW + 86400).strftime("%m/%d %H:%M")
        self.assertTrue(format_status(limits, show_reset=True, now=NOW).endswith(f"Fable 89% ({weekly}) · spend 90%"))

    def test_tmux_thresholds_use_remaining_capacity(self):
        status = format_status(LIMITS, tmux_colours=True, now=NOW)
        self.assertIn("#[fg=green]5h 75%#[default]", status)
        self.assertIn("#[fg=yellow]7d 40%#[default]", status)
        self.assertEqual(tmux_colour(19), "red")

    def test_session_line(self):
        session = {"model": {"display_name": "Opus"}, "context_window": {"used_percentage": 23.6}}
        self.assertEqual(format_session(session), "Opus · ctx 24%")
        self.assertEqual(format_session({"context_window": {"used_percentage": None}}), "")


if __name__ == "__main__":
    unittest.main()
