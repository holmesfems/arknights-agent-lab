import unittest
from viewer import f
from modes import configure

class NervePhase(unittest.TestCase):
    def test_roster(self):
        cls=type("Trial",(f.Base,),{})
        for mode,pot,phase,area in [("potential",2,None,False),("nerve-area",2,2,True),
                                   ("nerve-area3",2,3,True),("stone-rank",3,None,False)]:
            b=configure(cls,"direct-"+mode)(f.build(5),False)
            self.assertEqual(b.cfg["trago_potential"],pot)
            self.assertEqual(b.first_nerve_frames,phase)
            self.assertEqual(b.profile_nerve_radius,area)

    def test_explicit_potential(self):
        p=f.build(5)
        p["model"]=dict(p.get("model",{}),trago_potential=3)
        b=configure(type("Trial",(f.Base,),{}),"direct-nerve-area")(p,False)
        self.assertEqual(b.cfg["trago_potential"],3)

    def test_first_only(self):
        for mode,frames in [("nerve2",2),("nerve3",3),("potential",30)]:
            b=configure(type("Trial",(f.Base,),{}),"direct-"+mode)(f.build(5),False)
            e=dict(id=1,name="test",hidden=False,burst=0,nerve=0,mark=0)
            b.enemies[1]=e
            u=dict(name=f.battle.TRAG,active=True,atk=10,p=dict(element_tick=.1))
            b.t=1
            b.nerve(e,5,u)
            b.t+=1/30
            b.nerve(e,5,u)
            self.assertAlmostEqual(e["mark"],1+frames/30,places=6)
            self.assertEqual(e["dot"],1)
            self.assertEqual(e["nerve"],10)

