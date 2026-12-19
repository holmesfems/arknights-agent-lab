import unittest
from hp_switch import bars,transition,np,f,simulate
from modes import configure
from hp_view import attach

class HpTest(unittest.TestCase):
    def test_hud(self):
        im=np.zeros((900,1600,3),dtype=np.uint8)
        im[304:308,620:658]=(50,101,217)
        im[326:331,629:714]=(50,101,217)
        im[345:347,620:705]=(50,101,217)
        result=bars(im)
        self.assertEqual([a[2] for a in result],[38,85])
        rows=[(i/30,i,result) for i in (1,2,5,6,7)]
        self.assertEqual(transition(rows,1)[1],5)
        with self.assertRaises(ValueError):transition(rows,2)

    def test_intro_and_ranking(self):
        r=simulate(f.build(5),84,"direct-rank")
        self.assertFalse(r["errors"])
        log=[x for x in r["log"] if x.get("name")==f.battle.CLOSURE]
        gates=[x for x in log if x["event"]=="skill_ready_attack"]
        self.assertTrue(gates)
        for x in gates:
            self.assertAlmostEqual(x["ready"],(round(x["t"]*30)+10)/30)
            first=next(y for y in log if y["t"]>=x["t"] and y["event"]=="ranking")
            self.assertGreaterEqual(first["t"]+1e-7,x["ready"])
            self.assertEqual(first["targets"],[y[0] for y in first["candidates"][:2]])

    def test_scope(self):
        cls=configure(type("Trial",(f.Base,),{}),"direct-rank")
        self.assertTrue(cls.cached_rank and cls.project_pull)
        configure(cls,"direct-resource")
        self.assertFalse(cls.cached_rank or cls.project_pull)
        self.assertIsNone(cls.closure_entry)

