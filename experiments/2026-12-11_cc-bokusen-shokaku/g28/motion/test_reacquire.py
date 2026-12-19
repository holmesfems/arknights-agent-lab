"""Integration check for immediate reacquisition in a crowded battle."""
import unittest
from viewer import f, simulate


class Reacquire(unittest.TestCase):
    def test_next_target_on_failed_release_tick(self):
        log=simulate(f.build(5),40,"direct-mantra")["log"]
        pending={}
        failures={}
        retries=[]
        for x in log:
            name=x.get("name")
            if x["event"]=="attack":
                failed=failures.pop(name,None)
                if failed and failed["t"]==x["t"]:
                    self.assertTrue(set(x["targets"]).isdisjoint(failed["targets"]))
                    self.assertGreater(x["launch"],x["t"])
                    retries.append(name)
                pending[name]=x
            elif x["event"]=="launch_failed":
                self.assertEqual(x["ready"],x["t"])
                self.assertLessEqual(x["t"],pending[name]["launch"]+1e-7)
                failures[name]=x
        self.assertIn(f.battle.CLOSURE,retries)

