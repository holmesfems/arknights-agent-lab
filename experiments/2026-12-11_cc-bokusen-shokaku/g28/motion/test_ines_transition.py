import sys,unittest
sys.path.insert(0,"g28/motion")
from ines_transition import f,extract
from modes import configure

class Transition(unittest.TestCase):
    def test_composition(self):
        c=type("Trial",(f.Base,),{})
        k=f.battle.OPS[f.battle.INES]["id"]
        for stem in ("direct-local-bounce","direct-nerve-bounce"):
            for suffix in ("transition","begin","knives"):
                configure(c,stem+"-"+suffix)
                self.assertEqual(c.chain_speeds,(30,4))
                self.assertTrue(c.ines_expiry)
                self.assertEqual(c.local_turn,stem=="direct-local-bounce")
                self.assertEqual(bool(c.entry_clips),suffix!="knives")
                self.assertEqual(bool(c.ally_clips),suffix!="begin")
                if c.entry_clips:self.assertEqual(c.entry_clips[k]["Skill_2_Begin"],5/30)
                if c.ally_clips:self.assertEqual(c.ally_clips[k]["Attack"],(14/30,1))
            configure(c,stem)
            self.assertIsNone(c.entry_clips)
            self.assertIsNone(c.ally_clips)

    def test_no_cross_pair(self):
        name=f.battle.INES
        def row(t,event,target=1):return dict(name=name,target=target,t=t,event=event)
        log=[row(90,"launch"),row(90.9,"end"),row(91,"launch"),row(91.1,"impact",2),
             row(91.2,"miss"),row(92,"launch"),row(92.1,"impact")]
        out=extract(log,[dict(t=91,contact=91.1),dict(t=92,contact=92.1)])
        self.assertEqual(out["window_count"],2)
        self.assertNotIn("contact_error",out["shots"][0])
        self.assertEqual(out["shots"][1]["contact_error"],0)

if __name__=="__main__":unittest.main()
