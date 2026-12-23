"""Synthetic hand checks that run without an emulator or captured pictures."""
import unittest
from unittest.mock import patch

import numpy as np

from opening_hand import OpeningHand, ReviewNeeded, unique_ready


def frame(labels, ready=None):
    # Only the cards are painted. The game HUD itself is deliberately mocked.
    rgb = np.zeros((900, 1600, 3), np.uint8)
    cards = []
    for index, label in enumerate(labels):
        x = 1544 - (len(labels) - index - 1) * 148
        art = np.random.default_rng(label).integers(0, 256, (29, 33, 3), dtype=np.uint8)
        art = art.repeat(4, axis=0).repeat(4, axis=1)
        rgb[772:888, x - 85:x + 47] = art
        cards.append({"x": x, "ready": True if ready is None else ready[index]})
    return rgb, {"scene": "battle_paused", "speed": "2x", "cards": cards}


class TestOpeningHand(unittest.TestCase):
    @patch("opening_hand.detect_state")
    def test_cost_swap_then_reflow(self, detect):
        start, detect.return_value = frame([1, 2, 3, 4, 5], [False] * 5)
        hand = OpeningHand(start, {}, ["Fang", "Silver", "Tin", "Shu", "Wisadel"])
        before, detect.return_value = frame([5, 3, 4, 1, 6])
        old = hand.locate(before, "Tin")
        after, detect.return_value = frame([5, 3, 1, 6])
        # R10: the same screen position now points to Wisadel.
        self.assertEqual(hand.locate(after, "Wisadel"), old)
        self.assertNotEqual(hand.locate(after, "Tin"), old)
        with self.assertRaises(ReviewNeeded):
            hand.locate(after, "Shu")

    @patch("opening_hand.detect_state")
    def test_cooldown_and_unknown_card(self, detect):
        start, detect.return_value = frame([1, 2])
        hand = OpeningHand(start, {}, ["A", "B"])
        after, detect.return_value = frame([1, 9], [False, True])
        for name in ("A", "B"):
            with self.assertRaises(ReviewNeeded):
                hand.locate(after, name)

    @patch("opening_hand.detect_state")
    def test_bad_opening(self, detect):
        rgb, detect.return_value = frame([1, 2])
        for labels in (["A"], ["A", "A"], ["A", ""], "AB"):
            with self.assertRaises(ReviewNeeded):
                OpeningHand(rgb, {}, labels)
        same, detect.return_value = frame([1, 1])
        with self.assertRaises(ReviewNeeded):
            OpeningHand(same, {}, ["A", "B"])

    @patch("opening_hand.detect_state")
    def test_unsafe_scene(self, detect):
        rgb, detect.return_value = frame([1, 2])
        hand = OpeningHand(rgb, {}, ["A", "B"])
        for state in ({"scene": "battle_running"}, {"speed": "slow"}, {"cards": []}):
            detect.return_value = {**frame([1, 2])[1], **state}
            with self.assertRaises(ReviewNeeded):
                hand.locate(rgb, "A")
        with self.assertRaises(ReviewNeeded):
            hand.locate(rgb[::2, ::2], "A")

    def test_ambiguous_or_unconfirmed(self):
        card = {"x": 100, "name": "A", "sure": True, "ready": True}
        for choices in ([card, dict(card, x=250)], [dict(card, sure=False)],
                        [dict(card, ready=None)], []):
            with self.assertRaises(ReviewNeeded):
                unique_ready(choices, "A")


if __name__ == "__main__":
    unittest.main()
