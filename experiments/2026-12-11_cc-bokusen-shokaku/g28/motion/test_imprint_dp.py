import unittest
from viewer import f,simulate

class ImpactIncome(unittest.TestCase):
    def test_expiry_keeps_inflight_damage(self):
        def events(mode):
            r=simulate(f.build(5),26,mode)
            self.assertFalse(r["errors"])
            return [e for e in r["log"] if e.get("name")==f.battle.INES or e.get("source")==f.battle.INES]
        a,b=map(events,("direct-imprint","direct-imprint-active"))
        def of(l,k):return [e for e in l if e["event"]==k]
        for k in ("launch","impact","hit"):
            self.assertEqual(of(a,k),of(b,k))
        self.assertEqual(len(of(a,"attack_dp")),10)
        self.assertEqual(len(of(b,"attack_dp")),9)
        self.assertEqual(of(a,"attack_dp")[:-1],of(b,"attack_dp"))
        expiry=of(a,"skill")[0]["t"]+12
        self.assertTrue(any(e["t"]>expiry for e in of(b,"impact")))
        self.assertLess(of(b,"attack_dp")[-1]["t"],expiry)

