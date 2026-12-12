import unittest

import numpy as np

from reference_clock import fit


class ReferenceClockTests(unittest.TestCase):
    def test_pause_reversal_and_second_stamp(self):
        expected = np.r_[np.zeros(20), np.arange(0, 21, .2),
                         np.full(16, 21.), np.arange(21, 65, .1)]
        phase = (expected + 18) % 40
        x = np.round(np.minimum(phase/38, (40-phase)/2) * 500)
        data = np.c_[np.arange(len(x))/10, x, x]
        data[61:63, 1:] = 0
        game = fit(data, 2)
        np.testing.assert_allclose(game, expected, atol=.21)
        self.assertTrue(np.all(np.diff(game) >= 0))

    def test_no_battle(self):
        with self.assertRaises(ValueError):
            fit(np.zeros((3, 3)), 10)
