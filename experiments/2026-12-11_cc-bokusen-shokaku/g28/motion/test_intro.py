import unittest
from viewer import f,simulate
from modes import configure
from intro_timing import build
from normal_marks import measure

class Intro(unittest.TestCase):
    def test_disagreement(self):
        skeletons=[dict(animations=[dict(name="Skill_2_Begin",duration=t)]) for t in (.2,.3)]
        a=build(dict(package="",version="",actors={"char_demo":dict(spine=skeletons)}))
        self.assertEqual(a["clips"]["char_demo"],{})

    def test_onset(self):
        s=[(t/30,t,v) for t,v in enumerate([190,50,175,190,201,204,162,20])]
        self.assertEqual([m["image"] for m in measure(s)],[2])

    def test_release(self):
        r=simulate(f.build(5),61,"direct-intro")
        self.assertFalse(r["errors"])
        log=[x for x in r["log"] if x.get("name")==f.battle.INES]
        starts=[x for x in log if x["event"]=="skill_ready_attack"]
        self.assertTrue(starts)
        for x in starts:
            self.assertAlmostEqual(x["ready"]-x["t"],5/30)
            y=next(y for y in log if y["t"]>=x["t"] and y["event"]=="attack")
            self.assertGreaterEqual(y["t"]+1e-7,x["ready"])
        cls=configure(type("Trial",(f.Base,),{}),"direct-pull-intro")
        self.assertTrue(cls.project_pull)
        configure(cls,"direct-ally")
        self.assertIsNone(cls.entry_clips)

