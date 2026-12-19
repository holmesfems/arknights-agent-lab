import sys,unittest
sys.path.insert(0,"g28/motion")
from water_timing import build
from water_window import missing,f
from modes import configure


class Water(unittest.TestCase):
    def test_metadata(self):
        clips=[]
        events=[]
        for name in ("Start","A_Start","B_Start","Change_A","Change_B",
                     "Attack","A_Attack","B_Attack","A_Combat","B_Combat"):
            attack=name.endswith(("Attack","Combat"))
            clips.append(dict(name=name,duration=.8 if attack else 1,
                              events=[("OnAttack",.3)] if attack else []))
            if attack:
                events.append(dict(animation=name,event="OnAttack",frames=9))
        self.assertEqual(build(clips,events,4)["event"],9)
        with self.assertRaises(ValueError):
            build(clips,events[:-1],4)
        clips[1]["duration"]=.5
        with self.assertRaises(ValueError):
            build(clips,events,4)

    def test_visibility(self):
        self.assertIsNone(missing([44,0,44]))
        self.assertEqual(missing([44,44,0,0,33]),2)

    def make(self,mode):
        b=configure(type("Trial",(f.Base,),{"trace_motion":True}),"direct-"+mode)(f.build(5),False)
        u=b.create("水影",(4,2),"up",dict(hp=2000,defense=257,atk=302,block=1,
                     type="physical",interval=1.5,grid="◎",air=False),token=True)
        return b,u

    def test_guard_boundary(self):
        for mode,immune in (("water-motion",False),("water-entry",True),("water-expose",True)):
            b,u=self.make(mode)
            self.assertEqual(u["_enter_until"],1)
            self.assertEqual(u.get("_exposed",0),int(mode=="water-expose"))
            b.t=29/30
            hp=u["hp"]
            b.wound(1,u,50,"arts")
            self.assertEqual(hp==u["hp"],immune)
            b.t=1
            prev=u["hp"]
            b.wound(1,u,50,"arts")
            self.assertLess(u["hp"],prev)

    def test_copy_cancels_entry(self):
        for mode,frames in (("water-change",20),("water-expose",0)):
            b,u=self.make(mode)
            b.t=.5
            b.device(dict(op="device",value="Copy",pos=[4,2],facing="up",cost=0,t=b.t))
            self.assertEqual(b.motion_speed(u),4)
            self.assertAlmostEqual(u["_enter_until"],.5+frames/30)
            self.assertLessEqual(u["_protected_until"],b.t)
            self.assertLessEqual(u.get("_exposed",0),b.t)

    def test_mode_reset(self):
        cls=type("Trial",(f.Base,),{})
        for mode in ("water-expose","water-change","tile"):
            configure(cls,"direct-"+mode)
        self.assertIsNone(cls.water_clip)
        self.assertFalse(cls.water_hidden or cls.water_change or cls.water_guard)

