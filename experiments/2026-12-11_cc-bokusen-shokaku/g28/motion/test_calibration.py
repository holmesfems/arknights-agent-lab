"""Compare the gesture export against the independent r6 input transcription."""
import unittest
from viewer import f, Path, json
from modes import configure

class CalibratedInput(unittest.TestCase):
    def test_archived_windows(self):
        for k in (3,4,5,6):
            with self.subTest(k=k):
                archived=json.loads(Path(f"g28/ranged/A0{k}.json").read_text("utf8"))
                self.assertEqual(f.build(k,historical=True),archived)
                expected=json.loads(Path(f"r6/inputs/G3A0{k}.json").read_text("utf8"))
                expected["events"]=expected["events"][:len(archived["events"])]
                self.assertEqual(f.build(k),expected)

    def test_second_link(self):
        class Trial(f.Base):pass
        configure(Trial,"direct-retry")
        for k in (5,6):
            with self.subTest(k=k):
                plan=f.build(k)
                b=Trial(plan,False)
                r=b.run(110,[],30)
                self.assertFalse(r["errors"])
                self.assertEqual([(e["pos"],e["manual"]) for e in r["log"]
                                  if e["event"]=="stone" and e["t"]>100],
                                 [((6,3),False),((7,3),True)])
if __name__=="__main__":unittest.main()
