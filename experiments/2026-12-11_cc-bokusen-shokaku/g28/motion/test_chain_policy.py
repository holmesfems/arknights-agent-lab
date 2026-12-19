import unittest
import sys
sys.path.insert(0, "g28/motion")
from viewer import f
from modes import configure


class ChainPolicy(unittest.TestCase):
    def setup_case(self, policy):
        cls = configure(type("Trial", (f.Base,), {}), "direct-"+policy)
        b = cls.__new__(cls)
        b.t = 1.
        b.trace_motion = True
        b.cfg = dict(jump_range=2, jump_in_area=True, jump_priority=True,
                     no_jump_queue=False, jump_flight=.1)
        b.pending = []
        b.affected = lambda *args: True
        b.events = []
        b.record = lambda event, **kw: b.events.append((event, kw))
        m = dict(order=3, end=12, atk=100, p=dict(chain=1.85, chain_interval=1.5))
        b.units = {f.battle.MANTRA:m}
        b.enemies = {i:dict(id=i, pos=(i,0), life=1, remaining=i, hidden=False, para=2)
                     for i in (1,2)}
        e = b.enemies[1]
        b.paralyze(e, 2)
        self.assertEqual([round(shot[0],2) for shot in b.pending], [1.1,1.2])
        self.assertEqual(e["jumps"], 1)
        b.t = 2.49
        b.jump(e,m)
        self.assertEqual(len(b.pending), 2)
        b.t = 2.5
        return b,e,m

    def test_lost_lock_does_not_redirect(self):
        b,e,m = self.setup_case("chain-lock")
        b.enemies[3] = dict(b.enemies.pop(2),id=3)
        b.jump(e,m)
        self.assertEqual(b.events[-1][1]["reason"], "lost_pair")
        self.assertEqual(len(b.pending), 2)
        self.assertEqual(e["jumps"], 0)

    def test_select_at_release(self):
        b,e,m = self.setup_case("tile-once")
        b.enemies[3] = dict(b.enemies.pop(2),id=3)
        b.jump(e,m)
        self.assertEqual(b.pending[-1][-1][0]["id"],3)
        self.assertEqual(e["jumps"],0)

    def test_empty_at_release(self):
        for mode,expected in [("tile",4),("chain-once",2),("tile-lock",2)]:
            b,e,m = self.setup_case(mode)
            b.enemies[2]["hidden"] = True
            b.jump(e,m)
            b.t += 1
            b.enemies[2]["hidden"] = False
            b.jump(e,m)
            self.assertEqual(len(b.pending),expected)

    def test_new_cast_drops_old_queue(self):
        b,e,m = self.setup_case("chain-lock")
        b.jump(e,dict(m,end=30))
        self.assertFalse(e.get("jumps"))
        self.assertEqual(len(b.pending),2)

    def test_config_reset(self):
        cls = configure(type("Trial", (f.Base,), {}), "direct-chain-once")
        self.assertEqual(cls.chain_policy, "once")
        self.assertIsNone(configure(cls, "old").chain_policy)

