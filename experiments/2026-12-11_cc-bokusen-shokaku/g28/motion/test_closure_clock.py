import unittest
from closure_clock import detect,match


class MarkerTests(unittest.TestCase):
    def test_flash(self):
        samples=[(0,1,8),(.1,2,10),(.14,3,23),(.18,4,2),(.21,5,14),(1.1,6,12)]
        self.assertEqual(list(detect(samples)),[(.1,2),(1.1,6)])

    def test_keep_cycle_across_clock_jump(self):
        obs=[dict(t=t) for t in (1.3,2.56,3.57)]
        shots=[dict(t=t,target=t) for t in range(1,5)]
        self.assertEqual(match(obs,shots,"trial"),3)
        self.assertEqual([x["trial"]["target"] for x in obs],[1,2,3])

    def test_retry_breaks_cycle(self):
        obs=[dict(t=t) for t in (1,2,3)]
        shots=[dict(t=t,target=1) for t in (1.25,2.65)]
        self.assertEqual(match(obs,shots,"trial"),2)
        self.assertNotIn("trial",obs[1])

    def test_missing_release(self):
        obs=[dict(t=t) for t in (1,2,3)]
        shots=[dict(t=t,target=1) for t in (1,3)]
        self.assertEqual(match(obs,shots,"trial"),2)
        self.assertNotIn("trial",obs[1])
        self.assertEqual(obs[2]["trial"]["error_F"],0)

