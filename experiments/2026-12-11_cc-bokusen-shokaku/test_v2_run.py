"""Transcript, roster isolation and the 57-enemy victory condition."""
import json
from pathlib import Path
import unittest

from v2_run import SEEDS, TOTAL, convert_ops, result, summary, tile_warnings, wave_two
from v2_sim import BAG, CHIL, KAL, LOADOUT, MANTRA, TRAG, Video2, fork34, judge, plan, simulate
from lenient191 import OLD, run191


def checked_plan():
    return convert_ops(json.loads(Path("v2_checked.json").read_text(encoding="utf-8")))[0]


class TranscriptTest(unittest.TestCase):
    def test_live_bind_branch_and_coin_bait(self):
        from v2_sim import ASC, INES, SILVER
        p = convert_ops(json.loads(Path("v2_best.json").read_text(encoding="utf-8")))[0]
        p["stage"] = dict(previous_tie=False, entry_delay=1.1)
        p["model"].update(bag_start=1.2, live_costs=True, cage_route=1, dp_bind=True)
        low = simulate(p, 108572, end=165)
        self.assertTrue(any(e["event"] == "skill" and e.get("name") == "イーサン"
                            and e["t"] == 164.5 for e in low.log))
        # The published coin-bait trace predates the instantaneous Texas S2 fix.
        # Keep its original assertion and check the corrected divergence separately.
        current = simulate(p, 108524, end=251.1)
        self.assertEqual([(x["id"],round(x["t"],2)) for x in current.leaks],[(60,207.57)])
        p["model"]["texas_burst"] = False
        b = simulate(p, 108524, end=251.1)
        self.assertFalse(b.errors or b.leaks)
        self.assertTrue(any(e["event"] == "skill" and e.get("name") == "イーサン"
                            and e["t"] == 163.7 for e in b.log))
        self.assertEqual([e["target"] for e in b.log if e["event"] == "coin_miss"
                          and e["t"] > 246], [INES, INES, SILVER, SILVER])
        self.assertEqual(b.units[MANTRA]["deployed"], 251.0)
        self.assertIn(ASC, b.units)

    def test_live_costs_and_second_stone_before_refunds(self):
        from v2_sim import CLOSURE, INES, LIVE_COSTS
        p = checked_plan()
        p["model"]["live_costs"] = True
        b = Video2(p)
        self.assertEqual([b.price(n) for n in (CLOSURE, CHIL, KAL, TRAG)], [13, 9, 18, 30])
        for name, cost in LIVE_COSTS.items():
            self.assertTrue(all(s["cost"] == cost for s in b.spec[name]))
        self.assertEqual(Video2(checked_plan()).price(CHIL), 8)
        times = {17.6: 17.78, 19.1: 19.28, 25.3: 25.49, 29.3: 29.66,
                 29.4: 29.77, 30.7: 31.17, 32.8: 33.03}
        for a in p["events"]:
            a["t"] = times.get(a["t"], a["t"])
        b = simulate(p, 108524, end=33.03)
        self.assertFalse(b.errors or b.leaks)
        self.assertEqual((b.kills, b.slots()), (2, 0))
        self.assertEqual([(e["t"], e["dp"]) for e in b.log if e.get("value") == "Stone"],
                         [(25.49, -5), (29.66, -3)])
        self.assertTrue(any(e["event"] == "deploy" and e.get("name") == INES
                            and e["t"] == 33.03 and e["dp"] == 0 for e in b.log))

    def test_best_transcript(self):
        from v2_best import best_rows
        src = json.loads(Path("v2_checked.json").read_text(encoding="utf-8"))
        dst = json.loads(Path("v2_best.json").read_text(encoding="utf-8"))
        self.assertEqual(dst, best_rows(src))
        self.assertEqual([a for a in src if a["t"] < 118.1],
                         [a for a in dst if a["t"] < 118.1])
        self.assertFalse(tile_warnings(*convert_ops(dst)))
        self.assertEqual([a["video_t"] for a in dst], sorted(a["video_t"] for a in dst))
        occupied = None
        for a in dst:
            if a not in src:
                self.assertTrue(a["note"] and a["cue"])
            if a["t"] > 142.6:
                self.assertNotEqual(a.get("pos"), [3, 0])
            if a["t"] > 250.5:
                self.assertNotEqual(a["name"], "碁石")
            if a["t"] >= 307 and a.get("pos") == [3, 1]:
                if a["op"] == "deploy":
                    self.assertIsNone(occupied)
                    occupied = a["name"]
                else:
                    self.assertEqual(occupied, a["name"])
                    occupied = None
        self.assertEqual(occupied, "凛御シルバーアッシュ")

    def test_hold_and_refund_through_center(self):
        p = checked_plan()
        p["stage"] = dict(previous_tie=False, entry_delay=1.1)
        p["model"].update(bag_start=1.2, cage_route=1)
        wave_two(p, hold=True, early_refund=True, save_dp=True, early_bind=True, texas_safe=True)
        times = [a["t"] for a in p["events"]]
        self.assertEqual(times, sorted(times))
        self.assertIn(219.0, times)
        self.assertIn(248.6, times)
        self.assertNotIn(177.5, times)
        self.assertIn(175.1, times)
        b = simulate(p, 108524, end=188)
        self.assertFalse(b.errors or b.leaks)
        self.assertEqual(b.units["イーサン"]["pos"], (3, 0))
        self.assertEqual(b.center, (7, 1))
        self.assertTrue(any(e["event"] == "pick" and e["t"] == 181.9 for e in b.log))
        self.assertFalse(any(e.get("action") == "ReleaseCage" for e in result(b)["changes"]))

    def test_optional_cage_route(self):
        p = checked_plan()
        p["stage"] = dict(previous_tie=False, entry_delay=1.1)
        p["model"].update(bag_start=1.2, cage_route=2)
        b = simulate(p, 108525, end=145)
        self.assertFalse(b.errors)
        self.assertEqual([(e["t"], e["action"], e["pos"]) for e in result(b)["changes"]],
                         [(118.1, "Stone", (7, 2)), (142.6, "ReleaseCage", (5, 0))])
        self.assertEqual(b.units["イーサン"]["pos"], (5, 0))

    def test_paused_actions_and_auto_observations(self):
        rows = [
            dict(t=.1, op="deploy", name="ケルシー", pos=[4, 1], facing="down"),
            dict(t=8, op="skill", name="エスペランタ"),
            dict(t=8, op="skill", name=CHIL),
            dict(t=8, op="device", name="碁石", auto=True, pos=[9, 4]),
            dict(t=8, op="device", name="碁石", pos=[9, 3]),
            dict(t=9, op="retreat", name="碁石", pos=[9, 3]),
            dict(t=10, op="stop", name=KAL),
        ]
        p, observed = convert_ops(rows)
        self.assertEqual(observed, [3, 4])
        a = p["events"]
        self.assertEqual(a[0]["name"], KAL)
        self.assertEqual(a[1], dict(t=8, op="skill", name=KAL, slot=2))
        self.assertEqual([v["value"] for v in a[2:4]], ["Stone", "RemoveStone"])
        self.assertTrue(a[4]["stop"])
        b = Video2(p)
        b.dp = 99
        for act in (a[0], a[1], a[4]):
            prev, b.t = b.t, act["t"]
            b.advance(b.t - prev)
            b.action(act)
        self.assertFalse(b.units[KAL]["active"])
        self.assertEqual(b.units[KAL]["ammo"], 0)

    def test_transcription_error_reports_source_row(self):
        first = dict(t=3, op="device", name="碁石", pos=[8, 3])
        for fields in (dict(t=2), dict(t=float("nan")), dict(pos=[10, 3]),
                       dict(name="??"), dict(name=TRAG, op="stop"),
                       dict(name=MANTRA, op="deploy", facing="?")):
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, "operation 2 "):
                convert_ops([first, {**first, **fields}])

    def test_prohibited_tile_reports_original_row_even_after_automatic_stone(self):
        p, observations = convert_ops([
            dict(t=1, op="device", name="碁石", pos=[9, 3]),
            dict(t=1, op="device", name="碁石", pos=[9, 2], auto=True),
            dict(t=5, op="device", name="碁石", pos=[9, 2]),
        ])
        self.assertEqual([r["row"] for r in tile_warnings(p, observations)], [3])
        self.assertEqual(tile_warnings(checked_plan(), []), [])

    def test_fork_on_pending_stone_preserves_state_and_roster(self):
        p = checked_plan()
        b = simulate(p, end=36.5)
        self.assertTrue(b._talent_due)
        self.assertEqual(b.load, LOADOUT)
        self.assertEqual(b.plan["loadout"][BAG], 2)
        branch = fork34(b, p, 45)
        direct = simulate(p, end=45)
        self.assertFalse(direct.errors)
        self.assertEqual(branch.log, direct.log)
        self.assertIn(2.7333333, [e["t"] for e in direct.log
                                  if e["event"] == "income" and e["amount"] == 10])
        self.assertEqual(result(branch), result(direct))
        self.assertEqual(sum(e.get("value") == "RemoveStone" for e in direct.log), 1)
        self.assertEqual(direct.units[MANTRA]["triggers"], 3)
        self.assertEqual(len(SEEDS), 84)
        self.assertEqual(SEEDS[-1], 108607)
        first = run191(OLD, 108524, 10)
        self.assertFalse(first.errors)
        self.assertEqual(first.load[TRAG], 2)
        self.assertNotIn(CHIL, first.load)

    def test_scheduled_kills_only_and_no_extrapolation_after_failure(self):
        b = simulate(checked_plan(), end=39.5)
        self.assertTrue(any(e["event"] == "kill" and e["id"] >= TOTAL for e in b.log))
        r = result(b)
        self.assertEqual(r["kills"], 2)
        self.assertEqual(r["pace"]["39"], 2)
        self.assertEqual(summary([r])["pace"]["252"], dict(reference=31, n=0))

    def test_bag_start_probe(self):
        p = checked_plan()
        p["model"]["bag_start"] = 1.2
        b = simulate(p, end=41.3)
        self.assertEqual([e["t"] for e in b.log if e["event"] == "bag_swing"], [40.2, 41.2])

    def test_extra_fish_can_survive_but_must_not_leak(self):
        b = Video2(plan())
        self.assertEqual(TOTAL, 57)
        b.enemies[TOTAL] = dict(name="浪裏玄跳")
        b.kills = TOTAL - 1
        self.assertFalse(judge(b))
        b.kills += 1
        self.assertTrue(judge(b))
        b.leaks.append(dict(id=TOTAL, name="浪裏玄跳"))
        self.assertFalse(judge(b))


if __name__ == "__main__":
    unittest.main()
