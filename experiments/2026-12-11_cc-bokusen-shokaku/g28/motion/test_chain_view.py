import sys
import unittest
sys.path.insert(0, "g28/motion")
from viewer import traces, simulate, f


class ChainView(unittest.TestCase):
    def test_parallel_normal_shot_survives_chain_impact(self):
        name = f.battle.MANTRA
        leg = dict(id=1, pair=2, release=1., name=name, event="chain_impact")
        log = [
            dict(event="attack", t=.9, launch=1., velocity=18, name=name, targets=[2]),
            dict(event="launch", t=1., name=name, target=2, pos=(1,1), destination=(3,0)),
            dict(event="chain_release", t=1., id=1, target=2, pos=(2,0), destination=(3,0), delay=.1),
            dict(leg, t=1.1, target=1, pos=(2.1,0), leg=1),
            dict(leg, t=1.2, target=2, pos=(3,0), leg=2),
            dict(event="impact", name=name, target=2, pos=(3,0), t=1.3)]
        normal, chain = traces(log)
        self.assertEqual(normal["end"], 1.3)
        self.assertEqual((chain["from"],chain["to"]), (1,2))
        self.assertEqual((chain["launch"],chain["end"]), (1.1,1.2))
        self.assertEqual(chain["origin"], (2.1,0))

    def test_chain_legs_in_real_log(self):
        result = simulate(f.build(5), 103, "direct-chain-once")
        log = result["log"]
        chains = [s for s in traces(log) if s.get("anim")=="Chain"]
        self.assertTrue(chains)
        for s in chains:
            self.assertGreater(s["end"],s["launch"])
            self.assertTrue(any(e["event"] in ("chain_impact","chain_miss") and e["leg"]==2
                                and e["t"]==s["end"] and e["target"]==s["to"] for e in log))

