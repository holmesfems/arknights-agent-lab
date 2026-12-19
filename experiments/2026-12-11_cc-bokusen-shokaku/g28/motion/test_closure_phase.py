import unittest
from modes import configure
from viewer import f, simulate


class ClosurePhase(unittest.TestCase):
    def test_modes(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-closure")
        self.assertEqual(Trial.closure_normal_phase,19/30)
        self.assertTrue(Trial.retry_lost_aim)
        configure(Trial,"direct-mantra")
        self.assertIsNone(Trial.closure_normal_phase)

    def test_default_timer(self):
        plan=f.build(5)
        def events(mode):
            result=simulate(plan,40,mode)
            self.assertFalse(result["errors"])
            return [x for x in result["log"] if x.get("name")==f.battle.CLOSURE]
        old=events("direct-mantra")
        new=events("direct-closure")
        end=next(e["t"] for e in new if e["event"]=="end")
        self.assertEqual([x for x in new if x["t"]<end],[x for x in old if x["t"]<end])
        self.assertFalse(any(e["event"]=="resume_normal" for e in old))
        attacks=[e for e in new if e["event"]=="attack" and e["t"]>=end]
        self.assertEqual(attacks[0]["t"],end)
        for event in attacks:
            self.assertAlmostEqual(30*(event["launch"]-event["t"]),19,places=4)
            self.assertEqual(event["velocity"],10)
        self.assertEqual(sum(e["event"]=="launch" and e["t"]>=end for e in new),8)

