"""No video decoding, private evaluation observations, or device access."""
import unittest

from g25_data import OUT, SPLIT, action, digest, read


class DataTests(unittest.TestCase):
    def test_group_separation(self):
        data = read(OUT/"inventory.json")
        self.assertEqual(data["split_sha256"], digest(OUT/"split.json"))
        self.assertEqual(len(data["files"]),202)
        seen = {}
        for item in data["files"]:
            for key in (item["group"],item["sha256"]):
                self.assertEqual(seen.setdefault(key,item["split"]),item["split"])
        self.assertFalse(set(SPLIT["validation"]) & set(SPLIT["holdout"]))

    def test_placement_override(self):
        step = dict(id="mag",op="deploy",dir="right",lab_pos=[2,1])
        self.assertEqual(action(step,5)["pos"],[2,1])
        step = dict(id="drone",op="device",tx=1155,ty=545,select_first=True,expect_cost_drop=True)
        self.assertEqual(action(step,8)["pos"],[7,4])
        step.update(id="block138",expect_stone_cooldown=True)
        self.assertEqual(action(step,8)["value"],"Stone")

    def test_no_state_injection(self):
        for folder in ("validation","log","sync","onset"):
            for name,obs in read(OUT/folder/"observed.json").items():
                self.assertTrue(obs["censored"])
                events = read(OUT/folder/f"{name}.json")["events"]
                self.assertEqual([e["t"] for e in events], sorted(e["t"] for e in events))
                self.assertLessEqual(events[-1]["t"],obs["end"])
                for event in events:
                    self.assertNotIn("dp",event)
                    self.assertNotEqual(event["op"],"anchor")

    def test_clock_only_changes_time(self):
        for name in ("D02","E05"):
            def payload(folder):
                doc = read(OUT/folder/f"{name}.json")
                for e in doc["events"]:
                    e.pop("t")
                return doc
            self.assertEqual(payload("log"),payload("sync"))
            self.assertEqual(payload("sync"),payload("onset"))

    def test_overlay_crosscheck(self):
        rows = {r["frame"]:r for r in read(OUT/"water8-clock.json")}
        self.assertGreater(rows[2040]["orange_s"]-rows[2039]["orange_s"],.5)
        for i in (2044,2045):
            self.assertLess(abs(rows[i]["cursor_s"]-rows[i]["extrapolated_1x_s"]),.2)
