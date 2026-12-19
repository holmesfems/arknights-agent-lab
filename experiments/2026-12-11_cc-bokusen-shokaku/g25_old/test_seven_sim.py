"""Checks against MuMu measurements and synthetic boundary cases."""
import unittest
from seven_sim import (Plan, Scenario, ready, redeploy, simulate, spend, ines_return,
                       bagpipe_cycle, flock_budget, fortune_budget, water_window,
                       Recovery, debt_comparison)


class SevenSimTests(unittest.TestCase):
    def test_water_timing(self):
        with self.assertRaises(ValueError):
            water_window(11100,11120,0,cast=12000)
        for phase in range(800):
            self.assertIn(water_window(11100,11120,phase)[1],("stone4","stone5"))
            self.assertIsNone(water_window(11100,11120,phase,cast=12080)[1])
            self.assertIsNone(water_window(13431,13836,phase,upper=False,
                                           hits=range(12640,12940,50))[1])

    def test_independent_magallan(self):
        for delay, after_knife in [(30,-4), (220,0)]:
            plan = Plan(5076,"mag_first",0,delay,0,8864,True,
                        mag_at=7596,knife_at=8714)
            trace, error = simulate(plan)
            self.assertIsNone(error)
            self.assertEqual(trace["mag_s1"][0],7596)
            self.assertEqual(trace["knife"],(8714,0 if delay == 30 else -1))
            self.assertEqual(trace["knife2"],(10250,after_knife))

    def test_second_knife(self):
        self.assertEqual(fortune_budget(14, 0), ({}, "knife"))
        self.assertEqual(fortune_budget(15, 799), ({"knife": -5}, "horse"))
        trace, failed = fortune_budget(19, 400)
        self.assertEqual(failed, "central")
        self.assertEqual(trace["bird6"], -4)
        for phase in range(800):
            early = dict(drone=10958, hits=(10370,))
            self.assertIsNone(fortune_budget(19, phase, **early)[1])
            self.assertIn(fortune_budget(19, phase, courier=False, **early)[1],
                          ("bird1", "bird2"))

    def test_preplaced_stone(self):
        plan = Plan(5076, "mag_first", 0, 0, 0, avoid_debt=True, preplace=4640)
        trace, _ = simulate(plan, Scenario(bonus=0))
        self.assertEqual(trace["preplace"], (4745, -5))
        self.assertGreaterEqual(trace["horse_start"][0], trace["preplace"][0]+400)
        self.assertLess(trace["mag"][0], 5900)

    def test_ines_return(self):
        phases = [p for p in range(800) if (z := ines_return(12621,p))
                  and z[1] == [-4,-1,-3,-4,-5]]
        self.assertEqual(phases, list(range(168,354)))
        self.assertEqual(sum(ines_return(11977,p) is not None for p in phases), 30)
        for p in phases:
            ready_at, _, debt = ines_return(12216,p)
            self.assertEqual(ready_at,15716)
            self.assertLess(debt,ines_return(12621,p)[2])

    def test_debt_comparison(self):
        pairs=list(debt_comparison())
        for original,waiting in zip(pairs[::2],pairs[1::2]):
            self.assertTrue(waiting["sync_ok"])
            self.assertEqual((waiting["stone_dp"],waiting["mag_dp"]),(0,0))
            self.assertGreaterEqual(waiting["before_s2"],original["before_s2"])
    def test_negative_recovery(self):
        self.assertEqual(Recovery(0).advance(0,400),1)
        self.assertEqual(Recovery(0).advance(-1,799),-1)
        self.assertEqual(Recovery(0).advance(-1,800),0)
        r=Recovery(0)
        self.assertEqual(r.advance(-1,1200),1)
        self.assertEqual(r.debt_time,800)
        r=Recovery(0)
        self.assertEqual(r.advance(-2,400),-2)
        self.assertEqual(r.advance(0,600),1)
    def test_flock_budget(self):
        stones = [11780,12204,12609,13024,13430,13840]
        ticks_at = [11630,12030,12430,12830,13230,13630]
        tr = list(flock_budget(stones,ticks_at=ticks_at))
        self.assertEqual([n for _,_,n in tr],[0,0,0,0,0,1])
        self.assertEqual(list(flock_budget(stones,dp=-1,ticks_at=ticks_at))[-1][-1],2)
        self.assertEqual(list(flock_budget(stones,ticks_at=ticks_at,hits=[12500]))[-1][-1],0)
        with self.assertRaises(ValueError):
            list(flock_budget([11774]))

    def test_pipe(self):
        self.assertEqual(bagpipe_cycle(6,price=11),(-5,0,11))
        self.assertEqual(bagpipe_cycle(11),(-5,2,18))
        self.assertEqual(bagpipe_cycle(11,full_refund=False),(-5,2,13))
        self.assertEqual(bagpipe_cycle(11,center=False),(-5,-5,11))
        with self.assertRaises(ValueError):
            bagpipe_cycle(10)
        after_knife = spend(bagpipe_cycle(11)[2]+1,20)
        self.assertGreaterEqual(spend(after_knife,2), -5)

    def test_contract(self):
        self.assertEqual([spend(x, 2) for x in (-3, 0, 2, 3, 12, 13)], [-5, -2, 0, 0, 0, 1])
        self.assertEqual(spend(14, 0), 4)
        with self.assertRaises(ValueError):
            spend(14, 20)

    def test_cooldown(self):
        self.assertEqual(ready(4640, 1200, 20), 7840)
        self.assertEqual(redeploy(300, 20), 3800)
        self.assertFalse(simulate(Plan(4500, "mantra_first", 0, 0, 400))[0])

    def test_stone(self):
        for t, dp in [(4850,19),(5500,10)]:
            tr, _ = simulate(Plan(t,"mantra_first",0,0,400))
            self.assertEqual(tr["closure_again"][1], dp)

    def test_independent_skill(self):
        tr, _ = simulate(Plan(5500,"mantra_first",0,0,400))
        self.assertLess(tr["ines3"][0], tr["mantra"][0])
        self.assertGreaterEqual(tr["mantra_s3"][0],tr["mantra"][0]+900)

    def test_courier_drone_fit(self):
        # Actual game time after resumption at t=74.84, re-anchored via gauge at 94.25.
        tr, _ = simulate(Plan(4850, "mantra_first", 155, 0, 550), Scenario(bonus=5))
        for key, t in dict(mantra=7320, mag=7329, drone=7484, ines3=7871,
                           mantra_s3=8239, knife=8576, mag_s1=8737).items():
            self.assertLessEqual(abs(tr[key][0] - t), 65)
        self.assertEqual(tr["mountain"][1], 2)  # actual 0, known residual
        self.assertNotIn("knife2",tr)

    def test_windows(self):
        for t, ok in [(8770,True),(9275,False),(9425,False)]:
            tr, _ = simulate(Plan(4850,"mantra_first",0,0,400,t))
            self.assertEqual(tr.get("knife2",(99999,))[0] <= 10750, ok)
            self.assertTrue(all(dp >= -5 for _,dp in tr.values()))
