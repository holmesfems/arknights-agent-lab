import unittest
from tick import TickProbe, OUT, r6, detail, offset

class TickTests(unittest.TestCase):
    def test_recurrence(self):
        p=r6.read(OUT/'observed/G3A18.json')
        # Archived burst sequence before soldier movement delay.
        p.setdefault("model",{})["soldier_wait_f"]=0
        b=TickProbe(p)
        b.run(119.55,pause=104.6)
        b.cfg['retaliate_cancel']=False
        b.run(119.55,pause=108.57)
        for f in (30,2):
            m=b.fork(p)
            m.cfg['retaliate_cancel']=True
            m.first_tick_f=f
            for e in m.visible():
                if e['name']=='挟潮・来':offset(e,1)
                if e['name']=='浪裏玄跳' and e['pos'][1]<1:offset(e,.2)
            d=detail(m)
            self.assertAlmostEqual(d['fish'][0],d['first']+5+f/30,places=6)
            x=next(x for x in m.log if x['event']=='burst' and x['t']==d['fish'][0])
            logs=[a for a in m.log if a['event']=='nerve' and a['id']==x['id']
                  and d['first']<=a['t']<=x['t']]
            ticks=[a['t'] for a in logs if abs(a['delta']-75.93)<.01]
            self.assertEqual(len(ticks),6)
            for i,t in enumerate(ticks):
                self.assertAlmostEqual(t,d['first']+i+f/30,places=6)
            self.assertAlmostEqual(logs[-1]['total'],1063.06,places=2)
        self.assertEqual(b.first_tick_f,30)

    def test_normal_replay(self):
        p=r6.read(OUT/'observed/G3A18.json')
        for f,t in [(30,109),(2,107.4)]:
            b=TickProbe(p)
            b.first_tick_f=f
            row=detail(b)
            self.assertEqual(row['first'],t)
            self.assertFalse(row['fish'])
