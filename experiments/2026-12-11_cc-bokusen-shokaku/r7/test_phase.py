import unittest
from lag import LagModel,C,OUT,r6
from align import fit
from activation import shift

class Checks(unittest.TestCase):
    def test_needs_evidence(self):
        self.assertIsNone(fit(85,94,None,94,9))
        self.assertIsNone(fit(85,93.9,85,93.9,9))
        self.assertEqual(fit(85.48,94.41,85.416216,94.454054,9),(85.4333333,94.4333333))

    def test_queued(self):
        p=r6.read(OUT/'inputs/G3A15.json')
        b=LagModel(p,delays=C)
        r=b.run(5)
        accepted=next(e for e in b.log if e['event']=='accepted')
        cast=next(e for e in b.log if e['event']=='skill')
        self.assertAlmostEqual(cast['t']-accepted['t'],10/30,places=6)
        base=LagModel(p,delays=C)
        self.assertIs(base.run(5,pause=.4),base)
        self.assertTrue(base.waiting_casts)
        self.assertEqual(base.fork(p).run(5),r)

    def test_no_sp_credit(self):
        p=r6.read(OUT/'inputs/G3A15.json')
        m=LagModel(p,delays={('マントラ',3):10})
        m.run(96)
        self.assertEqual(m.errors[0]['reason'],'insufficient SP')
        q=r6.read(OUT/'observed/G3A15.json')
        b=LagModel(q,delays={('マントラ',3):10})
        b.run(96)
        self.assertFalse(b.errors)
        self.assertEqual(len([e for e in b.log if e['event']=='accepted']),1)

    def test_observed(self):
        for n,d in r6.read(OUT/'activation.json').items():
            self.assertLess(d['ready'],d['panel_off'])
            self.assertLess(d['panel_off'],d['resume'])
            self.assertIn(d['orange']-d['resume'],(9,10))
            self.assertEqual(d['orange'],r6.read(OUT/'bars.json')[n]['mantra_s3']['orange'])

if __name__=='__main__':
    unittest.main()

