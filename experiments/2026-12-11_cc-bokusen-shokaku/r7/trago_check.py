"""Verification of the observed pre-burst timing and matched input comparisons."""
import unittest
from trago import Probe,finish,offset,r6,OUT
from statistics import mean

def compare():
    clocks=r6.read(OUT/'trago_frames.json')
    sims=r6.read(OUT/'trago_p2.json')
    scores={}
    for key in next(iter(sims.values()))['full']:
        errors=[v['full'][key]['first']-clocks[n]['onset']['gauge'] for n,v in sims.items()
                if v['full'][key].get('first') is not None]
        scores[key]=dict(reached=len(errors),mae=round(mean(map(abs,errors)),3) if errors else None,
                         captured=sum(bool(v['full'][key].get('fish')) for v in sims.values()))
    return scores

def windup():
    p=r6.read(OUT/'observed/G3A18.json')
    prefix=Probe(p)
    prefix.run(119.55,pause=104.6)
    prefix.cfg['retaliate_cancel']=False
    prefix.run(119.55,pause=108.57)
    out={}
    for ticks in [9,15,16,17,18,19,21]:
        b=prefix.fork(p)
        b.cfg.update(windup=ticks/30,retaliate_cancel=True)
        for e in b.visible():
            if e['name']=='挟潮・来':offset(e,1)
            if e['name']=='浪裏玄跳' and e['pos'][1]<1:offset(e,.2)
        out[ticks]=dict(**finish(b),hits=[(e['t'],e['source'],e['hp']) for e in b.log
                   if e['event']=='hit' and e.get('target')==b.cage_name((6,3))])
    return out

class Checks(unittest.TestCase):
    def test_burst(self):
        p=r6.read(OUT/'observed/G3A18.json')
        b=Probe(p)
        r=finish(b)
        self.assertEqual(r['first'],109.0)
        self.assertEqual(r['fish'],[])
        self.assertEqual(r['captures'],[])
        self.assertEqual(b.cfg['trago_potential'],2)
        self.assertEqual(b.spec[r6.TRAG][1]['potential'],2)
        self.assertEqual(b.spec[r6.TRAG][1]['cost'],15)
        legacy=Probe({**p,'model':{**p.get('model',{}),'trago_potential':3}})
        self.assertEqual(finish(legacy)['captures'][0][0],118.4)

    def test_threshold(self):
        k=643.5*1.18
        self.assertAlmostEqual(k*(4*.20+4*.10),911.196)
        self.assertLess(k*(4*.20+5*.10),1000)
        self.assertGreater(k*(4*.20+6*.10),1000)
        self.assertLess(k*(3*.23+4*.10),1000)
        self.assertAlmostEqual(k*(4*.23+4*.10),1002.3156)

    def test_diagnostic(self):
        v=windup()
        self.assertEqual(v[9]['fish'][0],115.0)
        self.assertEqual(v[17]['fish'][0],115.0)
        self.assertAlmostEqual(v[17]['hits'][0][0],115.0+17/30,places=6)
        self.assertNotEqual(v[17]['states'][-1],[6,2])

if __name__=='__main__':
    scores=compare()
    print(scores)
    r6.save(OUT/'trago_p2_check.json',dict(scores=scores,windup=windup()),True)
    unittest.main()

