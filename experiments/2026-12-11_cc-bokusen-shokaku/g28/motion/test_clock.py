"""Synthetic timestamps and a real replay alignment check."""
import unittest
from motion_clock import align,recording
from viewer import panel

class ClockTests(unittest.TestCase):
    def example(self,**action):
        rows=[dict(wall_s=0,game_t=20),dict(wall_s=11,game_t=22.11,**action),
              dict(wall_s=15,game_t=25.11,op="run")]
        wall=[i/30 for i in range(450)]
        return align(rows,wall,list(range(300))+list(range(330,420)))

    def test_wait(self):
        clock=self.example(op="skill",waited=10,condition={"skill_ready":True})
        self.assertEqual(len(clock),390)
        self.assertEqual([clock[i][0] for i in (0,150,300)],[20.11,21.11,22.11])
        self.assertTrue(all(a[0]<b[0] for a,b in zip(clock,clock[1:])))

    def test_selected_retreat(self):
        self.assertEqual(self.example(op="retreat",selected_ms=10000)[150][0],21.11)

    def test_cost_wait_is_normal(self):
        clock=self.example(op="until",waited=10,condition={"cost":35})
        self.assertEqual(clock[30][0],21)
        self.assertEqual(clock[-1][1],419)

    def test_failed_short_run(self):
        rows=[dict(wall_s=0,game_t=0),dict(wall_s=3,game_t=7,op="run")]
        self.assertEqual(align(rows,[0,1,2],[0,1,2])[-1][0],2)

    @unittest.skipUnless((panel.OUT/"G3A05/4488.jpg").exists(),"A05 cache required")
    def test_cage_visible_after_wait(self):
        clock={i:t for t,i,_ in recording(panel,"G3A05")}
        self.assertLess(abs(clock[4488]-81.27),.04)
        self.assertLess(clock[4382],78.95)
        self.assertGreater(clock[4408],78.93)
if __name__=="__main__":unittest.main()
