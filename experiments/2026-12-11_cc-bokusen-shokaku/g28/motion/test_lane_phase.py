import unittest
from viewer import f
from modes import configure
from lane_phase import crossing


class LanePhase(unittest.TestCase):
    def test_line(self):
        rows=[(7+j*.05,j,490-2*j,277,.92) for j in range(-6,7)]
        self.assertEqual(crossing(rows+[(8,1,484,288,.91)])["t"],7.)
        self.assertIsNone(crossing(rows[:5]))
        self.assertIsNone(crossing(rows[::-1][:2]+[(7,j,490,277,.92) for j in range(10)]))

    def test_groups(self):
        cls=type("Trial",(f.Base,),{})
        for mode,at in [("queue",30.2),("stamp",30.3),("periodic",30.2),("bend-tile",30.)]:
            configure(cls,"direct-"+mode)
            b=cls(f.build(5),True)
            events=b.run(31,[],30)["log"]
            group=[e["t"] for e in events if e["event"]=="spawn" and e["id"] in (6,7,8)]
            self.assertEqual(group,[at]*3)
            self.assertEqual(b.cfg["gate_delay"],0 if mode=="periodic" else .2)

    def test_override(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-periodic")
        p=f.build(5)
        p["model"]=dict(p.get("model",{}),gate_delay=.1,spawn_interval=.4)
        b=cls(p,False)
        self.assertEqual((b.cfg["gate_delay"],b.cfg["spawn_interval"]),(.1,.4))

