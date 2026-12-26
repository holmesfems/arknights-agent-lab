"""File-only checks of the post-battle health-bar analysis."""
from copy import deepcopy
import unittest

from diagnose import AFTER
from extract import load
from impacts import inspect_impacts
from reflection import analyze, detect


class ReflectionTest(unittest.TestCase):
    def test_simultaneous_drops_only(self):
        # The hidden gourd gauge appears on hit. Recovery is not another hit.
        rows = [dict(clip="test",v=i,F=i,red=0.,caster=1.,box=0.) for i in range(100)]
        for i,r in enumerate(rows):
            if i>=10:
                r["box"]=.90
            if i>=51:
                r["box"]=.83
            if i>=72:
                r["box"]=.76
            if 10<=i<35:
                r["caster"]=.85
            if 51<=i<54:
                r["caster"]=.75
            if i==18:
                r["red"]=.16
        # No change from the caster by itself. No change from the gourd by itself.
        rows[41]["caster"]=.85
        hits=detect(rows)
        self.assertEqual([(r["F"],r["kind"]) for r in hits],[(10,"splash"),(51,"normal")])

    def test_recompute(self):
        data=load(AFTER/"reflection.json")
        self.assertEqual(data,analyze(data["events"]))
        self.assertEqual(data["groups"]["normal"]["n"],4)
        self.assertEqual(data["groups"]["splash"]["n"],7)
        self.assertLess(data["return_fit"]["0.2"]["mean_abs_fraction"],
                        data["return_fit"]["0.4"]["mean_abs_fraction"])
        self.assertEqual([e["hp"] for e in data["hp_checks"] if e["last_hit_matches"]],[11200])
        self.assertTrue(data["before_last"]<data["hp_fit"]<=data["through_last"])
        self.assertEqual(data["fixed_hits_no_heal"]["first_lethal_hit"],8)
        self.assertGreater(data["fixed_hits_no_heal"]["total"],data["fixed_hits_no_heal"]["caster_hp"])

    def test_incomplete_sequence(self):
        records = deepcopy(load(AFTER/"reflection.json")["events"])
        with self.assertRaisesRegex(ValueError,"last gauge"):
            analyze(records[:-1])
        with self.assertRaisesRegex(ValueError,"nondecreasing"):
            analyze([records[0],*records])

    def test_radius_alone_cannot_explain_first_hit(self):
        probe=inspect_impacts()
        self.assertEqual(probe,load(AFTER/"impacts.json"))
        early=probe["observed_reflection_F"][0]
        self.assertEqual({early-x["reflection_F"][0] for x in probe["variants"]},{56})
        self.assertTrue(all(x["result"]["win"] for x in probe["variants"]))


if __name__=="__main__":
    unittest.main()
