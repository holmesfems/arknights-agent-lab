import unittest
from unittest.mock import patch
import mechanics as m


class Tests(unittest.TestCase):
    def setUp(self):
        self.plan = m.shoal.load("g28/plans/center.json")
        self.b = m.install("full")(self.plan, False)
        self.addCleanup(m.install, "r5")

    def test_disk(self):
        self.assertIn((1,1), m.touched((.43,.43),.1))
        self.assertNotIn((1,1), m.touched((.42,.42),.1))
        self.assertIn((0,0), m.touched((.6,0),.1))
        self.assertNotIn((0,0), m.touched((.60001,0),.1))

    def test_motion_cache(self):
        e = dict(pos=(1.59,1))
        self.assertTrue(self.b.overlaps(e, {(1,1)}))
        e["pos"] = (1.61,1)
        self.assertFalse(self.b.overlaps(e, {(1,1)}))

    def test_mag(self):
        self.b.load[m.MAG] = 1
        u = dict(name=m.MAG,area={(2,2)})
        e = dict(pos=(2.55,2))
        self.assertTrue(self.b.in_range(e,u))
        self.assertFalse(self.b.affected(e,u))
        self.assertEqual(m.tile((2.5,3.5)),(2,4))
        self.assertEqual(self.b.cfg["nerve_splash"],1.3)

    def test_block(self):
        b = self.b
        b.units["u"] = dict(pos=(0,0),deployed=.02)
        b.t = .02
        far, close, corner = candidates = [
            dict(id=i,block=None,pos=p,need=1)
            for i,p in enumerate([(.70,0),(.4,0),(.5,.5)])]
        b.assign({"u":1}, candidates)
        self.assertEqual(close["block"],"u")
        for t in (.021,.11,.119):
            b.t = t
            b.assign({"u":2}, candidates)
            self.assertIsNone(far["block"])
        b.t = .12
        b.assign({"u":2}, candidates)
        self.assertEqual(far["block"],"u")
        self.assertIsNone(corner["block"])

    def test_query(self):
        b = self.b
        b.units["u"] = dict(pos=(0,0),name="u",order=1,p={})
        def enemy(x,r=2):
            return dict(pos=(x,0),name="挟潮・来",id=1,speed=100,aspd_loss=0,stun=0,
                        next=0,radius=r,block=None,stolen=False,coins=0,interval=4.5)
        for x,r,aim in [(2.25,2,True),(2.251,2,False),(.1,0,False)]:
            e = enemy(x,r)
            b.hostile(e)
            self.assertEqual("swing" in e,aim)
            self.assertEqual(e["radius"],r)

    def test_coin_restore(self):
        b = self.b
        r = b.cfg["coin_radius"]
        e = dict(name="旺財",coins=1,radius=2.5)
        def check(obj, target):
            self.assertAlmostEqual(obj.cfg["coin_radius"],r+.25)
            raise RuntimeError
        with patch.object(m.replay.PeriodicBattle,"hostile",check):
            with self.assertRaises(RuntimeError):
                b.hostile(e)
        self.assertEqual(b.cfg["coin_radius"],r)

    def test_field(self):
        cls = m.install()
        self.assertTrue(cls.outgoing and cls.pulse and cls.blocking)
        self.assertFalse(cls.splash or cls.regular or cls.coins)
        self.assertIs(m.shoal.engine.Battle,cls)

    def test_restore(self):
        self.assertIs(m.install("r5"),m.replay.PeriodicBattle)
        self.assertEqual(m.shoal.Battle(self.plan,False).cfg["reach"],.2)
        self.plan["model"] = dict(reach=.12,nerve_splash=1.45)
        b = m.install()(self.plan,False)
        self.assertEqual((b.cfg["reach"],b.cfg["nerve_splash"]),(.12,1.45))


if __name__ == "__main__":
    unittest.main()
