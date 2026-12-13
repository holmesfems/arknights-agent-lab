"""Counterfactuals without recording-specific IDs or patches to the simulator."""
import unittest

from battle import Battle, MAG, TRAG
from battle_stage import Stage, KEY, FISH, HEAVY


class Contact(unittest.TestCase):
    def ridge(self, **stage):
        stage.setdefault("wall_hits", 1)
        p = dict(events=[], model={"windup": .7}, stage=dict(walls=[[6, 0]], **stage))
        b = Battle(p, True)
        b.spawn(900, KEY[HEAVY], 23)
        e = b.enemies[900]
        e["pos"] = (6.6, 0)
        b.stage._rebuild(e)
        # Skip any snap inserted after manual positioning.
        if e["_path"][-1][1] == (7, 0):
            e["_path"].pop()
        return b, e

    def test_attack_after_contact_and_path_release(self):
        b, e = self.ridge()
        b.engagement()
        self.assertEqual(e["block"], "山@6,0")
        b.t = .5
        b.advance(.5)
        b.engagement()
        self.assertEqual(e["pos"], (6.6, 0))
        self.assertTrue(b.stage.walls)
        b.t = .8
        b.engagement()
        self.assertIsNone(e["block"])
        self.assertEqual(b.stage.glyphs[6, 0], "Empty")
        self.assertEqual([a["op"] for a in b.stage.events], ["wall_hit", "wall_removed"])
        b.t = 1
        b.advance(.2)
        self.assertLess(e["pos"][0], 6.6)

    def test_near_without_capacity(self):
        b, e = self.ridge(wall_block=0)
        b.engagement()
        b.t = 2
        b.engagement()
        self.assertIsNone(e["block"])
        self.assertTrue(b.stage.walls)

    def test_arrival_and_paralysis(self):
        b, e = self.ridge()
        e["pos"] = (7, 0)
        b.engagement()
        self.assertIsNone(e["block"])
        e.update(pos=(6.6, 0), para=1)
        for b.t in (3, 3.8, 4):
            b.engagement()
        self.assertEqual(e["para"], 0)
        self.assertTrue(b.stage.walls)
        for b.t in (7, 7.8):
            b.engagement()
        self.assertFalse(b.stage.walls)
        self.assertEqual(b.stage.events[0]["t"], 7.8)

    def test_stun_during_attack_and_multiple_hit_models(self):
        for cfg in (dict(wall_hits=2), dict(wall_hp=3000)):
            b, e = self.ridge(**cfg)
            b.engagement()
            e["stun"] = 2
            b.t = 1
            b.engagement()
            self.assertFalse(b.stage.events)
            for b.t in (4, 5):
                b.engagement()
            self.assertTrue(b.stage.walls)
            for b.t in (8, 9):
                b.engagement()
            self.assertFalse(b.stage.walls)

    def test_coin_exposure_and_consumption(self):
        b = Battle(dict(events=[], loadout={MAG: 1}), True)
        b.dp = 60
        b.create(MAG, (2, 2), "right", b.spec[MAG][0])
        b.device(dict(value="Drone", pos=[6, 0]))
        b.spawn(333, KEY["旺財"], 24)
        e = b.enemies[333]
        e["pos"] = (9, 0)
        b.t = 25
        b.hostile(e)
        self.assertNotIn("swing", e)
        for b.t in (26, 27.5):
            b.hostile(e)
        self.assertEqual(e["coins"], 1)
        self.assertTrue(b.drones)
        b.t = 28.1
        b.coin_impacts()
        self.assertFalse(b.drones)
        self.assertEqual([x["amount"] for x in b.log if x["event"] == "hit"], [5200])

    def test_retreat_does_not_redirect_a_coin(self):
        for withdraw in (True, False):
            b = Battle(dict(events=[], loadout={TRAG: 3}), True)
            b.create(TRAG, (4, 1), "right", b.spec[TRAG][0])
            b.spawn(88, KEY["旺財"], 24)
            e = b.enemies[88]
            e.update(pos=(7, 0), coins=1)
            for b.t in (0, 1.5):
                b.hostile(e)
            self.assertEqual(e["coins"], 0)
            if withdraw:
                b.remove(TRAG, "retreat")
                b.create(TRAG, (4, 1), "right", b.spec[TRAG][0])
            b.t = 3.1
            b.coin_impacts()
            b.hostile(e)
            self.assertEqual(TRAG in b.units, withdraw)
            self.assertNotIn("swing", e)

    def test_vacancy_and_locks(self):
        for rule in ("wait", "reserve"):
            s = Stage(dict(fish_contention=rule))
            a, b = [dict(name=FISH, id=i, route=20) for i in (21, 33)]
            for e in (a, b):
                s.start(e)
                e["pos"] = (4, 3)
                s._enter(e, (4, 3), 1)
            self.assertTrue(a["hidden"])
            self.assertFalse(b["hidden"])
            s._surface(a, (3, 0), 5, False)
            b["_lock"] = 6
            s.tick(5, [a, b], [])
            self.assertFalse(b["hidden"])
            s.tick(6, [a, b], [])
            self.assertEqual(b["hidden"], rule == "wait")
            self.assertEqual(len(s.swimmers), int(rule == "wait"))
