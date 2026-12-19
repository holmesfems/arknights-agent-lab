import unittest
from viewer import f,simulate
from modes import configure
from ines_income import PARTS,measure,trial


class Income(unittest.TestCase):
    def test_end_retains_cycle(self):
        r=simulate(f.build(5),61,"direct-expiry")
        self.assertFalse(r["errors"])
        events=[x for x in r["log"] if x.get("name")==f.battle.INES]
        i=max(j for j,x in enumerate(events) if x.get("reason")=="skill_end")
        ready=next(x["ready"] for x in reversed(events[:i]) if x["event"]=="cycle")
        after=next(x for x in events[i+1:] if x["event"] in ("attack","launch","attack_dp"))
        self.assertEqual(after["event"],"attack")
        self.assertGreater(ready,events[i]["t"])
        self.assertGreaterEqual(after["t"],ready-1e-7)

    def test_gain(self):
        for mode,key in (("direct-expiry","launch"),("direct-income","impact")):
            shots=trial(f.build(5),mode)
            self.assertTrue(shots)
            self.assertTrue(any(x["impact"] and x["impact"]>x["launch"] for x in shots))
            for x in shots:self.assertEqual(x[key],x["paid"])

    def test_scope(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-income")
        self.assertTrue(Trial.ines_expiry)
        self.assertEqual(Trial.ines_s2_dp,"impact")
        configure(Trial,"direct-nearest")
        self.assertFalse(Trial.ines_expiry)
        self.assertEqual(Trial.ines_s2_dp,"launch")

    def test_gauge(self):
        parts={k:[] for k in PARTS}
        parts[PARTS[0]]=[[0,1,-1,146],[.03,2,1,0],[.06,3,-1,3],[.1,4,0,5]]
        obs=measure(parts,[dict(t=.06,op="device",cost=2)])
        self.assertEqual(obs["count"],2)
        self.assertEqual([x[1] for x in obs["gains"]],[2,4])
        with self.assertRaises(ValueError):measure(parts,[])

