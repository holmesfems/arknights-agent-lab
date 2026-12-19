import unittest
from viewer import simulate,f
from modes import configure
from counter_wave import counters,np


class Pulse(unittest.TestCase):
    def test_isolated(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-pulse")
        p=f.build(5)
        self.assertTrue(Trial(p,False).cfg["mag_center"])
        p["model"]=dict(p.get("model",{}),mag_center=False)
        self.assertFalse(Trial(p,False).cfg["mag_center"])
        configure(Trial,"direct-closure")
        self.assertFalse(Trial.mag_center_motion)

    def test_pulse_boundary(self):
        p=f.build(5)
        for mode in ("direct-closure","direct-pulse"):
            result=simulate(p,90,mode)
            self.assertFalse(result["errors"])
            pulses=[e for e in result["log"] if e["event"]=="pulse_target"]
            self.assertTrue(pulses)
            self.assertEqual(any(not x["center"] for x in pulses),mode=="direct-closure")

    def test_counter(self):
        def rows(values):
            return [(i/30,i,np.full((25,31,3),v,dtype=np.uint8),None) for i,v in enumerate(values)]
        obs=counters({"A05":rows([9]*5+[10]*5),"C01":rows([9]*5+[10]*5+[11]*5)})
        self.assertEqual(obs["A05"]["events"][10]["first"][1],5)
        self.assertEqual(obs["C01"]["events"][11]["first"][1],10)

