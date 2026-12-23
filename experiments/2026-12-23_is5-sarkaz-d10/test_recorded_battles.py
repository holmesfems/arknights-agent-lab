"""Regression checks for the six openings and the three late-wave waits."""
import json
import sys
import unittest
from pathlib import Path

from review_today import PREV, ROOT, load_data

sys.path.insert(0, str(PREV))
sys.path.insert(0, str(ROOT.parents[1] / "scripts"))
from chart import FAILED, OK, Observation, Progress, decide, load_chart, settle  # noqa: E402
from checkpoints import wait_spec  # noqa: E402
from step_ctrl import parse_condition  # noqa: E402


class TestRecordedBattles(unittest.TestCase):
    def test_openings(self):
        runs, _ = load_data()
        names = {name for run in runs for name in run["openings"] if name}
        self.assertEqual({p.name for p in ROOT.glob("*.chart.json")}, {f"{n}.chart.json" for n in names})
        for name in sorted(names):
            chart = load_chart(json.loads((ROOT / f"{name}.chart.json").read_text(encoding="utf-8-sig")))
            progress = Progress()
            for step in chart.steps:
                with self.subTest(opening=name, step=step["id"]):
                    self.assertEqual(step["op"], "deploy")
                    threshold = int(step["when"][0].removeprefix("dp>="))
                    self.assertEqual(decide(chart, progress, Observation(dp=threshold - 1))[0].kind, "wait")
                    self.assertEqual(decide(chart, progress, Observation(in_battle=False))[0].kind, "stop")
                    ready = Observation(dp=threshold)
                    action, current = decide(chart, progress, ready)
                    self.assertEqual(action.kind, "act")
                    self.assertEqual(action.step["id"], step["id"])
                    self.assertEqual(decide(chart, settle(chart, current, FAILED), ready)[0].kind, "stop")
                    progress = settle(chart, current, OK)
            self.assertEqual(decide(chart, progress, Observation())[0].kind, "done")

    def test_late_waves(self):
        _, rows = load_data()
        index = {int(r["id"]): r for r in rows}

        def state(i):
            r = index[i]
            return {
                "stage": r["stage"], "scene": r["scene"], "speed": r["speed"], "check": r["check"],
                "enemies": [int(r["k"]), int(r["total"])],
                "life": int(r["life"]), "deploy_left": int(r["free"]),
            }

        # Reviewed boss-down frames. The HUD alone does not determine this.
        for start in (347, 469, 627):
            for off, phase in enumerate(("boss", "51", "61")):
                with self.subTest(start=start, phase=phase):
                    before = state(start + off)
                    spec = wait_spec(before, after=phase, expected_life=before["life"],
                                     expected_free=before["deploy_left"])
                    after = index[start + off + 1]
                    if after["scene"] == "other":
                        self.assertEqual(phase, "61")
                        self.assertNotEqual(start, 627)
                        continue
                    values = {"life": int(after["life"]), "deploy_left": int(after["free"]),
                              "killed": int(after["k"])}
                    flags = [parse_condition(c).check(values) for c in spec["until"]]
                    if (start, phase) == (627, "61"):
                        self.assertEqual(flags, [False, True, False])
                        self.assertEqual(values["killed"], 64)
                    else:
                        self.assertEqual(flags, [False, False, True])
        with self.assertRaises(ValueError):
            wait_spec(state(630), after="61", expected_life=13, expected_free=4)


if __name__ == "__main__":
    unittest.main()
