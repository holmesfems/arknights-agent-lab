import unittest
from viewer import f,simulate
from modes import configure
from resource_timing import profile
from ally_timing import clips
from mumu_resources import lookup

class Resources(unittest.TestCase):
    def test_scoped_paths(self):
        for path in ("media/0/", "media/0/Android/data/com.YoStarJP.Arknights/files/Bundles/../config"):
            with self.assertRaises(ValueError):
                lookup(path)

    def test_crosscheck(self):
        row = dict(name="test", logic=[dict(path="x/Attack", fields=dict(
            _waitForAttackEvent=True, _animKey="Attack", _maxAnimScale=1))],
            events=[dict(animation="Attack", event="OnAttack", frames=12, mode="Front")],
            spine=[dict(animations=[dict(name="Attack", duration=1, events=[["OnAttack", .4]])])])
        self.assertEqual(profile(row)["event"], 12)
        row["events"][0]["frames"] = 13
        with self.assertRaises(ValueError):
            profile(row)
        row["spine"] *= 2
        row["events"].append(dict(row["events"][0], mode="Back", frames=12))
        self.assertFalse(clips(row))
        row["events"][0]["frames"] = 12
        self.assertEqual(clips(row)["Attack"]["length"], 30)

    def test_speed(self):
        for period in (2, 5):
            self.assertEqual(f.Base.clip_times(1,period,(.4,1)), (1.4,2))
        self.assertEqual(f.Base.clip_times(1,.5,(.4,1)), (1.2,1.5))
        self.assertAlmostEqual(f.Base.clip_times(.001,2,(.4,1))[0], 13/30)

    def test_altitude(self):
        cls = configure(type("Trial",(f.Base,),{}),"direct-altitude")
        b = object.__new__(cls)
        e = dict(id=1,pos=(0,0),flight_height=next(iter(cls.flight_heights.values())))
        self.assertEqual(b.point3(e)[2],0)
        self.assertEqual(b.point3(dict(e, air=True))[2],1.3)
        self.assertEqual(b.point3(dict(pos=(0,0),drone=True))[2],1.2)
        self.assertFalse(b.range_3d)

    def test_modes(self):
        cls = type("Trial",(f.Base,),{})
        configure(cls,"direct-dual")
        self.assertEqual(len(cls.resource_attacks),7)
        self.assertEqual(len(cls.ally_clips),13)
        self.assertEqual(cls.ally_clips[f.battle.OPS[f.battle.INES]["id"]]["Combat"], (10/30,1))
        configure(cls,"direct-recovery")
        self.assertTrue(cls.finish_motion)
        self.assertIsNone(cls.ally_clips)
        configure(cls,"direct-income")
        self.assertFalse(cls.finish_motion)
        self.assertIsNone(cls.resource_attacks)

