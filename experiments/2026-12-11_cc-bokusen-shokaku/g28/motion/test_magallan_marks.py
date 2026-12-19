import unittest
from magallan_marks import flashes
from viewer import f,simulate
from modes import configure

class Magallan(unittest.TestCase):
    def test_pause_boundary(self):
        frames=[(t,i,None,v) for i,(t,v) in enumerate([
            (0,0),(.03,220),(.06,586),(.21,45),(.24,390),(.27,5),
            (.9,400),(.94,0),(1.7,340),(1.73,500),(1.76,510)])]
        self.assertEqual(flashes(frames),[[.06,2],[1.7,8]])

    def test_entry_and_release(self):
        r=simulate(f.build(5),62.41,"direct-mag-entry")
        self.assertFalse(r["errors"])
        marks=[x for x in r["log"] if x.get("name")==f.battle.MAG]
        enter=next(x for x in marks if x["event"]=="entry")
        self.assertFalse(enter["protected"])
        self.assertEqual(enter["frames"],30)
        shots=[x for x in marks if x["event"]=="launch"]
        self.assertEqual(len(shots),3)
        for j,shot in enumerate(shots):
            self.assertAlmostEqual(30*(shot["t"]-enter["until"]),19+48*j,places=4)

    def test_independent_mode(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-mag-attack")
        self.assertNotIn("char_248_mgllan",cls.deploy_clips)
        self.assertEqual(cls.mag_clip,(19/30,33/30))
        self.assertIsNone(cls.ally_clips)
        configure(cls,"direct-rank")
        self.assertIsNone(cls.mag_clip)
        self.assertIsNone(cls.deploy_clips)

