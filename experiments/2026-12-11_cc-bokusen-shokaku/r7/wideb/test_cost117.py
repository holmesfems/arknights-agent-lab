"""Full replay regression on a selected seed, not an estimate of clear rate."""
import unittest
from cost117 import P,N,shifted,replay,report


class SevenStoneCosts(unittest.TestCase):
    def test_hud(self):
        for t,total,dp in [(287.2,78,18),(286,75,21)]:
            with self.subTest(t=t):
                p=shifted(P,78,t)
                b=replay(3185,p,watch=True)
                self.assertIs(b.run(500,pause=294.3),b)
                self.assertEqual(b.dp,dp)
                self.assertEqual(report(b),[363.8,57,'VICTORY',True,1])
                self.assertEqual(b.cost_watch.total,total)
                self.assertEqual(len(b.cost_watch.rows),sum(e.get('value')=='Stone' for e in p['events']))
                self.assertEqual(b.done,len(p['events']))
                self.assertEqual([x['target'] for x in b.log if x['event']=='coin' and x['id'] in (54,55)],
                                 ['ドローン@7,1']*2+['ドローン@7,2']*2)
                self.assertTrue(all(x['ok'] for x in b.checks))
    def test_natural(self):
        b=replay(3185,N,('dp','late'),watch=True)
        self.assertEqual(report(b),[354.5333333,57,'VICTORY',True,1])
        self.assertEqual(b.cost_watch.total,79)
        self.assertEqual([x['t'] for x in b.cost_watch.warnings()],[159.6,165.5,214,260,287.2])
        self.assertEqual(b.cost_watch.warnings()[1]['best']['t'],163.6666667)

if __name__=='__main__':unittest.main()
