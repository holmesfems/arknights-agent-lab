import unittest
from fast_cage import plan86,T,WaitStone
from upper_corner import turn

NAME='トラゴーディア'
def model(**extra):
    return WaitStone(dict(T,events=plan86(33.13,104,175),seed=3106,
                          model=dict(ines_s2_dp='launch',ines_s2_windup_f=9,**extra)))

class Ridge8(unittest.TestCase):
    def test_delay_scoped_to_active_profile(self):
        base=model()
        b=model(trago_s3_impact_f=1,nerve_splash=1.3)
        self.assertEqual(base.spec[NAME][0],b.spec[NAME][0])
        self.assertEqual(base.spec[NAME][1],model().spec[NAME][1])
        self.assertEqual(b.spec[NAME][1]['delay'],1/30)
        self.assertEqual(b.run(500,pause=35),b)
        fork=b.fork(b.plan)
        for run in [b,fork]:
            self.assertEqual(run.run(500,pause=58),run)
            hits=[r['t'] for r in run.log if r.get('target')==8 and r['event']=='hit']
            bursts=[r['t'] for r in run.log if r.get('id')==8 and r['event']=='burst']
            self.assertAlmostEqual(hits[0],41.16667,places=4)
            self.assertEqual([round(t,2) for t in bursts],[45.27,55.57])
            self.assertEqual(run.units[NAME]['p']['delay'],1/30)
        b.run(500,pause=65)
        self.assertFalse(b.units[NAME]['active'])
        self.assertEqual(b.units[NAME]['p'].get('delay'),base.spec[NAME][0].get('delay'))

    def test_invalid_clock(self):
        for bad in (True,-1,.5):
            with self.assertRaises(ValueError):
                model(trago_s3_impact_f=bad)
        with self.assertRaises(ValueError):
            model(trago_s3_impact_f=1,shot_travel=.15)

    def test_explicit_checkpoint_is_preserved(self):
        e=dict(air=False,_path=[('MOVE',(4,-1),3),('MOVE',(4,0),2),('MOVE',(5,0),None)])
        old=e['_path'][:]
        turn(e,.5,0)
        self.assertEqual(e['_path'],old)

if __name__=='__main__':unittest.main()
