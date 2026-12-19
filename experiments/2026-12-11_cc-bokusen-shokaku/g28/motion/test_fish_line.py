import unittest
from fish_line import fit,predict,f,configure

class FishLine(unittest.TestCase):
    def test_coverage(self):
        rows=[(i/30,i,880-5.5*i/30,495,84) for i in range(65)]
        self.assertAlmostEqual(fit(rows)["speed"],.05,delta=.002)
        self.assertIsNone(fit(rows[:24]))
        self.assertIsNone(fit(rows[:30]))

    def test_modes(self):
        cls=type("Trial",(f.Base,),{})
        for mode,turn,rank in [("stone-rank",True,True),("resume",True,False),("imprint-active",False,False)]:
            configure(cls,"direct-"+mode)
            b=cls(f.build(5),False)
            self.assertEqual(b.stage.rejoin_motion,turn)
            self.assertEqual(b.stone_route_priority,rank)
            self.assertTrue(b.active_impact_dp and b.stage.diagonal_exit)

    def test_automatic_stone(self):
        p=f.build(5)
        ranked=predict(p,"direct-stone-rank")
        nearest=predict(p,"direct-resume")
        self.assertFalse(ranked["errors"] or nearest["errors"])
        self.assertFalse(nearest["horizontal"] or nearest["hits"])
        self.assertTrue(ranked["horizontal"] and ranked["double"])
        self.assertEqual([e["manual"] for e in ranked["pair"]],[False,True])
        self.assertAlmostEqual(ranked["hits"][1]-ranked["hits"][0],2/30,places=6)
        self.assertFalse(ranked["dives"])

