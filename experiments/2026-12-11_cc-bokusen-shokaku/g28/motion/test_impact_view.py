import unittest
from impact_view import attach
from closure_impacts import errors, stats


class Marks(unittest.TestCase):
    def test_shift(self):
        result=errors(dict(t=1,lo=1.2,hi=1.2),dict(t=.9,end=1.1,event="impact"))
        self.assertAlmostEqual(result["release"],-3)
        self.assertAlmostEqual(result["impact"],-3)
        self.assertAlmostEqual(result["flight"],0)

    def test_interval(self):
        result=errors(dict(t=1,lo=1.1,hi=1.3),dict(t=1,end=1.2,event="impact"))
        self.assertAlmostEqual(result["flight_bounds"][0],-3)
        self.assertAlmostEqual(result["flight_bounds"][1],3)
        self.assertAlmostEqual(result["impact"],0)

    def test_masked_and_missed(self):
        for event,lo in (("impact",None),("miss",1.2)):
            e=errors(dict(t=1,lo=lo,hi=lo),dict(t=1,event=event,end=1.2))
            self.assertEqual(e,dict(release=0))
        self.assertEqual(stats([{}]),dict(n=0))

    def test_unsupplied(self):
        self.assertEqual(attach("html",{"clock":[]},"other"),"html")

    def test_miss_does_not_show_impact(self):
        data=dict(clock=[[1.,3498,10],[1.2,3503,10.2]],frames=[dict(t=2.)],
                  paths=[{"from":"クロージャ","to":7,"path":[[1,[0,0,0]]],
                          "launch":1.,"end":1.2,"outcome":"miss"}])
        html=attach("</nav></script>",data,"G3A05")
        self.assertIn("impactMark",html)
        self.assertEqual(len(data["marks"]),1)
        self.assertIsNone(data["marks"][0]["hit"])
        self.assertEqual(data["marks"][0]["interval"],[1.2,1.2])

