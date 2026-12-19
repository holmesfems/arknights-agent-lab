import unittest
from goal5_corner import corners,walk
from goal5_run50 import Trial,squad
from copy import deepcopy

class SoldierTests(unittest.TestCase):
    def trial(self,**opts):
        b=Trial(dict(squad.inputs(),model=opts,seed=0))
        b.mode='deployment'
        b.fish_cost=2
        return b

    def test_move_only(self):
        b=self.trial()
        b.run(23,pause=21.8)
        soldiers=[e for e in b.visible() if e['name']=='操戈']
        self.assertEqual(len(soldiers),2)
        self.assertTrue(all(e['pos']==(9,2) for e in soldiers))
        self.assertTrue(any(e['hp']<e['max_hp'] for e in soldiers))
        fork=deepcopy(b)
        for trial in (b,fork):
            trial.run(23,samples=[22.3,22.34,22.6,22.64])
            for enemy in soldiers:
                spawn=enemy['t']
                for row in trial.frames:
                    if row['t']>=22.3:
                        y=row['enemies'][str(enemy['id'])]['pos'][1]
                        self.assertEqual(y>2,row['t']>spawn+1.4+1e-6)
        self.assertEqual(b.log,fork.log)
        old=self.trial(soldier_wait_f=0)
        old.run(23,pause=21.8)
        self.assertTrue(all(old.enemies[e['id']]['pos'][1]>2 for e in soldiers))

    def test_bad_wait(self):
        for f in (False,-1,2.5):
            with self.assertRaises(ValueError):self.trial(soldier_wait_f=f)

    def test_turns(self):
        nodes=[(0,0),(0,1),(0,2),(1,2),(2,2),(2,1),(2,0)]
        self.assertEqual(corners(nodes),[(0,0),(0,1.5),(1.5,1.875),(2,0)])
        self.assertEqual(walk(corners(nodes),1.5),(0,1.5))
        self.assertEqual(corners([(0,0),(1,0),(0,0)]),[(0,0),(1,0),(0,0)])
        self.assertEqual(corners([(0,0),(1,1),(2,1)]),[(0,0),(1,1),(2,1)])

