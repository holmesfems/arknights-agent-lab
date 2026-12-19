"""Run from the experiment directory with python -B g5/test_goal5.py."""
import unittest
from compare import load,delta,revised,OPTIONS,DATA,PASSES,OUT,read,archive,HERE
from observe import grab,measure,templates,hp,locate,cv
from wall import face,transition

class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refs=templates()

    def test_frozen(self):
        self.assertEqual(revised(),DATA['spawns'])
        p,_=archive('G3A14')
        self.assertEqual(p,read(HERE/'inputs/G3A14.json'))

    def test_failed_drone(self):
        p,l=archive('G3A16')
        self.assertEqual([o['status'] for o in l['stream'] if o['id']=='second_drone'],['failed','logged'])
        self.assertEqual([(e['t'],e['pos']) for e in p['events'] if e.get('value')=='Drone'],
                         [(109.58,[6,0]),(142.06,[3,1]),(160.59,[3,1])])

    def test_image_labels(self):
        self.assertEqual(measure(grab('G3A18',6135),self.refs).get('D'),'Empty')
        self.assertEqual(measure(grab('G3A14',7110),self.refs).get('D'),'Fish')
        self.assertIsNone(hp(grab('G3A14',6225)))
        self.assertIn(hp(grab('G3A14',6410))[1],range(39,46))
        self.assertIsNone(locate(grab('G3A14',5340),self.refs[2]))

    def test_holdout(self):
        a=load('G3A18')
        for start,lag in zip(PASSES,[.62,.96,1.33]):
            d=delta(a,start,{})
            self.assertGreater(d['n'],10)
            self.assertAlmostEqual(d['free_lag_s'],lag,delta=.1)
            self.assertIsNone(d['dx'])
        result,_=transition(a,face(grab('G3A14b',422)))
        self.assertEqual(result['frames'],[7724,7725])

    def test_regression(self):
        for name in ('G3A14','G3A15','G3A16','G3A18'):
            results=read(OUT/(name+'.scores.json'))
            self.assertEqual(set(results),set(OPTIONS))
            self.assertEqual(len({sum(v['glyphs'].values()) for v in results.values()}),1)
            self.assertLess(results['field']['wall_removed'],read(OUT/'wall.json')[name]['gauge'][0])
        self.assertEqual(read(OUT/'G3A18.scores.json')['both']['strict_error'][0][1],'glyph unavailable')

if __name__=='__main__':
    unittest.main()

