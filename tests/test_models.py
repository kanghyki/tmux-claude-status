import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from tmux_claude_status import models
from tmux_claude_status.models import parse_model_limits, start_refresh

RESET = "2026-10-08T12:00:00.199900+00:00"
REPLY = {
    "type": "control_response",
    "response": {
        "subtype": "success",
        "request_id": "usage",
        "response": {
            "rate_limits": {
                "five_hour": {"utilization": 12, "resets_at": RESET},
                "model_scoped": [{"display_name": "Fable", "utilization": 11, "resets_at": RESET}],
            }
        },
    },
}


class ParseTest(unittest.TestCase):
    def test_reply_among_other_messages(self):
        output = "\n".join(['{"type":"system","subtype":"init"}', "not json", json.dumps(REPLY)])
        reset = datetime(2026, 10, 8, 12, 0, 0, 199900, tzinfo=timezone.utc).timestamp()
        self.assertEqual(
            parse_model_limits(output), [{"name": "Fable", "used_percentage": 11, "resets_at": reset}]
        )

    def test_reply_without_model_windows(self):
        reply = json.loads(json.dumps(REPLY))
        del reply["response"]["response"]["rate_limits"]["model_scoped"]
        self.assertEqual(parse_model_limits(json.dumps(reply)), [])

    def test_no_usable_reply(self):
        self.assertIsNone(parse_model_limits(""))
        error = {"type": "control_response", "response": {"subtype": "error", "request_id": "usage"}}
        self.assertIsNone(parse_model_limits(json.dumps(error)))
        reply = json.loads(json.dumps(REPLY))
        reply["response"]["response"]["rate_limits"] = None
        self.assertIsNone(parse_model_limits(json.dumps(reply)))


class StartRefreshTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        cache = Path(self.directory.name) / "limits.json"
        patcher = patch.dict(os.environ, {"TMUX_CLAUDE_STATUS_CACHE": str(cache)})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.directory.cleanup)

    def test_refresh_is_throttled(self):
        with patch.object(models.subprocess, "Popen") as popen:
            self.assertTrue(start_refresh(now=1_000_000))
            self.assertFalse(start_refresh(now=1_000_000 + models.REFRESH_INTERVAL - 1))
            self.assertTrue(start_refresh(now=1_000_000 + models.REFRESH_INTERVAL))
        self.assertEqual(popen.call_count, 2)
        self.assertEqual(popen.call_args.args[0][-1], "refresh")


if __name__ == "__main__":
    unittest.main()
