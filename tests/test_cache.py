import tempfile
import unittest
from pathlib import Path

from tmux_claude_status.cache import read_cache, write_cache


class CacheTest(unittest.TestCase):
    def test_round_trip_and_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "limits.json"
            limits = {"five_hour": {"used_percentage": 12, "resets_at": 1_900_000_000}}
            write_cache(path, limits)
            cached, recorded_at = read_cache(path)
            self.assertEqual(cached, limits)
            self.assertGreater(recorded_at, 0)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_missing_or_corrupt_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "limits.json"
            self.assertIsNone(read_cache(path))
            path.write_text("{not json")
            self.assertIsNone(read_cache(path))


if __name__ == "__main__":
    unittest.main()
