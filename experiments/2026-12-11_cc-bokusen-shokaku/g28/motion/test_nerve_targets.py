import sys
import unittest
sys.path.insert(0, "g28/motion")
from writer_turn import configure, f, pair


class NerveTargets(unittest.TestCase):
    def run_hit(self, mode, reverse):
        cls = configure(type("Trial", (f.Base,), {}), mode)
        b = cls.__new__(cls)
        b.trace_motion = False
        a = dict(id=1, pos=(0,0))
        c = dict(id=2, pos=(1.25,0))
        d = dict(id=3, pos=(-1.35,0))
        b.visible = lambda: [d,c,a] if reverse else [a,c,d]
        result = set()
        for x in b.nerve_targets(a,1.3):
            result.add(x["id"])
            if x is a:
                a["pos"] = (-.2,0)
        return result

    def test_snapshot_before_pull(self):
        for reverse in (False, True):
            self.assertEqual(self.run_hit("direct-snap-body", reverse), {1,2})

    def test_existing_live_mode(self):
        self.assertEqual(self.run_hit("direct-body-stamp", False), {1,3})
        self.assertEqual(self.run_hit("direct-body-stamp", True), {1,2})

    def test_isolation(self):
        cls = configure(type("Trial", (f.Base,), {}), "direct-snap-once")
        self.assertEqual(cls.chain_policy, "once")
        self.assertTrue(cls.snapshot_nerve)
        configure(cls,"direct-tile")
        self.assertFalse(cls.snapshot_nerve)
        self.assertIsNone(cls.chain_policy)

    def test_reject_ambiguous_bars(self):
        a,b=(915,470,41),(980,458,70)
        self.assertEqual(pair([b,a]), (a,b))
        self.assertIsNone(pair([a,a,b]))
        self.assertIsNone(pair([a]))

