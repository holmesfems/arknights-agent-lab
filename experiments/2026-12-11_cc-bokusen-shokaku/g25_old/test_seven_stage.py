import unittest

from seven_stage import Board, CACHE, FISH, bird_window, coverage, frog_window, read, scheduler, stats
from seven_sim import Scenario, Plan, simulate, cage_release


@unittest.skipUnless((CACHE/"jp-stage.json").exists(), "requires local JP stage data")
class StageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stage = read(CACHE/"jp-stage.json")
        cls.board = Board(cls.stage)

    def test_schedule(self):
        events = sorted(scheduler(self.stage))
        self.assertEqual(len(events),57)
        self.assertEqual([e.t for e in events if e.route == 0],[5,14,23])
        self.assertEqual([e.t for e in events if e.route in (17,18,19)][:3],[109,110,111])
        self.assertEqual(min(e.t for e in events if e.enemy == FISH),102)
        self.assertEqual(len(list(scheduler(self.stage, groups=set()))),39)

    def test_flock_transfer(self):
        e = next(x for x in scheduler(self.stage) if x.route == 17)
        leave, back = bird_window(self.stage,e)
        self.assertAlmostEqual(leave,109+11+2/.65)
        self.assertAlmostEqual(back-leave,5.5)
        self.assertEqual(bird_window(self.stage,e,[113.75]),(leave,back))
        self.assertAlmostEqual(bird_window(self.stage,e,[119,122])[0],leave+1/.65)
        self.assertAlmostEqual(bird_window(self.stage,e,[116])[0],leave+(122-120-1/.65)/2)

    def test_frog(self):
        arrival, departure, threat = frog_window(self.stage)
        self.assertAlmostEqual(arrival,134+1/.35)
        self.assertEqual(departure-arrival,10)
        self.assertTrue(150 < threat < 151)

    def test_slots(self):
        b=self.board
        self.assertEqual(len(b.glyphs),16)
        self.assertEqual(b.components[6,0],{(6,0)})
        self.assertEqual(b.components[5,3],{(5,3),(4,3),(4,2),(3,2),(3,1)})
        glyphs={(6,0):"Highland",(3,1):"Fortune"}
        self.assertEqual(b.print_at(glyphs, [(6,0)], [])["mountains"],set())
        self.assertEqual(b.print_at(glyphs, [(5,3)], [])["mountains"],{(6,0)})
        self.assertEqual(b.print_at(glyphs, [(5,3)], [])["fortune"],set())
        self.assertEqual(b.knife((3,1),[(3,0),(2,1),(4,1),(1,1)])["retreat"],
                         {(3,0),(2,1),(4,1)})
        self.assertFalse(b.knife((3,1),[],[(3,1)])["removed"])

    def test_stone_occupancy(self):
        events = list(scheduler(self.stage))
        bird = next(e for e in events if e.route == 17)
        fish = next(e for e in events if e.route == 20 and e.t == 134)
        c = (3,0)
        self.assertTrue(self.board.stone_clear(c, [(bird,c),(fish,(3,1))]))
        self.assertFalse(self.board.stone_clear(c, [(bird,c),(fish,c)]))
        self.assertFalse(self.board.stone_clear(c, [(bird,c)], [c]))
        self.assertEqual(self.board.stone_targets(c, [(fish,c)]), set())
        self.assertFalse(self.board.stone_clear((4,0), []))
        self.assertEqual(self.board.stone_targets((4,0), [(bird,(4,0))]), set())
        self.assertEqual(self.board.stone_targets(c, [(bird,c),(fish,(3,1))]),
                         {(3,1)})
        self.assertFalse(self.board.stone_clear((2,0), []))
        self.assertEqual(self.board.stone_targets((2,0), []), set())
        self.assertEqual(self.board.stone_targets(c, [], unavailable=[(2,0),(3,1)]),
                         {(4,0)})
        self.assertEqual(self.board.fish_window(fish)[-1], (157.5,c))
        with self.assertRaises(ValueError):
            self.board.fish_window(next(e for e in events if e.route == 22))

    def test_stone_priority(self):
        target = self.board.stone_targets
        bird = next(e for e in scheduler(self.stage) if e.route == 17)
        self.assertEqual(target((9,4), []), {(8,4)})
        self.assertEqual(target((9,4), [(bird,(9,3))]), {(9,3)})
        self.assertEqual(target((9,4), [(bird,(9,3)),(bird,(9,5))]), {(9,3)})
        self.assertEqual(target((9,4), [], allies=[(8,4)]), {(9,3)})
        self.assertEqual(target((6,1), [(bird,(6,0))]), {(6,0)})
        self.assertEqual(target((6,2), []), {(6,3)})
        self.assertEqual(target((6,2), [], allies=[(6,3)]), {(6,1)})
        self.assertEqual(target((6,2), [], allies=[(6,1),(6,3)]), {(7,2)})
        self.assertEqual(target((7,3), [(bird,(8,3))]), {(8,3)})
        self.assertEqual(target((8,4), []), set())

    def test_fortune_race(self):
        fish = next(e for e in scheduler(self.stage) if e.route == 20 and e.t == 134)
        race = self.board.fortune_race
        self.assertEqual(race(fish, 152), ("fortune_first", (153.5,157.5), (153.5,(3,1))))
        self.assertEqual(race(fish, 153.5)[0], "fish_present")
        self.assertEqual(race(fish, 154.94)[0], "fish_present")
        self.assertEqual(race(fish, 157.5), ("fish_passed", (153.5,157.5), (157.5,(3,0))))

    def test_branch(self):
        gain, fish=self.board.courier_exit(70.73)
        self.assertEqual((gain,fish.enemy,fish.origin),(5,FISH,"cai_fish"))
        time, cell=self.board.fish_window(fish)[-1]
        self.assertAlmostEqual(time,94.23)
        self.assertEqual(cell,(3,0))

    def test_upper_deadline(self):
        b = self.board
        waits = list(b.upper_waits())
        self.assertEqual([s.route for s,_,_,_ in waits],[10,23])
        event, cell, a, end = waits[0]
        self.assertAlmostEqual(a, 30+4/.35)
        self.assertAlmostEqual(end-a,80)
        glyphs = {cell:"Highland"}
        for t, expected in [(60,False),(100,False),(140,True)]:
            present = [cell] if a <= t < end else []
            self.assertEqual(cell in b.print_at(glyphs,present,[])["mountains"], expected)
        self.assertIn(cell,b.print_at(glyphs,[],[])["mountains"])

    @unittest.skipUnless((CACHE/"p1_クロージャ.json").exists(), "requires operator profiles")
    def test_reset(self):
        self.assertEqual(list(self.board.center_timeline())[:2],[(20,638,False),(60,0,True)])
        self.assertEqual(list(self.board.center_timeline(22.4))[:2],[(20,638,False),(60,638,False)])
        self.assertEqual(list(self.board.center_timeline(22.4))[-1],(100,0,True))
        self.assertEqual(list(self.board.center_timeline([22.4,62.5],stamps=4))[-2:],
                         [(100,638,False),(140,0,True)])
        with self.assertRaises(ValueError):
            list(self.board.center_timeline([22.4,25]))
        blocked = {60: [(2,0)]}
        for withdrawal in (None,22.4):
            events = list(self.board.center_timeline(withdrawal,heavies_at=blocked,center_blocks=False))
            self.assertEqual([ok for _,_,ok in events], [True,False,True])

    def test_stamp_occupancy(self):
        b = self.board
        for pos in b.glyphs:
            state = b.print_at(b.glyphs, [pos], [])
            self.assertEqual(state["blocked_by_heavy"], b.components[pos])
            self.assertFalse(state["blocked_by_ally"])
        state = b.print_at(b.glyphs, [(3,0)], [], surviving_blockers=[(2,0)])
        self.assertFalse(state["blocked_by_heavy"])
        self.assertEqual(state["blocked_by_ally"], b.components[0,0])
        self.assertIn((0,0), b.print_at(b.glyphs, [], [])["fortune"])
        self.assertEqual(cage_release(3200,8760),8760)
        self.assertEqual(cage_release(3200),9200)
        self.assertEqual([n for (n,s),cs in coverage() if s and (6,0) in cs],["トラゴーディア"])

    @unittest.skipUnless((CACHE/"enemy_10169_tjgtsz_2.json").exists(), "requires enemy profiles")
    def test_overrides(self):
        d=dict(stats(self.stage))
        self.assertEqual(d[FISH][1]["max_hp"],29000)
        self.assertEqual(d["enemy_1123_spsbr_2"][1]["move_speed"],1.2)
