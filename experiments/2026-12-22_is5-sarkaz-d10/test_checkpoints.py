"""Replay observations without starting the game or connecting to an emulator."""
import json
import sys
import unittest
from pathlib import Path

from checkpoints import wait_spec
from review import read_runs


ROOT = Path(__file__).resolve().parent
SCRIPTS = ROOT.parents[1] / "scripts"
EXAMPLE = json.loads((ROOT / "after-boss.json").read_text(encoding="utf-8-sig"))


def snapshot(row):
    def numeric(key):
        return int(row[key]) if row[key] else None

    return {
        "stage": row["stage"], "scene": row["scene"], "speed": row["speed"],
        "enemies": [numeric("k"), numeric("total")], "life": numeric("life"),
        "deploy_left": numeric("free"), "check": row["check"],
    }


class TestCheckpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, rows = read_runs()
        cls.states = {int(row["id"]): snapshot(row) for row in rows}

    def test_example_matches_capture(self):
        self.assertEqual(self.states[848], EXAMPLE)

    def test_replay_three_runs(self):
        for start in (453, 611, 848):
            for i, (after, k) in enumerate((("boss", 51), ("51", 61), ("61", 70))):
                before, after_state = self.states[start + i], self.states[start + i + 1]
                with self.subTest(start=start, after=after):
                    spec = wait_spec(before, after=after, expected_life=before["life"],
                                     expected_free=before["deploy_left"])
                    self.assertIn(f"killed>={k}", spec["until"])
                    self.assertGreater(spec["timeout_ms"], 0)
                    if k == 70:
                        self.assertEqual(after_state["scene"], "other")
                    else:
                        self.assertEqual(after_state["enemies"][0], k)
                        self.assertEqual(after_state["life"], before["life"])

    def test_r01_timeout_is_a_review_point(self):
        for i in (264, 266):
            with self.assertRaises(ValueError):
                wait_spec(self.states[i], after=str(self.states[i]["enemies"][0]),
                          expected_life=7, expected_free=self.states[i]["deploy_left"])

    def test_incomplete_or_changed_observations(self):
        for change in (
            {"stage": "武勲を語らず"}, {"scene": "battle_running"}, {"speed": "1x"},
            {"speed": "slow"}, {"check": "review"}, {"enemies": None},
            {"enemies": [28, 39]}, {"enemies": [14, 70]}, {"enemies": [51, 70]},
            {"life": 18}, {"life": None}, {"life": True}, {"deploy_left": 4},
            {"deploy_left": None}, {"deploy_left": 2},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                wait_spec({**EXAMPLE, **change}, after="boss", expected_life=19, expected_free=3)

    @unittest.skipUnless((SCRIPTS / "step_ctrl.py").is_file(), "requires agent-lab scripts")
    def test_step_ctrl_conditions_in_repo(self):
        # Only parse and evaluate conditions. Never call run_wait_until here.
        sys.path.insert(0, str(SCRIPTS))
        try:
            from step_ctrl import parse_condition
        finally:
            sys.path.pop(0)
        spec = wait_spec(EXAMPLE, after="boss", expected_life=19, expected_free=3)
        conditions = [parse_condition(expr) for expr in spec["until"]]
        base = {"life": 19, "deploy_left": 3, "killed": 50}
        self.assertFalse(any(c.check(base) for c in conditions))
        for change in ({"life": 18}, {"deploy_left": 4}, {"killed": 51}, {"killed": 52}):
            self.assertTrue(any(c.check({**base, **change}) for c in conditions))

    @unittest.skipUnless((SCRIPTS / "chart.py").is_file(), "requires agent-lab scripts")
    def test_opening_thresholds_and_failures(self):
        # Boundary observations, not a damage model or a live playthrough.
        sys.path.insert(0, str(SCRIPTS))
        try:
            from chart import FAILED, OK, Observation, Progress, decide, load_chart, settle
        finally:
            sys.path.pop(0)
        files = sorted(ROOT.glob("*.chart.json"))
        self.assertTrue(files)
        for file in files:
            chart = load_chart(json.loads(file.read_text(encoding="utf-8-sig")))
            progress = Progress()
            for step in chart.steps:
                with self.subTest(file=file.name, step=step["id"]):
                    if step["op"] == "deploy":
                        needed = int(step["when"][0].removeprefix("dp>="))
                        early, ready = Observation(dp=needed - 1), Observation(dp=needed)
                    else:
                        self.assertEqual(step["op"], "skill")
                        early = Observation(ready={step["name"]: False})
                        ready = Observation(ready={step["name"]: True})
                    self.assertEqual(decide(chart, progress, early)[0].kind, "wait")
                    ended = Observation(in_battle=False)
                    self.assertEqual(decide(chart, progress, ended)[0].kind, "stop")
                    action, current = decide(chart, progress, ready)
                    self.assertEqual(action.kind, "act")
                    self.assertEqual(action.step["id"], step["id"])
                    failed = settle(chart, current, FAILED)
                    self.assertEqual(decide(chart, failed, ready)[0].kind, "stop")
                    progress = settle(chart, current, OK)
            self.assertEqual(decide(chart, progress, Observation())[0].kind, "done")


if __name__ == "__main__":
    unittest.main()
