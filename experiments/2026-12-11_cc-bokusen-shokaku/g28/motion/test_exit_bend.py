import unittest
from math import dist
from viewer import f
from battle_stage import BaseStage
from modes import configure

class ExitBend(unittest.TestCase):
    def test_turn_preserves_length_accounting(self):
        for sign in (-1,1):
            for swap in (False,True):
                def point(x,y):return (y,x*sign) if swap else (x*sign,y)
                p=point(1.4,1)
                path=[("MOVE",point(0,0),None),("MOVE",point(0,-1),None),("MOVE",point(0,-2),3)]
                delta=BaseStage._leave_diagonals(path,p,[0],.4)
                self.assertAlmostEqual(dist(path[0][1],point(.4,2/7)),0)
                self.assertEqual(path[-1],("MOVE",point(0,-2),3))
                self.assertAlmostEqual(dist(path[0][1],path[1][1]),dist(path[1][1],path[2][1]))
                self.assertAlmostEqual(delta+dist(p,point(0,0))+2,dist(p,path[0][1])+dist(path[0][1],path[-1][1]))

    def test_avoid_reverse_and_checkpoints(self):
        for done,next_step in [(1,("MOVE",(0,-1),2)),(None,("WAIT_FOR_SECONDS",1,2)),(None,("MOVE",(1,0),2))]:
            path=[("MOVE",(0,0),done),next_step]
            self.assertEqual(BaseStage._leave_diagonals(path,(1,1),[0],.4),0)
            self.assertEqual(path[0][1],(0,0))

    def test_contact(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-bend-tile")
        b=cls(f.build(5),False)
        self.assertTrue(b.stage.diagonal_exit)
        def hit(x,y):return b.can_block(dict(pos=(x,y)),dict(pos=(0,0)))
        self.assertTrue(hit(.6,0))
        self.assertFalse(hit(.61,0))
        self.assertFalse(hit(.59,.59))
        self.assertTrue(hit(-.57,.57))
        self.assertTrue(b.can_block(dict(pos=(.65,0)),dict(pos=(0,0),token=True)))
        b.cfg["attack_block_radius"]=.7
        self.assertTrue(hit(.68,0))
        configure(cls,"direct-mag-entry")
        self.assertFalse(cls.tile_block or cls.diagonal_exit)

