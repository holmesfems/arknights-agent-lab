import sys,unittest
sys.path.insert(0,"g28/motion")
from cancel_window import matches,f
from modes import configure

class CancelWindow(unittest.TestCase):
    def setUp(self):
        cls=configure(type("Case",(f.Base,),{}),"direct-nerve-bounce")
        b=self.b=cls(f.build(5),False)
        b.t=0
        self.e=b.enemies[1]=dict(id=1,name="抜山",pos=(0,0),hp=20000,res=0,defense=0,
                                burst=0,nerve=0,hidden=False,para=0,fragile=0)

    def test_boundary(self):
        b,e=self.b,self.e
        u=dict(name=f.battle.TRAG,p=dict(element_elite=1.18))
        for value in [90]*5+[57.2]*6:b.nerve(e,value,u)
        self.assertAlmostEqual(e["nerve"],935.976)
        self.assertEqual(e["burst"],0)
        self.assertAlmostEqual(e["nerve"]+57.2*1.18,1003.472)
        b.nerve(e,57.2,u)
        self.assertGreater(e["burst"],0)
        self.assertEqual(e["nerve"],0)

    def test_before_threshold(self):
        b,e=self.b,self.e
        u=dict(name=f.battle.TRAG,p={})
        b.nerve(e,999.996,u)
        self.assertEqual(e["burst"],0)
        b.nerve(e,.005,u)
        self.assertGreater(e["burst"],0)

    def test_fractional_hp(self):
        b,e=self.b,self.e
        for trace in (True,False):
            b.trace_motion=trace
            e["hp"]=100
            for _ in range(3):b.hit(f.battle.MANTRA,e,10.496,"element")
            self.assertAlmostEqual(e["hp"],68.512)
            u=dict(name=f.battle.MANTRA,hp=100,p=dict(defense=0))
            b.units[u["name"]]=u
            for _ in range(3):b.wound(1,u,10.496,"physical")
            self.assertAlmostEqual(u["hp"],68.512)
            del b.units[u["name"]]

    def test_exclusive_pairs(self):
        obs=[[10,1],[10.1,4],[12,30]]
        pred=[dict(t=10.05,value=2580),dict(t=10.1,value=2838),dict(t=12+5/30,value=2580)]
        self.assertEqual(matches(pred,obs),2)
        self.assertEqual(matches(pred,obs,4),1)
        self.assertEqual(matches([],obs),0)

if __name__=="__main__":unittest.main()
