import unittest
from modes import configure
from stone_pairs import f,drops

class EdgeTests(unittest.TestCase):
    def setUp(self):
        class Trial(f.Base):pass
        self.b=object.__new__(configure(Trial,"direct-edge"))
        self.b.cfg={"line_radius":.7}

    def test_closed(self):
        for sign in (-1,1):
            self.assertTrue(self.b.stone_contains(sign*(9.700000000000001-9)))
            self.assertFalse(self.b.stone_contains(sign*.70000001))

    def test_modes(self):
        configure(type(self.b),"direct-contact")
        self.assertFalse(self.b.stone_contains(9.700000000000001-9))
        configure(type(self.b),"direct-edge")
        self.b.cfg["line_radius"]=.25
        self.assertFalse(self.b.stone_contains(.26))
        self.assertTrue(self.b.stone_contains(.25))

    def test_joint_steps(self):
        rows=[(i/30,i,w) for i,w in enumerate([[52,48]]*3+[[48,42]]*2+[[46,40]]*3)]
        self.assertEqual([v["frame"] for v in drops(rows)],[3,5])
        self.assertEqual(drops(rows[:4]+[(.2,6,[48,42])]),[])
        self.assertEqual(drops([(t,i,[52,w[1]]) for t,i,w in rows]),[])

