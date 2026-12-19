import unittest
from goal5_turn import simulate

class TurnTests(unittest.TestCase):
    def test_default_ranks_by_shortened_distance(self):
        b=simulate('entry')
        self.assertFalse(b.project_route or b.aggro_bins or b.preserve)
        picks,rows=next((x,y) for t,x,y in b.trace if 27<t<28)
        candidates=[r for r in rows if r[1]]
        self.assertEqual(picks,[r[0] for r in sorted(candidates,key=lambda r:r[4])[:2]])
        self.assertEqual(picks,[59,60])

    def test_rank_does_not_change_geometry(self):
        def at(project):
            b=simulate('entry',project)
            return next((x,y) for t,x,y in b.trace if 27<t<28)
        raw,a=at(False)
        projected,b=at(True)
        self.assertEqual(a,b)
        self.assertEqual(raw,[59,60])
        self.assertEqual(projected,[5,59])
        self.assertEqual([r[0] for r in sorted((r for r in a if r[1]),key=lambda r:r[5])[:2]],projected)

    def test_turn_wait_cannot_fix_inbound_attack(self):
        def at(fold):
            b=simulate('entry',True,fold=fold)
            return next((x,y) for t,x,y in b.trace if 29<t<30)
        x,a=at(0)
        y,b=at(4)
        self.assertEqual((x,a),(y,b))
        self.assertEqual(x,[60,0])
        self.assertFalse(next(row[1] for row in a if row[0]==5))

