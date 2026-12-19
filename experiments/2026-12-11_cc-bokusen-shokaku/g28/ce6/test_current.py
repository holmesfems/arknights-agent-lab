"""Production defaults, separate from calibration-only sweeps."""
import unittest
from combat import CE

class Current(unittest.TestCase):
    def test_default_and_takeover(self):
        for skip, expected in [(0,(41,0,5219)),(1,(40,1,5832)),(3,(40,1,6012))]:
            with self.subTest(skip=skip):
                b=CE.current()
                self.assertTrue(b.pre_move_tracking and b.overlap_contact and b.shared_scan)
                self.assertFalse(b.wind_contact)
                steps=[(f,a) for f in sorted(b.actions) for a in b.actions[f] if a[0]!='spawn']
                for f,a in steps[len(steps)-skip:]:
                    b.actions[f].remove(a)
                r=b.run_frames()
                self.assertEqual((r['kills'],r['leaks'],r['frame']),expected)
                samples=[x for x in r['log'] if x['event']=='power_sample']
                self.assertTrue(any(x['phase']=='impact' and x['applied_atk']!=x['release_atk'] for x in samples))
                self.assertTrue(all(x['phase']=='release' for x in samples if x['volley']))

