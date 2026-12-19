import sys, unittest
sys.path.insert(0,"g28/motion")
import archive_g3 as arc
from archive_contact import cues
from archive_target import change,classify,counted,contacts,np,f
from archive_scores import score

class ArchiveTest(unittest.TestCase):
    def test_prefix(self):
        table=arc.mapping()
        g=next(v["gesture"] for v in table.values() if v["gesture"]["op"]=="deploy")
        steps=[dict(id="initial",op="run"),dict(g,dir="up"),dict(id="late",op="until"),
               dict(id="unknown",op="skill")]
        rows=[dict(id=s["id"],op=s["op"],game_t=t,enemies=[0,57],cost=i,deploy_left=5)
              for i,(s,t) in enumerate(zip(steps,[0,26,26,30]))]
        result,why=arc.convert(steps,rows,table)
        self.assertEqual((why,result[1][26][1],result[2]),("unmapped unknown",2,26))
        del rows[2]["cost"]
        rows[3]["error"]="stop"
        result,why=arc.convert(steps,rows,table)
        self.assertEqual(why,"recorded error")
        self.assertNotIn(26,result[1])

    def test_hud(self):
        rows=[(i,i,np.full((3,4,3),255*(i>=6)),None) for i in range(12)]
        self.assertEqual(change(rows),(6,6))
        self.assertIsNone(change(rows[:6]+rows[7:]))
        self.assertEqual(len(counted([dict(event="kill",id=i) for i in [0,len(f.battle.DATA["spawns"])]])),1)

    def test_element(self):
        event=dict(t=40,event="impact",name=f.battle.TRAG,target=42,pos=[3,1,0])
        trial=dict(start=39.8,target=42)
        self.assertEqual(list(contacts([event],[trial]))[0]["impact"],40)
        self.assertEqual(list(contacts([event,event],[trial])),[{}])

    def test_zones(self):
        rows=[(39,1,None,(320,0)),(39.2,2,None,(240,0)),(41,3,None,(305,0)),(41.2,4,None,(220,222))]
        a,b=cues(rows)
        self.assertNotIn("contact",a)
        self.assertEqual(b["contact"],41.2)
        self.assertEqual(set(classify(rows,41)),{"near","upper"})

    def test_paired(self):
        v=[[1,[1,2,3],[0,2,3]],[2,[1,1,1],[9,9,9]]]
        results={n:{"a":dict(samples=v[:n],valid=True,errors=[],end=2,outcome="TIMEOUT",seconds=1)} for n in (1,2)}
        self.assertEqual(score({"a":{"end":2}},results,["a"])[2]["abs_sums"],[1,0,0])

