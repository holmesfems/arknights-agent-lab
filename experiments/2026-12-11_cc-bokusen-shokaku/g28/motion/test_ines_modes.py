import unittest
from viewer import f,simulate,traces
from modes import configure


class InesMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r=simulate(f.build(5),110,"direct-ines")
        if r["errors"]:raise ValueError(r["errors"])
        cls.log=[x for x in r["log"] if x.get("name")==f.battle.INES]

    def test_isolated(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-ines")
        self.assertTrue(Trial.ines_split_motion)
        configure(Trial,"direct-pulse")
        self.assertFalse(Trial.ines_split_motion)

    def test_trajectory(self):
        shots=traces(self.log)
        self.assertTrue(shots)
        self.assertTrue(all(s["anim"]=="Attack" for s in shots))
        self.assertTrue(any(len(s["path"])>1 for s in shots))

    def test_direct(self):
        attacks=[x for x in self.log if x["event"]=="attack"]
        self.assertEqual({x["anim"] for x in attacks},{"Combat","Attack"})
        hit=False
        for x in attacks:
            if x["anim"]=="Combat":
                self.assertEqual(x["velocity"],0)
                self.assertEqual(x["launch"],x["impact"])
                if any(y["event"]=="impact" and y["t"]==x["launch"] and y["target"] in x["targets"] for y in self.log):
                    hit=True
            else:
                self.assertEqual(x["velocity"],10)
                self.assertIsNone(x["impact"])
        self.assertTrue(hit)

