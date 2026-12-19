import sys,unittest
sys.path.insert(0,"g28/motion")
from ines_transition import f

class ReleaseInput(unittest.TestCase):
    def test_only_measured_selection(self):
        p=dict(events=[dict(value="ReleaseCage",pos=[5,3]),dict(value="Stone",pos=[5,3])])
        s=dict(op="withdraw_token",id="release_middle",x=966,y=426)
        a=f.apply_release_input(p,[s])
        self.assertEqual([e["pos"] for e in a["events"]],[[6,3],[5,3]])
        self.assertEqual(p["events"][0]["pos"],[5,3])
        for steps in ([],[s,s],[dict(s,x=700)],[dict(s,op="deploy")]):
            self.assertIs(f.apply_release_input(p,steps),p)
        self.assertIs(f.apply_release_input(a,[s]),a)

