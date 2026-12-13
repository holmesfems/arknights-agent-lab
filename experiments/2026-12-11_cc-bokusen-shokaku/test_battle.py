"""Independent small scenarios and full trace regressions. No device or recordings needed."""

import json
import unittest
from copy import deepcopy

import lab
from battle import INES, MANTRA, TRAG, WANG, Battle, brief, damage, simulate
from battle_history import plan


def deploy(n=INES, pos=(3, 0), t=0, **kw):
    return dict(op="deploy", t=t, pos=list(pos), name=n, facing="down", **kw)


def dummy(**kw):
    spec = dict(
        tile="MELEE",
        hp=12000,
        defense=0,
        res=0,
        atk=400,
        block=2,
        interval=1,
        type="true",
        grid="◎",
        cd=10,
        cost=0,
    )
    return dict(spec, **kw)


class Admission(unittest.TestCase):
    def reject(self, p, reason):
        r = simulate(p, 20)
        self.assertFalse(r["valid"])
        self.assertIsNone(r["metrics"])
        self.assertNotIn("score", brief(r))
        self.assertIn(reason, r["errors"][0]["reason"])

    def test_exclude_bad_actions(self):
        for e, reason in [
            (deploy(MANTRA, (3, 2)), "illegal"),
            (deploy(MANTRA, (5, 2)), "DP"),
            (deploy(pos=(4, 0)), "illegal"),
            (deploy(cost=0), "cost mismatch"),
            (dict(t=1, op="anchor", dp=99), "invalid operation"),
            (deploy(initial_sp=200), "fields"),
            (dict(op="retreat", name=INES, t=0), "absent"),
        ]:
            with self.subTest(e=e):
                self.reject(dict(events=[e]), reason)

    def test_cooldown_order_and_sp(self):
        self.reject(
            dict(events=[deploy(), dict(op="retreat", name=INES, t=1), deploy(t=2)]),
            "cooldown",
        )
        self.reject(dict(events=[deploy(t=1), deploy()]), "order")
        self.reject(
            dict(events=[deploy(), dict(op="skill", name=INES, t=1, slot=2)]), "SP"
        )
        self.reject(dict(events=[deploy(), deploy()]), "duplicate")
        self.reject(
            dict(events=[dict(t=0, op="device", pos=[3, 1], value="Fortune")]), "glyph"
        )

    def test_squad_and_slots(self):
        pos = [(0, 0), (1, 0), (2, 0), (3, 0), (5, 0), (6, 0)]
        spec = {str(i): dummy() for i in range(8)}
        actions = [deploy(str(i), p) for i, p in enumerate(pos)]
        self.reject(dict(events=actions, operators=spec), "slots")
        self.reject(
            dict(
                events=[],
                contract="seven",
                loadout={n: 0 for n in spec},
                operators=spec,
            ),
            "squad",
        )

    def test_old_geometry_does_not_rank_invalid(self):
        p = lab.load("water8")
        next(a for a in p["events"] if a.get("name") == MANTRA)["pos"] = [3, 2]
        result = lab.coverage(p, 60, 110, lab.Tracks(p), [3])
        self.assertTrue(result["errors"])
        self.assertNotIn("union", result)

    def test_diagnosis_never_ranked(self):
        p = dict(events=[deploy(MANTRA, (5, 2))])
        r = simulate(p, 5, True)
        self.assertFalse(r["valid"])
        self.assertTrue(r["errors"])
        self.assertNotIn("score", brief(r))
        self.assertFalse(simulate(dict(events=[]), 1, True)["valid"])
        self.assertIsNone(simulate(plan("water8"), 12)["metrics"])


class Combat(unittest.TestCase):
    def test_damage(self):
        self.assertEqual(damage(100, "physical", 120), 5)
        self.assertEqual(damage(100, "physical", 40, scale=0.4), 24)
        self.assertEqual(damage(100, "arts", res=99), 5)
        self.assertEqual(damage(100, "arts", res=25), 75)
        self.assertEqual(damage(100, "true", 900, 150), 100)

    def test_leak_and_kill(self):
        r = simulate(dict(events=[]), 40)
        self.assertEqual(r["status"], "defeat")
        self.assertEqual(r["metrics"]["cause"]["id"], 3)
        p = dict(events=[deploy("new", (4, 3))], operators={"new": dummy(atk=4000)})
        m = simulate(p, 16)["metrics"]
        self.assertEqual(m["kills"], 1)
        self.assertEqual(m["credit"][3]["new"], 3500)
        self.assertEqual(m["operators"]["new"]["overkill"], 500)

    def test_block_death_and_defensive_sp(self):
        p = dict(
            events=[deploy("new", (4, 3))],
            operators={"new": dummy(atk=0, need=10, recovery="defense")},
        )
        r = simulate(p, 15)
        self.assertTrue(any(e["event"] == "block" for e in r["log"]))
        self.assertGreater(r["frames"][-1]["units"]["new"]["sp"], 0)
        p["operators"]["new"]["hp"] = 100
        self.assertEqual(simulate(p, 15)["metrics"]["deaths"][0]["name"], "new")

    def test_attack_sp_and_delay(self):
        p = dict(
            events=[deploy("new", (4, 3))],
            operators={"new": dummy(need=10, recovery="attack", delay=2)},
        )
        r = simulate(p, 16, samples=[14])
        self.assertGreater(r["frames"][0]["units"]["new"]["sp"], 0)
        self.assertEqual(r["frames"][0]["enemies"]["3"]["hp"], 3500)
        self.assertLess(r["frames"][1]["enemies"]["3"]["hp"], 3500)

    def test_bursts_and_capture(self):
        b = Battle(plan("water8"), True)
        b.run(62, [], 10)
        self.assertTrue(any(e["event"] == "burst" for e in b.log))
        self.assertTrue(any(e["event"] == "cancel" for e in b.log))
        self.assertTrue(any("caught" in u for u in b.units.values()))
        self.assertGreater(b.stats[TRAG]["effective"], 0)
        self.assertGreater(b.stats[WANG]["effective"], 0)

    def test_skill_and_income(self):
        p = plan("seven23")
        p["events"] = [e for e in p["events"] if e["t"] <= 26]
        r = simulate(p, 26, samples=[0.71, 13])
        self.assertTrue(r["valid"], r["errors"])
        self.assertEqual(r["frames"][0]["dp"], 5)
        self.assertTrue(r["frames"][1]["units"][INES]["active"])
        self.assertFalse(r["frames"][-1]["units"][INES]["active"])

    def test_repeatable_and_samples_do_not_change_combat(self):
        p = plan("water8")
        original = deepcopy(p)
        r = simulate(p, 160, True, [36, 79, 155.899])
        s = simulate(p, 160, True)
        self.assertEqual(p, original)
        self.assertEqual(r["log"], s["log"])
        self.assertEqual(r["metrics"], s["metrics"])
        self.assertEqual(r["frames"][2]["t"], 155.899)
        json.dumps(r, allow_nan=False)

    def test_new_layout_changes_outcome(self):
        p = plan("water8")
        q = plan("A")
        for trial in (p, q):
            trial["events"] = [a for a in trial["events"] if a["t"] < 90]
        a, b = [simulate(trial, 100) for trial in (p, q)]
        self.assertTrue(a["valid"] and b["valid"])
        self.assertNotEqual(
            a["metrics"]["operators"][MANTRA], b["metrics"]["operators"][MANTRA]
        )
