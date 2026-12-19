"""Run from experiment directory. Original modules are never modified."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
import battle
if "--r1" in sys.argv or "--r3" in sys.argv or "--r4" in sys.argv or "--r5" in sys.argv:
    import replay
    replay.install(legacy="--r1" in sys.argv,periodic="--r3" not in sys.argv,returns="--r5" in sys.argv)
from battle import Battle, DATA, INES, MANTRA, CAGE, TRAG, adjusted, load
import g25_accept

class Research(unittest.TestCase):
    def setUp(self):
        self.b = Battle(dict(events=[],loadout={INES:3}),False)

    def add(self, i, name):
        b = self.b
        b.spawn(i, next(k for k in DATA["enemies"] if adjusted(k)["name"]==name),0)
        return b.enemies[i]

    def test_stamp_at_finish(self):
        b = self.b
        self.add(901,"操戈")
        b.kills = len(DATA["spawns"])-1
        self.assertFalse(b.victory())
        b.kills += 1
        self.assertTrue(b.victory())
        b.life = 0
        self.assertFalse(b.victory())

    def test_stop_at_victory(self):
        b = self.b
        self.add(901,"操戈")
        with patch.dict(DATA,spawns=[]):
            result = b.run(180,[],10)
        self.assertEqual(result["outcome"],"VICTORY")
        self.assertEqual(result["frames"][-1]["t"],0)

    def test_main_and_extra_fish(self):
        b = self.b
        b.kills = len(DATA["spawns"])
        self.add(901,"浪裏玄跳")
        self.assertFalse(b.victory())
        b.cfg["require_extra_fish"] = False
        self.assertTrue(b.victory())
        self.add(1,"浪裏玄跳")
        self.assertFalse(b.victory())

    def test_beacon(self):
        b = self.b
        initial = b.dp, b.slots()
        b.action(dict(op="deploy",name=INES,pos=[3,3],facing="up",cost=0))
        self.assertEqual((b.dp,b.slots()),initial)
        self.assertNotIn(INES,b.units)
        self.assertEqual(b.price(INES),8)
        enemy = self.add(100,"抜山")
        enemy["pos"]=(3,2)
        paid = b.pay(8,{})
        b.action(dict(op="deploy",name=INES,pos=[3,0],facing="down",cost=8))
        self.assertTrue(b.units[INES]["active"])
        self.assertEqual(b.dp,paid+1)
        self.assertEqual(enemy["bind"],5)
        self.assertFalse(b.shadow)
        b.action(dict(op="retreat",name=INES))
        self.assertEqual(b.beacon,(3,0))
        self.assertGreater(b.price(INES),8)

    def test_cage_capacity(self):
        b = self.b
        for i in range(70,77):
            self.add(i,"抜山")["pos"]=(4,3)
        b.cage((4,3),{"end":30})
        u=b.units[b.cage_name((4,3))]
        self.assertEqual(len(u["caught"]),6)
        self.assertEqual(u["hp"],2)
        b.wound(70,u,9000,"physical")
        self.assertEqual(u["hp"],1)
        b.wound(70,u,9000,"physical")
        self.assertNotIn(u["name"],b.units)

    def test_rhodes(self):
        b=Battle(load("D02"),False)
        u=b.create(MANTRA,(2,1),"right",b.spec[MANTRA][0])
        self.assertEqual(round(u["atk"]),455)
        b.cast(u)
        self.assertEqual([round(u["atk"]*k*m) for k in (1,1.1) for m in (1.6,1.85)],
                         [2580,2983,2838,3281])

    def test_unscaled_token(self):
        b=self.b
        b.cfg["contract_cage"]=False
        self.add(100,"抜山")["pos"]=(4,3)
        b.cage((4,3),{"end":30})
        self.assertEqual(b.units[b.cage_name((4,3))]["hp"],3)

    def test_unfinished_actions(self):
        b=Battle({"events":[dict(t=10,op="invalid")]},False)
        with patch.dict(DATA,spawns=[]):
            result=b.run(30,[],10)
        self.assertFalse(result["valid"])
        self.assertEqual(result["outcome"],"UNKNOWN")

    def test_late_coin_targets(self):
        for name in ("water8","seven23","D02"):
            r=battle.simulate(load(name),155,True)
            self.assertIn(TRAG,r["frames"][-1]["units"])
            if name=="water8":
                self.assertTrue(any(str(x.get("target","")).startswith("水影分身")
                                    for x in r["log"] if x["event"]=="hit"))
            else:
                self.assertTrue(any(x.get("name")=="バグパイプ" and x["t"]>140
                                    for x in r["log"] if x["event"]=="retreat"))

if __name__=="__main__":
    assert Path(battle.__file__).resolve().parent==HERE
    suite=unittest.TestSuite()
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Research))
    suite.addTests(g25_accept.suite())
    if "--full" in sys.argv:
        suite.addTests(unittest.defaultTestLoader.discover(str(HERE.parent)))
    raise SystemExit(not unittest.TextTestRunner().run(suite).wasSuccessful())

