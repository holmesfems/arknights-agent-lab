import unittest
from middle_counter import first_difference,transition

class CounterTest(unittest.TestCase):
    def test_stable(self):
        points=[[i/30,100+i,i] for i in range(6)]
        self.assertEqual(transition(points,[15,16,15,16,16,16],16),
                         dict(last=points[2][:2],first=points[3][:2]))

    def test_skip(self):
        with self.assertRaises(ValueError):
            transition([[0,0]]*4,[15,17,17,17],17)

    def test_missing(self):
        e=dict(t=1,event="attack",targets=[1])
        self.assertEqual(first_difference([], [e], {"attack"}), [None,e])
        self.assertIsNone(first_difference([], [e], {"kill"}))

    def test_new_target(self):
        e=dict(t=1,event="attack",targets=[1])
        other=dict(e,targets=[2])
        self.assertEqual(first_difference([e],[other],{"attack"}),[e,other])

