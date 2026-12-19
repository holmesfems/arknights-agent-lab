import unittest

import battle_history as h


class History(unittest.TestCase):
    def test_plans_are_unanchored(self):
        for label in h.LABELS:
            a = h.plan(label)
            self.assertEqual(set(a), {"contract", "events", "loadout"})
            self.assertEqual(a["events"], sorted(a["events"], key=lambda e: e["t"]))
            for e in a["events"]:
                self.assertIn(e["op"], {"device", "retreat", "deploy", "skill"})
                self.assertTrue({"dp", "income", "refund", "cooldown", "kills", "source"}.isdisjoint(e))
            self.assertEqual(len(a["loadout"]), 8 if a["contract"] == "five" else 7)

    def test_resumed_record(self):
        actions = h.plan("fox-record")["events"]
        self.assertFalse(any(e["op"] == "retreat" and e["name"] == "イネス" for e in actions))
        self.assertEqual([(e["t"], e["pos"]) for e in actions if e["t"] > 107],
                         [(107.29, [6, 2]), (113.75, [9, 5])])
        self.assertEqual(h.plan("mag-record"), h.plan("D02"))

    def test_variants_retain_clone(self):
        water = h.plan("water8")
        for label in "ABCD":
            cand = h.plan(label)
            self.assertEqual(h.variant(water, label), cand)
            changed = [e for e, old in zip(cand["events"], water["events"], strict=True) if e != old]
            self.assertEqual(len(changed), 2 if label == "D" else 1)
            self.assertTrue(all(e["op"] == "deploy" for e in changed))
            if label in "ACD":
                clone, = [e for e in cand["events"] if e.get("value") == "Clone"]
                self.assertEqual(changed[0]["pos"], clone["pos"])
        self.assertEqual(water, h.plan("water8"))

    def test_last_same_time_and_failure(self):
        actual = h.read(h.ROOT / "observed.json")
        self.assertEqual(h.checkpoints(actual["water8"])[154.76], [23, 0, 0])
        self.assertEqual(h.checkpoints(actual["seven23"])[157.09], [23, -1, 4])
        self.assertFalse(any(e.get("value") == "Fortune" for e in h.plan("seven23")["events"]))

    def test_alignment_and_pre_error_subset(self):
        actual = h.read(h.ROOT / "observed.json")
        frames = [dict(t=t, kills=k+1, dp=d-2, slots=s)
                  for t, (k, d, s) in h.checkpoints(actual["seven23"]).items()]
        data = dict(frames=frames, valid=False, errors=[dict(t=10)], log=[],
                    metrics=dict(leaks=[dict(t=5)], deaths=[]))
        result = h.compare("seven23", actual, data)
        self.assertEqual(result["mae"], dict(kills=1, dp=2, slots=0))
        self.assertEqual(result["slots_exact"], len(frames))
        self.assertEqual(result["before_first_error_or_leak"]["n"], sum(f["t"] < 5 for f in frames))
        frames.pop()
        with self.assertRaises(ValueError):
            h.compare("seven23", actual, data)


if __name__ == "__main__":
    unittest.main()
