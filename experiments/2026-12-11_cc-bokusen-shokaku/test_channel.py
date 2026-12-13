"""Clock checks independent of the game client or local footage."""

import json
import tempfile
import unittest
from pathlib import Path

from channel import join_runs


class JoinTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def segment(self, name, *rows):
        folder = self.base / name
        folder.mkdir()
        steps = [dict(id=r["id"]) for r in rows]
        (folder / "plan.json").write_text(json.dumps(dict(steps=steps)))
        (folder / "last_run.json").write_text(
            json.dumps([dict(op="run", cost=1, **r) for r in rows])
        )
        return folder

    def test_recover(self):
        first = self.segment(
            "A",
            dict(id="begin", game_t=105.91),
            dict(id="stone", game_t=105.91, error="miss"),
        )
        second = self.segment(
            "B",
            dict(id="stone", game_t=1.38),
            dict(id="sync", game_t=113.75, gauge_s=109.6),
            dict(id="end", game_t=117.8),
        )
        plan = join_runs([first, second])
        self.assertEqual(
            [e["t"] for e in plan["events"]], [105.91, 107.29, 113.75, 117.8]
        )

    def test_no_restarts(self):
        first = self.segment("A", dict(id="begin", game_t=15))
        with self.assertRaises(ValueError):
            join_runs([first, first])
