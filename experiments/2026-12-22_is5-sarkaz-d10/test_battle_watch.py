"""Offline regression checks. Run this file from the experiment directory."""
import unittest

from battle_watch import LifeWatch


class TestLifeWatch(unittest.TestCase):
    def test_r04_before_loss(self):
        watch = LifeWatch()
        # Observations 695 to 700. No synthetic interpolation between frames.
        for life in (5, 5, 5, 5, 5):
            self.assertIsNone(watch.check(life))
        self.assertEqual(watch.check(4), "life 5->4")

    def test_blank_reads_and_recovery(self):
        watch = LifeWatch(10)
        for life in (None, None, 10, None, None):
            self.assertIsNone(watch.check(life))
        self.assertEqual(watch.check(None), "life unreadable")

    def test_recheck_starts_new_interval(self):
        self.assertTrue(LifeWatch(5).check(4))
        self.assertIsNone(LifeWatch(4).check(4))

    def test_noisy_higher_read_does_not_change_baseline(self):
        watch = LifeWatch()
        for life in (6, 66, 6):
            self.assertIsNone(watch.check(life))
        self.assertEqual(watch.check(0), "life 6->0")


if __name__ == "__main__":
    unittest.main()
