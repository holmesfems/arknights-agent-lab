import sys,unittest
sys.path.insert(0,"g28/motion")
from chain_display import group,impacts,f,np
from modes import configure

class ChainDisplay(unittest.TestCase):
    def test_trace_only(self):
        plan=f.build(5)
        cls=configure(type("Probe",(f.Base,),{}),"direct-local-primary")
        results=[]
        for enabled in (True,False):
            cls.trace_motion=enabled
            result=cls(plan,False).run(45,[],30)
            self.assertFalse(result["errors"])
            hits=[x for x in result["log"] if x["event"]=="hit" and isinstance(x["target"],int)]
            self.assertTrue(hits)
            if enabled:
                self.assertTrue(any(x["nominal"]>x["amount"] and x["hp"]==0 for x in hits))
            else:
                self.assertFalse(any("nominal" in x for x in hits))
            results.append([{k:v for k,v in x.items() if k not in ("nominal","burst_active","burst_multiplier")} for x in hits])
        self.assertEqual(*results)

    def test_pairing(self):
        launch=dict(event="chain_impact",release=4,t=4.1,target=1,pair=1,id=3,pos=(3,1))
        hit=dict(event="hit",t=4.1,target=1,nominal=3281.30,amount=20,source=f.battle.MANTRA)
        pair,=impacts([launch,hit],4,5)
        self.assertEqual((pair["nominal"],pair["effective"]),(3281.30,20))
        self.assertEqual(impacts([dict(launch,pos=(6,3)),hit],4,5),[])
        self.assertRaises(ValueError,impacts,[launch,dict(hit,target=2)],4,5)

    def test_discontinuous_frames(self):
        mask=np.ones((80,50),dtype=np.uint8)
        series=[(i/30,i,None,mask) for i in (10,12,13,17,18)]
        self.assertEqual([g[0][1] for g in group(series)],[12,17])

