"""Trigger phase regression for JP Trago X3. No video needed."""
import unittest
from tick import OUT, r6, TickProbe

class Timing(TickProbe):
    def hostile(self,e):
        fresh='swing' not in e
        super().hostile(e)
        if fresh and 'swing' in e:
            self.record('wind_start',id=e['id'],due=e['stop'])

class TimingChecks(unittest.TestCase):
    def test_release_and_interruption(self):
        p=r6.read(OUT/'observed/G3A18.json')
        b=Timing(p)
        b.first_tick_f=2
        self.assertTrue(b.cfg['retaliate_cancel'])
        self.assertFalse(b.cfg['retaliate_aim'])
        b.run(109)
        starts={}
        seen=set()
        for i,x in enumerate(b.log):
            if x['event']=='wind_start':
                starts[x['id']]=x
            if x['event']!='nerve' or x['delta'] not in (90,106.2):continue
            actor=x['id']
            s=starts[actor]
            self.assertAlmostEqual(x['t'],s['due'],places=6)
            self.assertGreater(x['t'],s['t'])
            for y in b.log[i+1:]:
                if y['t']!=x['t']:break
                if y['event']=='cancel' and y['id']==actor:
                    seen.add('cancel')
                if y['event']=='hit' and y['source']==actor:
                    seen.add('hit')
        self.assertEqual(seen,{'hit','cancel'})
