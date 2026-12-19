"""Replay and timing checks for recorded 7-op attempts (local film required for integration)."""
import unittest
from live_anchor import *
class Anchors(unittest.TestCase):
    def test_gauge(self):
        img=np.zeros((900,1600,3),np.uint8)
        for width in (0,20,75,150):
            img[676:680,1449:1449+width]=255
            self.assertEqual(gauge(img),round(800*width/151))
    def test_ready_requires_evidence(self):
        sample=[dict(id='mantra',game_t=85.86),dict(id='to_knife',game_t=88.15,gauge_s=85.827),
                dict(id='mantra_s3',game_t=94.8,observed=dict(skill_ready=True)),
                dict(id='check95',game_t=98.3),dict(id='to107',game_t=99.7,gauge_s=98.357)]
        self.assertEqual(align_ready(sample)[0][2]['game_t'],94.89)
        self.assertEqual(sample[2]['game_t'],94.8)
        sample[2]['observed']={}
        self.assertEqual(align_ready(sample)[1],[])
    @unittest.skipUnless((FILM/'G3A68/index.jsonl').exists(),'local recordings required')
    def test_pair(self):
        for k,pos,misses in [(67,[9,3],0),(68,[9,5],3)]:
            with self.subTest(k=k):
                self.assertEqual(recorded_actions(rows(k))[36]['pos'],pos)
                a=replay(k)
                self.assertFalse(a['errors'])
                self.assertEqual(len(a['samples']),13)
                self.assertEqual(sum(x[2]!=x[3] for x in a['samples']),misses)
                self.assertNotEqual(a['samples'][-1][4],a['samples'][-1][5])
if __name__=='__main__':unittest.main()
