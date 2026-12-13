"""Synthetic regression and recorded checkpoints. Run as a separate process."""
import unittest
from unittest.mock import patch
import shoal,regress,ready,replay
from battle_stage import KEY,FISH,WRITER
from battle import WANG,INES,MANTRA,CLONE
class Revision(unittest.TestCase):
    def setUp(self):
        self.r=regress.Rules()
        self.r.setUp()
        self.b,self.s=self.r.b,self.r.s
    def dive(self,p):
        e=self.r.add(len(self.b.enemies),pos=p)
        self.s._dive(e,p,0)
        return e
    def test_two_exits_blocked(self):
        for fish in [False,True]:
            for reverse in [False,True]:
                self.setUp()
                cells=[(3,1),(4,2)][::(-1 if reverse else 1)]
                self.s.glyphs[cells[0]]='Fortune'
                if fish:self.dive(cells[1])
                else:self.s.glyphs[cells[1]]='Fortune'
                a=self.dive((3,2))
                self.s._hop(a)
                self.assertEqual((a['hidden'],a['pos']),(False,(3,3)))
                self.assertEqual(self.s.glyphs[cells[0]],'Fortune')
                self.assertEqual(self.s.glyphs[cells[1]],'Fish' if fish else 'Fortune')
    def test_soft_tie(self):
        for soft in [True,False]:
            self.setUp()
            self.s.previous_tie=soft
            self.s.drones_block=True
            self.s.drone_tiles={(3,2)}
            a=self.dive((4,2))
            self.s._hop(a)
            self.assertEqual(a['pos'],(4,3))
            self.s._hop(a)
            self.assertEqual(a['pos'],(3,3) if soft else (4,2))
    def test_trapped(self):
        self.s.glyphs[3,2]='Fortune'
        self.s.glyphs[4,3]='Camp'
        a=self.dive((4,2))
        self.s._hop(a)
        self.assertTrue(a['hidden'])
        self.s._hop(a)
        self.assertFalse(a['hidden'])
        self.assertEqual(len(self.s.swimmers),0)
        self.assertEqual(self.s.events[-1]['t'],8)
        replay.ReplayStage._hop(self.s,a)
        self.assertEqual(self.s.events[-1]['t'],8)
    def test_expiry(self):
        b=self.b
        b.create(WANG,(1,1),'right',b.spec[WANG][0])
        for i in (1,2):self.r.add(i)['air']=i==2
        for t in [0,2]:
            b.t=t
            b.stones[(4,3)]={0:2,1:2}
            b.stone_due[(4,3)]=t
            b.stones_fire()
        for t,remaining in [(2.1,[6,6,8,8]),(6.1,[8,8]),(8.1,[])]:
            b.t=t
            b.advance(.1)
            for e in b.enemies.values():self.assertEqual(e['stone_slows'],remaining)
    def test_shadow(self):
        before=self.b.slots()
        self.b.action(dict(op='deploy',name=INES,pos=[3,3],facing='up',cost=0))
        self.assertEqual(self.b.slots(),before)
    def test_gate(self):
        b=self.b
        b.create(MANTRA,(6,2),'right',b.spec[MANTRA][0])
        for i,flag in enumerate((True,False)):
            b.cfg['red_gate']=flag
            b.spawn(i,KEY[WRITER],4)
            e=b.enemies[i]
            self.assertEqual(e.get('para_due')==.1,flag)
            self.assertEqual(e['next'],4.5)
    def test_contact_control(self):
        from test_g25_mech import Contact
        with patch.dict(shoal.MODEL,first_interval=0):
            suite=unittest.defaultTestLoader.loadTestsFromTestCase(Contact)
            result=unittest.TestResult()
            suite.run(result)
            self.assertTrue(result.wasSuccessful(),result.failures)
    def test_sp(self):
        p=shoal.load('g25_data/validation/A01.json')
        r=shoal.simulate(p)
        self.assertIsNone(r['metrics'])
        self.assertIsNotNone(r['partial_metrics'])
        self.assertEqual(r['errors'][0]['reason'],'insufficient SP')
        self.assertEqual(ready.adjust(p,0)[0],p)
        revised,report=ready.adjust(p)
        self.assertTrue(report['result']['valid'])
        self.assertNotEqual(p,revised)
    def test_timing(self):
        r=shoal.simulate(shoal.load('water8'),125,True,[119.6,122.05])
        f,g=r['frames'][:2]
        self.assertIn(CLONE,g['units'])
        self.assertEqual(sum(e['block']==self.b.cage_name((6,3)) for e in f['enemies'].values()),5)
        cancels=[a for a in r['log'] if a['event']=='cancel']
        self.assertTrue(cancels)
        for a in cancels:self.assertAlmostEqual(a['resume']-a['t'],3.7,places=3)
if __name__=='__main__':unittest.main(verbosity=2)
