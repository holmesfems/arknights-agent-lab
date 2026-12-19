"""Replay the saved action lists and check selection of targets."""
import unittest
from coin_policy import HERE,json,run_until_ines
from coin_window import TIMES,trial,sim

class CoinReplay(unittest.TestCase):
    def test_fixed(self):
        for seed in [2712,2805,2839]:
            with self.subTest(seed=seed):
                a=json.loads((HERE/f'coin_win_{seed}.json').read_text('utf8'))['events']
                self.assertEqual(tuple(e['t'] for e in a[41:43]),TIMES[78])
                b=run_until_ines(a,seed,False)
                self.assertEqual(b.cfg['coin_radius'],3.75)
                self.assertNotIn('hostile',vars(b))
                self.assertTrue(any(r['event']=='coin_miss' and r['id']==31 for r in b.log))
                r=b.run(500)
                self.assertEqual((r['outcome'],b.life,b.kills,b.done),('VICTORY',1,57,len(a)))
    def test_later_withdrawal(self):
        for seed in (2903,2996):
            win=json.loads((HERE/f'coin79_win_{seed}.json').read_text('utf8'))
            b=run_until_ines(win['events'],seed,False,win['k'])
            self.assertEqual(b.run(500)['outcome'],'VICTORY')
            self.assertEqual((b.life,b.kills,b.done),(1,57,len(win['events'])))
    def test_observed_targets(self):
        b=sim(2601)
        b.run(500,pause=147)
        for k in range(74,78):
            shots=trial(b,*TIMES[k],3.97,.6,0,.18,1)
            self.assertEqual([x[-1] for x in shots if x[1]=='coin'],['ドローン@5,0','トラゴーディア'])
if __name__=='__main__':unittest.main()
