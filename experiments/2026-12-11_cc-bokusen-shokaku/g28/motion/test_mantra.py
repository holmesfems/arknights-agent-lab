import unittest
from mantra_phase import f,simulate,slots,configure,pulses

class Phase(unittest.TestCase):
    def test_gap(self):
        self.assertEqual(slots([1.5,4.7],1,1.6),{0:1.5,2:4.7})
        with self.assertRaises(ValueError):
            slots([1.5,1.9],1,1.6)

    def test_flash(self):
        series=[[1,1,180,40,170],[1.05,2,410,80,180],[1.7,3,200,100,140]]
        self.assertEqual(pulses(series),[(1,1)])

    def test_isolation(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-mantra-start")
        self.assertTrue(Trial.mantra_start_only)
        configure(Trial,"direct-contact")
        self.assertFalse(Trial.mantra_start_only)
        self.assertIsNone(Trial.mantra_phase)

    def test_s3(self):
        plan=f.build(5)
        name=f.battle.MANTRA
        activation=next(e["t"] for e in plan["events"] if e.get("name")==name and e["op"]=="skill")
        result={}
        for mode in ("direct-contact","direct-mantra","direct-mantra-start"):
            r=simulate(plan,activation+4,mode)
            self.assertFalse(r["errors"])
            log=[e for e in r["log"] if e.get("name")==name]
            attacks=[e for e in log if e["event"]=="attack"]
            active=[e for e in attacks if e["t"]>=activation]
            self.assertGreaterEqual(len(active),2)
            self.assertEqual({e["velocity"] for e in active},{18})
            self.assertEqual({e["velocity"] for e in attacks if e["t"]<activation},{15})
            self.assertAlmostEqual(active[1]["t"]-active[0]["t"],1.6,places=5)
            predicted=next(e["t"] for e in log if e["event"]=="launch" and e["t"]>=activation)
            self.assertAlmostEqual(predicted,active[0]["launch"])
            result[mode]=(active[0]["t"],predicted)
        base,delay,start=result.values()
        self.assertEqual(delay[0],base[0])
        self.assertAlmostEqual(delay[1]-base[1],9/30)
        self.assertAlmostEqual(start[0]-base[0],9/30)
        self.assertAlmostEqual(start[1],delay[1])

