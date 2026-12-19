"""Acceptance tests proposed by the Goal2 audit.
Tests marked expectedFailure document defects that exist today; they should pass
(and the decorator be removed) once the issue is fixed.
python -X utf8 -m unittest review_goal2_out/test_goal2_acceptance.py
"""
import copy
import json
import sys
import unittest
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from battle import simulate, load  # noqa: E402

LABELS = ["water8", "seven23", "D02", "E05", "A04"]
OBS = json.loads((ROOT / "battle_plans/observed.json").read_text(encoding="utf8"))


def cps(label):
    return {t: [k, dp, s] for t, _, k, dp, s in OBS[label]["observations"]}


def at(c, t):
    ks = [x for x in c if x <= t]
    return c[max(ks)] if ks else [0, 0, 0]


def model_rows(label):
    c = cps(label)
    r = simulate(load(label), until=max(c) + .01, diagnostic=True, samples=sorted(c))
    fr = {round(f["t"], 4): f for f in r["frames"]}
    return [(t, o, [fr[round(t, 4)][k] for k in ("kills", "dp", "slots")]) for t, o in sorted(c.items())]


class Sanity(unittest.TestCase):
    def test_deterministic(self):
        p = load("water8")
        a = simulate(p, until=165, diagnostic=True)
        b = simulate(p, until=165, diagnostic=True)
        self.assertEqual(json.dumps(a, sort_keys=True, default=str), json.dumps(b, sort_keys=True, default=str))

    def test_observation_fields_rejected(self):
        self.assertEqual(simulate(dict(load("E05"), kills=[1]), until=5)["status"], "invalid")

    def test_empty_plan_loses_without_kills(self):
        m = simulate({"events": []}, until=165)["metrics"]
        self.assertEqual(m["kills"], 0)
        self.assertEqual(m["life"], 0)


class Accuracy(unittest.TestCase):
    @unittest.expectedFailure
    def test_beats_leave_one_out_median_on_every_trial(self):
        """Model kill-MAE must beat the median of the other 4 recordings (same time axis)."""
        for lab in LABELS:
            rows = model_rows(lab)
            others = {l: cps(l) for l in LABELS if l != lab}
            m = mean(abs(o[0] - p[0]) for _, o, p in rows)
            b = mean(abs(o[0] - median(at(c, t)[0] for c in others.values())) for t, o, _ in rows)
            self.assertLess(m, b, lab)

    @unittest.expectedFailure
    def test_late_slots_exact_rate(self):
        """After 140 s (where survival matters) slots must match >= 80 %."""
        late = [r for l in LABELS for r in model_rows(l) if r[0] >= 140]
        self.assertGreaterEqual(sum(o[2] == p[2] for _, o, p in late) / len(late), 0.8)


class Robustness(unittest.TestCase):
    @unittest.expectedFailure
    def test_valid_plan_stays_valid_under_plausible_hypotheses(self):
        """A plan ranked as valid must not become invalid when one uncertain stage
        hypothesis changes (otherwise search optimises for the hypothesis)."""
        p = load(str(ROOT / "battle_results/reduced.json"))
        for mdl in ({"paired_slow": 0.2}, {"cage_limit": 1}):
            r = simulate(dict(copy.deepcopy(p), model=mdl), until=175)
            self.assertTrue(r["valid"], (mdl, r["errors"][:1]))

    @unittest.expectedFailure
    def test_center_hypothesis_independent_of_tick_rate(self):
        """D02 without ResetCenter loses Ines by 99.7 s at every supported Hz."""
        d02 = load("D02")
        q = dict(d02, events=[a for a in d02["events"] if a.get("value") != "ResetCenter" and a["t"] <= 117.8])
        for hz in (5, 10, 15, 30, 60):
            r = simulate(q, until=117.8, samples=[99.7], hz=hz, diagnostic=True)
            f = next(f for f in r["frames"] if abs(f["t"] - 99.7) < 1e-6)
            self.assertNotIn("イネス", f["units"], hz)

    def test_score_is_censored_at_until(self):
        """Documented behaviour: a plan surviving to `until` reports defense == until.
        Search code must treat this as right-censored, not as a real defence time."""
        tp = json.loads((HERE / "audit_batch_top_plans.json").read_text(encoding="utf8"))[0]
        a = simulate(tp, until=175)["metrics"]["defense"]
        b = simulate(tp, until=200)["metrics"]["defense"]
        self.assertEqual(a, 175)
        self.assertGreater(b, a)


if __name__ == "__main__":
    unittest.main()
