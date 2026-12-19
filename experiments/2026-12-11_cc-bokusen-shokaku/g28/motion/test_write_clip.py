import sys,unittest
sys.path.insert(0,"g28/motion")
from test_ink import Stub,detectors,WRITER,configure,f
from write_clip import timing

class WriteClip(unittest.TestCase):
    def setUp(self):
        trial=configure(type("Trial",(f.Base,),{}),"direct-write-clip")
        self.s=s=detectors(Stub)()
        s.write_windup=trial.write_windup
        s.write_recovery=trial.write_recovery
        self.e=dict(name=WRITER,id=1,pos=(0,0),stolen=False,stealing=False,
                    hidden=False,stun=0,_scan=1.)
        s.move(self.e,1.,1.,1.)

    def test_frames(self):
        s,e=self.s,self.e
        for j in range(1,37):
            s.move(e,1+j/30,1/30,1.)
            self.assertEqual(s.glyphs[0,0],"Empty" if j<20 else "Camp")
            self.assertEqual("_writing" in e,j<20)
            self.assertEqual("_write_end" in e,20<=j<35)
            self.assertAlmostEqual(s.walk,1+max(j-35,0)/30)
        self.assertEqual([op for t,op in s.log],["write_start","write","write_end"])

    def test_skip(self):
        self.s.move(self.e,3.,2.,1.)
        self.assertAlmostEqual(self.s.walk,3-35/30)
        self.assertNotIn("_write_end",self.e)

    def test_stun(self):
        self.e["stun"]=2.
        self.s.move(self.e,1.5,.5,0.)
        self.assertEqual(self.s.glyphs[0,0],"Empty")
        self.assertNotIn("_write_end",self.e)
        self.assertEqual(self.s.log[-1][1],"write_cancel")

    def test_profile_reset(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-write-clip")
        configure(cls,"direct-write-event")
        self.assertEqual(cls.write_recovery,0.)
        self.assertAlmostEqual(cls.write_windup,20/30)
        configure(cls,"direct-nerve-area")
        self.assertEqual(cls.write_windup,0.)

    def test_width_uses_effective_reach(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-write-line")
        p=f.build(5)
        self.assertAlmostEqual(cls(p,False).cfg["line_radius"],.6)
        self.assertAlmostEqual(cls(dict(p,model={"reach":.15}),False).cfg["line_radius"],.65)
        self.assertAlmostEqual(cls(dict(p,model={"line_radius":.75}),False).cfg["line_radius"],.75)

    def test_ambiguous(self):
        clip=dict(name="Black_Skill",duration=1,events=[("OnAttack",.2),("OnAttack",.3)])
        with self.assertRaises(ValueError):
            timing(dict(spine=[dict(animations=[clip])]),"Skill")

