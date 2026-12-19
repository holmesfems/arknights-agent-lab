import sys,unittest
sys.path.insert(0,"g28/motion")
from ines_switch import switch,sequence,f
from modes import configure
from random import Random

class InesSwitch(unittest.TestCase):
    def test_width_and_rank(self):
        c=configure(type("Case",(f.Base,),{}),"direct-local-bounce-transition-aura")
        b=c(f.build(5),False)
        area={(3,2)}
        e=dict(pos=(3.65,2),block_width=.2)
        self.assertFalse(b.overlaps(e,area))
        self.assertTrue(b.aura_overlap(e,area))
        self.assertFalse(b.overlaps(e,area))
        e["pos"]=(3.65,2.65)
        self.assertFalse(b.aura_overlap(e,area))
        e["pos"]=(3.62,2.66)
        self.assertTrue(b.aura_overlap(e,area))
        e["block_width"]=.1
        self.assertFalse(b.aura_overlap(e,area))
        configure(c,"direct-local-bounce-transition")
        self.assertFalse(c.aura_body)

    def test_disk(self):
        c=configure(type("Case",(f.Base,),{}),"direct-local-bounce-aura")
        b=c(f.build(5),False)
        r=Random(14)
        e={}
        for j in range(400):
            x,y=e["pos"]=(r.uniform(-1,10),r.uniform(-1,6))
            w=e["block_width"]=r.choice([.1,.2,.5,.55])
            for i in range(-1,11):
                for k in range(-1,7):
                    hit=max(0,abs(x-i)-.5)**2+max(0,abs(y-k)-.5)**2<=w*w+1e-8
                    self.assertEqual(b.aura_overlap(e,{(i,k)}),hit)

    def test_direction(self):
        self.assertEqual(switch([151,160,162]),2)
        self.assertEqual(switch([156,155,159]),3)
        self.assertRaises(ValueError,switch,[152,158,150])
        log=[dict(event="launch",t=71+j,name=f.battle.INES,target=n,destination=(x,1,0))
             for j,(n,x) in enumerate(((1,3),(2,2),(2,2)))]
        obs=dict(switch=2,launches=[dict(t=71+j,uncertain=j==1) for j in range(3)])
        self.assertFalse(sequence(log,obs)["match"])
        log[1]["destination"]=(4,1,0)
        a=sequence(log,obs)
        self.assertTrue(a["match"])
        self.assertEqual(a["error"],[0,0])
if __name__=="__main__":unittest.main()
