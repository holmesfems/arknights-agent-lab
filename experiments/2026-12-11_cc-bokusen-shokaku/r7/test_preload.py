import unittest
from preload import Preload, OUT, r6

class PreloadTests(unittest.TestCase):
    def test_cast_marks_only_in_counterfactual(self):
        p=r6.read(OUT/'observed/G3A18.json')
        t=max(a['t'] for a in p['events'] if a['op']=='skill' and a['name']==r6.TRAG)
        base=Preload(p)
        base.first_tick_f=2
        base.run(119.55,pause=t)
        for cast in (False,True):
            b=base.fork(p)
            b.start_on_cast=cast
            b.run(119.55,pause=t+.01)
            u=b.units[r6.TRAG]
            prior=[e for e in b.visible() if b.in_range(e,u) and e['nerve']>0 and not e['burst']]
            self.assertTrue(prior)
            for e in prior:
                self.assertEqual(bool(e['mark']),cast)
                if cast:self.assertAlmostEqual(e['mark'],t+2/30,places=6)
            self.assertFalse(any(e['mark'] for e in b.visible() if e['burst']))
            b.run(119.55,pause=t+.61)
            for e in prior:
                tick=next(x['t'] for x in b.log if x['event']=='nerve' and x['id']==e['id']
                          and x['t']>=t and abs(x['delta']-75.93)<.01)
                self.assertAlmostEqual(tick,t+(0 if cast else .5)+2/30,places=6)
