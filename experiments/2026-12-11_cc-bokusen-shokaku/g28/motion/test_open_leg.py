import sys,unittest
sys.path.insert(0,"g28/motion")
from viewer import f
from modes import configure
from battle_stage import BaseStage
from math import dist

class OpenLeg(unittest.TestCase):
    def turn(self,walls=(),done=None):
        path=[("MOVE",(7.4,5),None),("MOVE",(6,4),None),("MOVE",(6,3),done),("MOVE",(5,3),1)]
        length=lambda:sum(dist(a[1],b[1]) for a,b in zip(path,path[1:]))
        before=length()
        delta=BaseStage._leave_diagonals(path,(8,5),[1],.4,walls)
        self.assertAlmostEqual(length(),before+delta)
        return path

    def test_clear(self):
        self.assertEqual(self.turn()[1],("MOVE",(6.7,4.),None))
        self.assertEqual(self.turn()[2],("MOVE",(6,3),None))

    def test_control(self):
        default=self.turn(None)
        self.assertEqual(self.turn({(7,3)}),default)
        self.assertEqual(self.turn(done=0)[1],default[1])
        self.assertNotEqual(default[1][1],(6.7,4.))

    def test_modes(self):
        cls=type("Trial",(f.Base,),{})
        for mode,frames,opened,width in (
              ("body-stamp",8,True,True),("open-stamp",8,True,False),
              ("wave-eight",8,False,False),("body-leg",6,True,True),
              ("open-leg",6,True,False),("soldier-contact",6,False,False)):
            b=configure(cls,"direct-"+mode)(f.build(5),False)
            self.assertEqual(b.stage.open_leg,opened)
            self.assertAlmostEqual(30*b.cfg["spawn_interval"],frames)
            b.spawn(500,"enemy_1123_spsbr_2",0)
            e=b.enemies[500]
            self.assertEqual("block_width" in e,width)
            e["pos"]=(0,.65)
            self.assertEqual(b.can_block(e,dict(pos=(0,0))),width)
            self.assertAlmostEqual(b.cfg["reach"],.1)
            self.assertAlmostEqual(b.cfg["line_radius"],.6)
            self.assertAlmostEqual(b.stage.absorb_radius,.9)
            b.cfg["attack_block_radius"]=.5
            self.assertFalse(b.can_block(e,dict(pos=(0,0))))

