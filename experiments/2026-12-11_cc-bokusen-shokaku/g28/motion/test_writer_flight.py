import unittest
from viewer import f,traces
from modes import configure
from types import SimpleNamespace
from bolt_track import project

class WriterFlight(unittest.TestCase):
    def setUp(self):
        class Trial(f.Base):pass
        self.b=b=object.__new__(configure(Trial,"direct-ink"))
        b.stage=SimpleNamespace(walls=set())
        b.trace_motion=True
        b.log=[]
        b.writer_shots=[]
        b.enemies={}
        self.target=u=dict(name="test",pos=(2,0))
        b.units={"test":u}
        self.hits=[]
        b.hostile_hit=lambda *a:self.hits.append(a) or True
        b.t=.025
        b.launch_writer(dict(id=4,pos=(0,0)),u,101)
        self.start=b.t

    def at(self,frame):
        self.b.t=round(self.start+frame/30,7)
        self.b.advance_writers()

    def test_ticks(self):
        b=self.b
        for fno in (0.3,.55,.9):self.at(fno)
        self.assertEqual(len(b.log),1)
        for fno in (1,2,3,4,5,6):self.at(fno)
        self.assertEqual(len(self.hits),1)
        self.assertEqual(self.hits[0],(4,self.target,101,"arts"))
        self.assertEqual(b.log[-1]["event"],"impact")
        self.assertAlmostEqual(b.log[-1]["t"],b.log[0]["due"])
        path=traces(b.log)
        self.assertEqual(len(path),1)
        self.assertEqual(path[0]["outcome"],"impact")
        self.assertEqual(len(path[0]["path"]),6)
        self.assertAlmostEqual(path[0]["path"][1][1][0],1/3)

    def test_elevation_and_movement(self):
        self.at(1)
        self.target.update(pos=(3,0),contact_z=1.)
        self.at(2)
        self.assertGreater(self.b.log[-1]["pos"][2],0)
        self.assertGreater(self.b.log[-1]["due"],self.b.log[0]["due"])
        self.at(7)
        self.assertFalse(self.hits)
        self.at(10)
        self.assertEqual(len(self.hits),1)

    def test_replacement(self):
        self.b.units["test"]=self.target.copy()
        self.at(1)
        self.assertFalse(self.hits)
        self.assertFalse(self.b.writer_shots)
        self.assertEqual(traces(self.b.log)[0]["outcome"],"miss")

    def test_silent(self):
        self.b.trace_motion=False
        self.at(1)
        self.at(6)
        self.assertEqual(len(self.b.log),1)
        self.assertEqual(len(self.hits),1)

    def test_projection(self):
        self.assertEqual(project([4,1],[0,0],[8,0]),(.5,1.))

