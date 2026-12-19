import unittest
from windup import M,F,OUT,r6,TickProbe,detail,offset

class WindupTests(unittest.TestCase):
    def setUp(self):
        self.plan=r6.read(OUT/'observed/G3A18.json')

    def test_independent_windups(self):
        config={M:18,F:14}
        b=TickProbe(self.plan,enemy_windup_f=config)
        config[M]=9
        self.assertEqual(b.enemy_windup_f[M],18)
        b.run(85)
        self.assertEqual(b.cfg['windup'],.3)
        self.assertTrue(b.cfg['retaliate_cancel'])
        self.assertTrue(any(x['event']=='hit' and x.get('target')==b.cage_name((3,2))
                            and x['t']==76.4 for x in b.log))

    def test_fork_phase(self):
        a=TickProbe(self.plan,enemy_windup_f={M:18})
        a.run(119.55,pause=108.57)
        for e in a.visible():
            if e['name']=='挟潮・来':offset(e,1)
            if e['name']==F and e['pos'][1]<1:offset(e,.2)
        a.first_tick_f=2
        for wind in (12,13,14,15):
            b=a.fork(self.plan)
            b.enemy_windup_f[F]=wind
            row=detail(b)
            self.assertAlmostEqual((row['hits'][0][0]-row['fish'][0])*30,wind,places=4)
        self.assertNotIn(F,a.enemy_windup_f)

    def test_invalid(self):
        for bad in (-1,1.5,True):
            with self.assertRaises(ValueError):
                TickProbe(self.plan,enemy_windup_f={M:bad})
