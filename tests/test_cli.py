import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tmux_claude_status.cli import main


def run(argv, stdin=""):
    output = io.StringIO()
    with patch("sys.stdin", io.StringIO(stdin)), redirect_stdout(output):
        code = main(argv)
    return code, output.getvalue().strip()


class CliTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.cache = Path(self.directory.name) / "limits.json"
        patcher = patch.dict(os.environ, {"TMUX_CLAUDE_STATUS_CACHE": str(self.cache)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.directory.cleanup)
        refresh = patch("tmux_claude_status.cli.start_refresh")
        self.start_refresh = refresh.start()
        self.addCleanup(refresh.stop)

    def test_record_then_show(self):
        session = {
            "model": {"display_name": "Opus"},
            "context_window": {"used_percentage": 10},
            "rate_limits": {"five_hour": {"used_percentage": 30, "resets_at": 4_000_000_000}},
        }
        self.assertEqual(run(["record"], json.dumps(session)), (0, "Opus · ctx 10%"))
        self.assertEqual(run([]), (0, "Claude 5h 70%"))

    def test_record_without_rate_limits_keeps_previous_cache(self):
        limits = {"rate_limits": {"seven_day": {"used_percentage": 50, "resets_at": 4_000_000_000}}}
        run(["record"], json.dumps(limits))
        run(["record"], json.dumps({"model": {"display_name": "Opus"}}))
        self.assertEqual(run([]), (0, "Claude 7d 50%"))

    def test_record_with_rate_limits_starts_model_refresh(self):
        run(["record"], json.dumps({"model": {"display_name": "Opus"}}))
        self.start_refresh.assert_not_called()
        run(["record"], json.dumps({"rate_limits": {"seven_day": {"used_percentage": 50}}}))
        self.start_refresh.assert_called_once()

    def test_refresh_then_show_model_windows(self):
        windows = [{"name": "Fable", "used_percentage": 11, "resets_at": 4_000_000_000}]
        run(["record"], json.dumps({"rate_limits": {"seven_day": {"used_percentage": 50, "resets_at": 4_000_000_000}}}))
        with patch("tmux_claude_status.cli.fetch_model_limits", return_value=windows):
            self.assertEqual(run(["refresh"]), (0, ""))
        self.assertEqual(run([]), (0, "Claude 7d 50% · Fable 89%"))
        with patch("tmux_claude_status.cli.fetch_model_limits", return_value=None), patch("sys.stderr", io.StringIO()):
            self.assertEqual(run(["refresh"])[0], 1)
        self.assertEqual(run([]), (0, "Claude 7d 50% · Fable 89%"))

    def test_record_ignores_invalid_input(self):
        self.assertEqual(run(["record"], "not json"), (0, ""))
        self.assertFalse(self.cache.exists())

    def test_show_without_cache(self):
        self.assertEqual(run([]), (0, "Claude --"))
        with redirect_stdout(io.StringIO()), patch("sys.stderr", io.StringIO()):
            self.assertEqual(main(["--strict"]), 1)


if __name__ == "__main__":
    unittest.main()
