import unittest
from copy import deepcopy
from joint import build,Trial,squad

class JointTests(unittest.TestCase):
    def test_adopted(self):
        b=Trial(dict(squad.inputs(),seed=2003))
        b.mode='floor'
        b.fish_cost=2
        self.assertTrue(b.recall_flight)
        self.assertEqual(b.enemy_contact,'air')
        self.assertEqual(b.air_margin,.25)
        self.assertFalse(b.regular or b.coins or b.shadow_local)
        self.assertEqual(b.air_windup_f,39)
        ref=build(50,'world','air39',2003)
        for x in (b,ref):
            x.run(330,pause=173.2)
        self.assertEqual(b.log,ref.log)
        # Keep the old cage assertion on the pre-accuracy baseline input.
        from model import before_accuracy
        b=Trial(before_accuracy(dict(squad.inputs(),seed=2003,model=dict(soldier_wait_f=0))))
        b.mode='floor'
        b.fish_cost=2
        b.run(330,pause=173.2)
        self.assertTrue(any(x['event']=='capture' and x['t']==173.1 and 30 in x['ids'] for x in b.log))

    def test_contact_independent(self):
        for profile,pair in [('base',(False,False)),('regular',(True,False)),
                             ('coins',(False,True)),('both',(True,True))]:
            b=build(50,'world',profile,0)
            self.assertEqual((b.regular,b.coins),pair)
            b.run(330,pause=26)
            self.assertEqual(len([x for x in b.log if x['event']=='cancel' and x['id']==1]),2 if pair[0] else 0)
            self.assertEqual(b.enemies[1]['radius'],1.4)
        with self.assertRaises(ValueError):
            Trial(dict(squad.inputs(),model=dict(enemy_contact='bad')))

    def test_local_clock(self):
        b=build(50,'local','regular39',2003)
        b.run(330,pause=8.44)
        self.assertEqual(len(b.flying_shadows),1)
        self.assertFalse(b.cast_deadlines)
        other=deepcopy(b)
        for x in (b,other):
            x.run(330,pause=26)
        self.assertEqual(b.log,other.log)
        times=[x['t'] for x in b.log if x['event']=='recall_hit']
        self.assertEqual(times,[8.3933333,8.3933333,8.46,8.5933333])
        self.assertEqual([x['t'] for x in b.log if x['event']=='cancel' and x['id']==1],[20.28,24.28])

