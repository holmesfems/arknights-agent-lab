"""Offline regression tests for the extended roster and the frozen evaluation sets."""
import unittest
from study import HERE,MODEL,Run50,CoinContact,assess,read,inputs
from squad import Battle,SAI,MANTRA,EY
from reduce import drop

class ReplayTests(unittest.TestCase):
    def test_shared_engine(self):
        self.assertIs(Run50.run,Battle.run)
        from unittest.mock import patch
        with patch.object(Battle,"attack",autospec=True,side_effect=Battle.attack) as shared:
            Run50(inputs()).run(34,[],10)
            self.assertTrue(shared.called)
        self.assertIs(Run50.victory,Battle.victory)
        self.assertEqual(len(inputs()['loadout']),13)
        self.assertEqual(len(inputs()['events']),71)

    def test_no_hidden_operator(self):
        p=inputs()
        del p['loadout'][SAI]
        with self.assertRaises(ValueError):
            Run50(p)
        self.assertAlmostEqual(Run50(drop(EY)).buff[MANTRA],.08)
        self.assertAlmostEqual(Run50(inputs()).buff[MANTRA],.32)

    def test_initial_sp_dp(self):
        b=Run50(inputs())
        b.run(1,[],10)
        self.assertEqual(b.actions[0]['after'],dict(dp=0,slots=4,sp={SAI:23}))

    def test_cancel(self):
        for delay,expected in [(0,[37]),(3.7,[])]:
            result=assess(27597,model=dict(MODEL,cancel_pause=delay))
            self.assertEqual(result['write'],expected)

    def test_observations_are_passive(self):
        for name in ['sample','candidate']:
            d=read(HERE/(name+'.json'))
            b=CoinContact(d['plan'])
            replay=b.run(330,[],10)
            self.assertEqual(b.t,d['summary']['end'])
            self.assertEqual(b.kills,d['summary']['kills'])
            self.assertEqual(replay['outcome'],d['summary']['strict'])
            self.assertEqual(len(b.actions),d['summary']['executed'])
            self.assertFalse(b.victory())

    def test_seed_sets(self):
        expected=[*range(2000,2256),*range(27500,27628),*range(280100,280164)]
        for branch in ['Q','R']:
            d=read(HERE/('control_'+branch+'.json'))
            self.assertEqual([v['seed'] for v in d['trials']],expected)
        g=read(HERE/'baseline.json')['groups']
        self.assertEqual([v['seed'] for group in g.values() for v in group['trials']],expected)
        for group in read(HERE/'confirm.json')['groups'].values():
            self.assertEqual([v['seed'] for v in group['trials']],list(range(281200,281216)))

if __name__=='__main__':
    unittest.main()

