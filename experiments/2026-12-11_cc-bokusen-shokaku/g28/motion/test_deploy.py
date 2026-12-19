import unittest
from viewer import f,simulate
from modes import configure
from deploy_timing import build

class Deployment(unittest.TestCase):
    def test_boundary(self):
        for mode,frames in [('direct-born',6),('direct-arrival',30),('direct-guard',6)]:
            cls=configure(type("Trial",(f.Base,),{"trace_motion":True}),mode)
            b=cls(f.build(5),False)
            b.t=1
            n=f.battle.INES
            u=b.create(n,(3,0),"up",b.spec[n][0])
            hp=u["hp"]
            self.assertEqual(u.get("_enter_until",1),1 if mode=="direct-guard" else 1+frames/30)
            b.t=1+(frames-1)/30
            b.wound(1,u,800,"physical")
            self.assertEqual(hp,u["hp"])
            self.assertEqual(b.log[-1]["event"],"immune")
            b.t=1+frames/30
            b.wound(1,u,800,"physical")
            self.assertLess(u["hp"],hp)
            configure(cls,"direct-rank")
            self.assertIsNone(cls.deploy_clips)

    def test_interrupt(self):
        r=simulate(f.build(5),18,"direct-arrival")
        self.assertFalse(r["errors"])
        def first(name,event):
            return next(e for e in r["log"] if e["event"]==event and e.get("name")==name)
        c,w=f.battle.CLOSURE,f.battle.WANG
        self.assertEqual(first(c,"entry_cancel")["t"],first(c,"skill")["t"])
        self.assertLess(first(c,"entry_cancel")["t"],first(c,"entry")["until"])
        self.assertEqual(first(w,"entry")["until"],first(w,"attack")["t"])
        self.assertAlmostEqual(first(w,"launch")["t"]-first(w,"attack")["t"],.3)
        self.assertFalse(any(e["event"]=="entry" and e["name"] not in f.battle.OPS for e in r["log"]))

    def test_motion_only(self):
        r=simulate(f.build(5),18,"direct-wang-entry")
        entries=[e for e in r["log"] if e["event"]=="entry"]
        self.assertEqual([e["name"] for e in entries],[f.battle.WANG])
        self.assertFalse(entries[0]["protected"])
        self.assertTrue(entries[0]["gate"])
        attack=next(e for e in r["log"] if e["event"]=="attack" and e["name"]==f.battle.WANG)
        self.assertEqual(entries[0]["until"],attack["t"])

    def test_extract(self):
        def clip(t):
            return dict(animations=[dict(name="Start",duration=1,events=[["Onstart",t]])])
        row=dict(spine=[clip(.2),clip(.2)],events=[])
        data=dict(actors={"char_test":row},version="",package="")
        self.assertEqual(build(data)["clips"]["char_test"]["events"]["onstart"],6)
        row["spine"][0]=clip(.4)
        with self.assertRaises(ValueError):build(data)

