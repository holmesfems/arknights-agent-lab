import sys,unittest
sys.path.insert(0,"g28/motion")
from viewer import f,traces
from modes import configure

class Bounce(unittest.TestCase):
    def setUp(self):
        cls=configure(type("Trial",(f.Base,),dict(trace_motion=True)),"direct-tile-bounce")
        b=self.b=cls(f.build(5),False)
        self.assertEqual(b.chain_speeds,(30,4))
        b.t=0
        b.motion_3d=False
        m=dict(name=f.battle.MANTRA,p=dict(burst_scale=1.1),active=True,pos=(0,0))
        b.units[m["name"]]=m
        a,c=[dict(id=i,name="test",pos=(x,0),hp=hp,hidden=False,burst=0,defense=0,res=0,fragile=0)
             for i,x,hp in [(1,1,20),(2,1.25,10000)]]
        b.enemies.update({1:a,2:c})
        b.chain_leg(m,2983,m["pos"],a,0,1,2,1)["_bounce"]=c

    def step(self,i):
        self.b.t=round(i/30,7)
        self.b.land()

    def test_impact_state_and_lethal_first(self):
        b=self.b
        b.enemies[1]["burst"]=1
        b.enemies[2]["burst"]=1
        self.step(1)
        self.assertNotIn(1,b.enemies)
        b.enemies[2]["burst"]=0
        self.step(2)
        self.step(3)
        hits=[x for x in b.log if x["event"]=="hit"]
        self.assertEqual([(x["burst_multiplier"],x["nominal"],x["amount"]) for x in hits],
                         [(1.1,3281.3,20),(1,2983,2983)])
        self.assertEqual([round(x["end"]*30) for x in traces(b.log)],[1,3])

    def test_lost_first(self):
        b=self.b
        del b.enemies[1]
        self.step(1)
        self.assertFalse(b.flights)
        self.assertEqual(traces(b.log)[0]["outcome"],"chain_miss")
        self.assertEqual(b.enemies[2]["hp"],10000)

    def test_lost_second(self):
        self.step(1)
        self.b.enemies[2]["hidden"]=True
        self.step(2)
        self.assertEqual(traces(self.b.log)[1]["outcome"],"chain_miss")

    def test_moving_and_retreat(self):
        self.step(1)
        self.b.enemies[2]["pos"]=(1.5,0)
        del self.b.units[f.battle.MANTRA]
        for i in (2,3,4):self.step(i)
        self.assertEqual(self.b.enemies[2]["hp"],10000)
        self.step(5)
        self.assertEqual(self.b.enemies[2]["hp"],7017)

if __name__=="__main__":unittest.main()
