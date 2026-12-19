import unittest
from viewer import f,simulate,traces
from modes import configure

class Selection(unittest.TestCase):
    def test_survivor(self):
        class Trial(f.Base):
            def visible(self):return list(self.enemies.values())
            def in_range(self,e,u):return e["inside"]
        b=object.__new__(Trial)
        def foe(i,t,inside=True):
            return dict(id=i,remaining=t,inside=inside,hidden=False,block=None,air=False)
        anchor=foe(1,5,False)
        old=foe(2,3)
        fresh=foe(3,1)
        b.enemies={x["id"]:x for x in (anchor,old,fresh)}
        p=dict(targets=2)
        self.assertEqual(b.mantra_targets({},p,[anchor,old]),[anchor,fresh])
        self.assertEqual(b.mantra_targets({},p,[anchor]),[anchor,fresh])
        b.keep_secondary=True
        self.assertEqual(b.mantra_targets({},p,[anchor,old]),[anchor,old])
        self.assertEqual(b.mantra_targets({},p,[anchor]),[anchor,fresh])
        del b.enemies[1]
        self.assertEqual(b.mantra_targets({},p,[anchor,old]),[old,fresh])
        del b.enemies[2]
        self.assertEqual(b.mantra_targets({},p,[anchor,old]),[])

    def test_view(self):
        events=[dict(event="attack",name="M",targets=[1,2],velocity=18,t=1,launch=1.7),
                dict(event="lock",name="M",initial=[1,2],targets=[1,3],t=1.7)]
        for i in (1,3):
            events.append(dict(event="launch",name="M",target=i,t=1.7,pos=(1,2,0),destination=(2,2,0)))
            events.append(dict(event="impact",name="M",target=i,t=1.8))
        shots=traces(events)
        self.assertEqual([x["outcome"] for x in shots],["impact","reselected","impact"])
        self.assertEqual(shots[-1]["start"],1.7)

    def test_scope(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-combined")
        self.assertTrue(Trial.late_secondary and Trial.scaled_hostile)
        plan=f.build(5)
        self.assertTrue(Trial(plan,False).cfg["swing_scaled"])
        plan.setdefault("model",{})["swing_scaled"]=False
        self.assertFalse(Trial(plan,False).cfg["swing_scaled"])
        configure(Trial,"direct-income")
        self.assertFalse(Trial.late_secondary or Trial.scaled_hostile)

    def test_frame_grid(self):
        events=simulate(f.build(5),112,"direct-frames")["log"]
        cycles=[x for x in events if x["event"]=="hostile_cycle"]
        self.assertTrue(cycles)
        for x in cycles:
            for t in (x["ready"],x["release"]):
                self.assertAlmostEqual(t*30,round(t*30),places=4)

    def test_launch(self):
        r=simulate(f.build(5),112,"direct-combined")
        self.assertFalse(r["errors"])
        logs=[x for x in r["log"] if x.get("name")==f.battle.MANTRA]
        locks=[x for x in logs if x["event"]=="lock"]
        self.assertTrue(any(x["targets"]!=x["initial"] for x in locks))
        for x in locks:
            actual=[y["target"] for y in logs if y["event"]=="launch" and y["t"]==x["t"]]
            self.assertEqual(actual,x["targets"])
            self.assertLessEqual(len(set(actual)),2)

