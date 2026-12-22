"""The same chart file drives this experiment's battle model (issue #20)."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from battle import simulate
from chart import load_chart
from chart_ops import run_chart
from chart_sim import SimOps

DEVICES = {"指揮センター": {"deploy": "Center", "retreat": "ResetCenter"},
           "碁石": {"deploy": "Stone", "retreat": "RemoveStone"}}


def play(dp):
    data = json.loads((Path(__file__).parent / "opening.chart.json").read_text(encoding="utf8"))
    for s in data["steps"]:
        if s["id"] == "wang":
            s["if"] = [f"dp>={dp}"]
    chart = load_chart(data)
    ops = SimOps(simulate, chart, plan={"contract": "five"}, devices=DEVICES, until=60)
    return run_chart(chart, ops), ops


class ChartInBattleModel(unittest.TestCase):
    def test_opening(self):
        res, ops = play(20)
        self.assertEqual(res["status"], "done", res)
        self.assertEqual({s["result"] for s in res["steps"]}, {"ok"}, res)
        # The plan it wrote is an ordinary plan: the model accepts it from the start.
        again = simulate({**ops.plan}, until=40, hz=30)
        self.assertEqual(again["errors"], [])
        self.assertAlmostEqual(ops.plan["events"][-1]["t"], 25.2)
        self.assertEqual(play(20)[1].plan, ops.plan)

    def test_dp_branch(self):
        res, ops = play(99)
        self.assertEqual(res["status"], "done", res)
        self.assertNotIn("ウァン", [e.get("name") for e in ops.plan["events"]])


if __name__ == "__main__":
    unittest.main()
