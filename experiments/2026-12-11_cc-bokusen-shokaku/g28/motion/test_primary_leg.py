import unittest,sys
sys.path.insert(0,"g28/motion")
import test_chain_policy
from viewer import traces,f
from modes import configure

class PrimaryLeg(unittest.TestCase):
    def setup_case(self):
        return test_chain_policy.ChainPolicy().setup_case("tile-primary")

    def test_lone_leg(self):
        b,e,m=self.setup_case()
        del b.enemies[2]
        b.jump(e,m)
        self.assertEqual(len(b.pending),3)
        due,unit,profile,amount,targets=b.pending[-1]
        self.assertAlmostEqual(due,2.6)
        self.assertEqual(profile["_jump"],(2.5,1,None,1))
        self.assertEqual(targets,[e])
        self.assertEqual(amount,185)
        self.assertEqual(e["jumps"],0)
        self.assertEqual(b.events[-1][0],"chain_primary")
        self.assertEqual(e["jump_at"],4)
        b.t=5
        b.enemies[2]=dict(e,id=2)
        b.jump(e,m)
        self.assertEqual(len(b.pending),3)

    def test_no_phantom_flight(self):
        self.assertEqual(traces([dict(event="chain_primary",t=1,id=1,target=1,delay=.1),
            dict(event="chain_impact",t=1.1,leg=1,target=1,id=1,release=1,pair=None,pos=(0,0))]),[])

    def test_instant(self):
        b,e,m=self.setup_case()
        b.cfg["jump_flight"]=0
        b.enemies[2]["hidden"]=True
        hits=[]
        b.hit=lambda *args:hits.append(args)
        b.jump(e,m)
        self.assertEqual(hits,[(f.battle.MANTRA,e,185,"element")])

    def test_cast_reset(self):
        b,e,m=self.setup_case()
        b.jump(e,dict(m,order=4))
        self.assertFalse(e.get("jumps"))
        for mode in ("tile-primary","local-primary","nerve-primary"):
            cls=configure(type("Trial",(f.Base,),{}),"direct-"+mode)
            self.assertEqual(cls.chain_policy,"primary")
            self.assertIsNone(configure(cls,"direct-tile").chain_policy)

