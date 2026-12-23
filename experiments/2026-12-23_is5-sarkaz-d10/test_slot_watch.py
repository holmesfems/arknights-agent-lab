"""Offline checks for the free-slot pause signal."""
import unittest

from slot_watch import SlotWatch


class TestSlotWatch(unittest.TestCase):
    def test_r06_observed_free_slots(self):
        watch = SlotWatch()
        # Two simulated HUD samples for each observed value, no timing claims.
        for free in (6, 6, 4, 4, 3, 3, 4):
            self.assertIsNone(watch.check(free))
        self.assertEqual(watch.check(4), "slots 3->4")

    def test_missed_or_invalid_read_breaks_confirmation(self):
        watch = SlotWatch(0)
        for free in (1, None, 1, -1, 1, True, 1, "1", 1, 0):
            self.assertIsNone(watch.check(free))

    def test_falling_or_transient_count(self):
        watch = SlotWatch()
        for free in (0, 6, 6, 5, 5, 4, 5, 5, 0, 0, 1, 0):
            self.assertIsNone(watch.check(free))
        self.assertEqual(watch.baseline, 0)


if __name__ == "__main__":
    unittest.main()
