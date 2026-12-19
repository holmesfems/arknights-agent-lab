"""Hand layouts observed in MuMu at 1600 x 900, including A113."""
import unittest

import numpy as np

from play import ready_stone_x


class ReadyStoneTests(unittest.TestCase):
    def test_first_card_in_each_late_hand(self):
        for count, x in enumerate((1085, 929, 780, 634), start=4):
            with self.subTest(cards=count):
                frame = np.zeros((900, 1600, 3), dtype=np.uint8)
                frame[822:842, x-15:x+15] = 230
                self.assertEqual(ready_stone_x(frame), x)

    def test_cooldown_and_ambiguity(self):
        frame = np.zeros((900, 1600, 3), dtype=np.uint8)
        frame[800:850, 1060:1110] = (220, 50, 50)
        self.assertIsNone(ready_stone_x(frame))
        for x in (1085, 929):
            frame[822:842, x-15:x+15] = 230
        self.assertIsNone(ready_stone_x(frame))
        self.assertIsNone(ready_stone_x(frame[::2, ::2]))
