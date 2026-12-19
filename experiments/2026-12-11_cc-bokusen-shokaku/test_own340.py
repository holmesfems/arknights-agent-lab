"""Run with the same PYTHONPATH as test_v2_run."""
import unittest
from own340_sim.replay340 import build, ACTIONS, Video2, sim16
from own340_sim.window340 import tail
from v2_sim import CLOSURE, T, MANTRA


class Own340Test(unittest.TestCase):
    def test_exchange_and_redeploy(self):
        p = build()
        b = sim16(p,108524,31,Video2)
        self.assertFalse(b.errors)
        self.assertEqual((15,-5), (b.spec[CLOSURE][0]["cost"], b.spec[CLOSURE][0]["floor"]))
        m = b.spec[MANTRA][0]
        self.assertEqual([m[k] for k in ("cost","atk","cd","paralyze","retain")],
                         [19,873,64,1.7,.18])
        self.assertEqual((b.price(T),b.price(MANTRA)),(16,28))
        swap = next(x for x in b.log if x["event"]=="silver_swap")
        self.assertEqual((swap["low_cost"],swap["high_cost"]),(15,11))
        self.assertEqual(Video2(build()).spec[MANTRA][0]["cost"],19)

    def test_plan(self):
        p = build()
        self.assertEqual([r["game_t"] for r in ACTIONS],[a["t"] for a in p["events"][:len(ACTIONS)]])
        self.assertEqual([x["t"] for x in p["events"] if 204<x["t"]<211 and x.get("value")=="Stone"],[205.])
        self.assertEqual([x["t"] for x in p["events"] if x["t"]>=238 and x.get("value")=="Stone"][:1],[258.6])

    def test_burst(self):
        p=build()
        p["model"]["medic_windup_frames"]=9
        b=sim16(p,108524,141.5,Video2)
        self.assertFalse(b.errors)
        self.assertEqual(sum(x["event"]=="medic_cancel" for x in b.log),1)
        hits=[x for x in b.log if x["event"]=="hit" and x["source"]==T and x["target"]==29 and x["t"]==141.5]
        self.assertEqual([x["kind"] for x in hits],["arts","arts"])
        self.assertGreaterEqual(b.enemies[29]["stun"],144.5)

    def test_tail(self):
        late=tail(246.8)
        self.assertEqual(late.errors[0]["action"]["name"],T)
        self.assertTrue(any(x["event"]=="death" for x in late.log))
        self.assertEqual(tail().errors[0]["action"]["value"],"Stone")
        b=tail(dp=17)
        self.assertFalse(b.errors)
        self.assertEqual(sum(x["event"]=="skill" and 261<x["t"]<=262 for x in b.log),3)
        self.assertEqual(b.price(T),22)

