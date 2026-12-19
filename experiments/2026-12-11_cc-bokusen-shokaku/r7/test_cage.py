import unittest
from cage_check import compare,OUT
from uncertainty import run,summarize

class TestCage(unittest.TestCase):
    def test_split(self):
        path=OUT/'observed/G3A18.json'
        rows=compare(path,2)
        self.assertEqual(rows,compare(path,2))
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual(a['seed'],b['seed'])
            self.assertEqual((a['auto'],b['auto']),((8,5),(9,4)))
            self.assertGreater(a['heavy'][0][1],3.5)
            self.assertLess(b['heavy'][0][1],3.5)

    def test_pull(self):
        updated=[run(('G3A18',seed,0)) for seed in (0,5)]
        self.assertEqual(summarize(updated)['trag_only'],2)
        # Compare archived cage rules with their original global cancel pause.
        current=[run(('G3A18',seed,0),legacy_jumps=True,enemy_cancel_f={},soldier_wait_f=0,legacy_accuracy=True) for seed in (0,5)]
        legacy=[run(('G3A18',seed,0),heal_on_burst=False,legacy_jumps=True,enemy_cancel_f={},soldier_wait_f=0,legacy_accuracy=True) for seed in (0,5)]
        self.assertEqual(summarize(legacy)['trag_only'],1)
        self.assertEqual(summarize(current)['trag_only'],2)
        self.assertTrue(all(x['samples'][3]['blk']==0 for x in current))
        rows=[run(('G3A18',seed,0),potential=3,legacy_jumps=True,enemy_cancel_f={},soldier_wait_f=0,legacy_accuracy=True) for seed in (0,5)]
        result=summarize(rows)
        self.assertEqual(result['reached'],2)
        self.assertEqual(result['trag_only'],2)
        self.assertTrue(all(x['samples'][3]['blk']==3 for x in rows))

if __name__=='__main__':
    unittest.main()

