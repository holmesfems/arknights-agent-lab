"""Regression checks for the observed north turn, using local emulator logs."""
import unittest
from live_compare import FILM

@unittest.skipUnless(all((FILM/f'G3A{k}/index.jsonl').exists() for k in (68,70)), 'local recordings required')
class RidgeTurn(unittest.TestCase):
    def test_two_changes_required(self):
        from ridge_turn import check, recorded_actions, rows, align_ready
        actions=recorded_actions(align_ready(rows(70))[0])
        self.assertEqual(actions[32]['pos'], [6,0])
        self.assertEqual(actions[41]['name'],'バグパイプ')
        actions[26]['t']=94.82
        a,b,c,d,*_=check(actions)
        for case in (a,b,c,d):
            self.assertFalse(case['errors'])
        self.assertEqual(len(a['removed']),2)
        self.assertEqual(len(d['removed']),1)
        for case in (a,b,c):
            self.assertGreater(case['fish26'][3][2],1)
        self.assertEqual(d['fish26'][3][2],0)
        self.assertEqual(d['leaks'][0]['id'],26)
        self.assertAlmostEqual(d['leaks'][0]['t'],152.7,places=1)

    def test_other_drone(self):
        from ridge_turn import check, recorded_actions, rows, align_ready
        actions=recorded_actions(align_ready(rows(68))[0])
        self.assertEqual(actions[32]['pos'],[5,0])
        d=check(actions)[3]
        self.assertFalse(d['errors'])
        self.assertGreater(d['fish26'][3][2],1)
if __name__=='__main__':
    unittest.main()
