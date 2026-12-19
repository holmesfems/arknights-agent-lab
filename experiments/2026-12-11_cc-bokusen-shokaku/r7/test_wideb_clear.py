"""Regression only. A chosen RNG stream does not estimate clear probability."""
import json
import unittest
from pathlib import Path
from model import Model


class WideBClear(unittest.TestCase):
    def test_visible_bagpipe_branches(self):
        for seed, end, expected in [(1791, 350.4666667, [299]), (1825, 358.3, [294.3, 311.8])]:
            with self.subTest(seed=seed):
                b = self.check_clear(f'policy_{seed}.json', seed, end,
                                     dict(ines_s2_dp='launch', ines_s2_windup_f=9))
                self.assertEqual([e['t'] for e in b.plan['events']
                                  if e.get('name')=='バグパイプ' and e['t']>=294], expected)

    def test_launch_payment_clears(self):
        for seed, frame, end in [(1379, 7956, 369.9333333), (1422, 8304, 360.8333333),
                                 (1466, 8172, 359.6333333)]:
            with self.subTest(seed=seed):
                b = self.check_clear(f'paid_{seed}_{frame}.json', seed, end,
                                     dict(ines_s2_dp='launch', ines_s2_windup_f=9))
                self.assertEqual(b.plan['events'][5]['t'], 3.1)
                for e in b.plan['events']:
                    self.assertAlmostEqual(e['t']*30, round(e['t']*30), delta=2e-6)

    def test_cancelled_ines_shot(self):
        path = Path(__file__).parent / 'wideb' / 'frames_729.json'
        plan = json.loads(path.read_text(encoding='utf8'))
        for mode, dp in [('start', -4), ('launch', -5)]:
            with self.subTest(mode=mode):
                b = Model(dict(plan, model=dict(ines_s2_dp=mode, ines_s2_windup_f=9)))
                self.assertIs(b.run(500, pause=20.68), b)
                self.assertTrue(any(e['event']=='windup_cancel' and e['t']==20
                                    and e['name']=='イネス' for e in b.log))
                self.assertEqual(b.dp, dp)

    def test_first_clear(self):
        self.check_clear('first_clear_136.json', 136, 359.8)

    def test_frame_inputs(self):
        for seed, end in [(729, 353.2333333), (1266, 355.35)]:
            with self.subTest(seed=seed):
                b = self.check_clear(f'frames_{seed}.json', seed, end)
                for e in b.plan['events']:
                    self.assertAlmostEqual(e['t']*30, round(e['t']*30), delta=2e-6)

    def test_second_clear(self):
        self.check_clear('second_clear_459.json', 459, 368.5333333)

    def test_adaptive_clear(self):
        self.check_clear('adaptive_policy_729.json', 729, 358.3)

    def test_diagonal_clear(self):
        b = self.check_clear('two_routes_474.json', 474, 358.3)
        shots = [(e['id'], e['target']) for e in b.log
                 if e['event']=='coin' and e['t']>240 and e['id'] in (54,55)]
        self.assertCountEqual(shots, [(i, 'ドローン@7,' + str(y))
                                      for i in (54,55) for y in (2,3)])

    def test_faster_horizontal(self):
        for seed, end in [(935, 359.6333), (939, 350.4667), (980, 358.3)]:
            with self.subTest(seed=seed):
                self.check_clear(f'hp_fast_{seed}.json', seed, end)

    def check_clear(self, filename, seed, end, model=None):
        path = Path(__file__).parent / 'wideb' / filename
        plan = json.loads(path.read_text(encoding='utf8'))
        self.assertEqual(plan['seed'], seed)
        self.assertEqual(plan['contract'], 'seven')
        self.assertEqual(len(plan['loadout']), 7)
        self.assertEqual(plan.get('model'), model)
        # Archived clears used the pre-A101 model, where drones ignored stamps.
        # Preserve exact RNG and kill checks for that historical assumption.
        b = Model(dict(plan, model=dict(model or {}, stamp_drones=False)))
        result = b.run(500)
        self.assertEqual(b.errors, [])
        self.assertEqual(b.leaks, [])
        self.assertEqual(b.done, len(plan['events']))
        self.assertEqual((result['outcome'], b.kills, b.life), ('VICTORY', 57, 1))
        self.assertAlmostEqual(b.t, end, delta=1/30)
        self.assertTrue(any(e['op']=='wall' and e['pos']==(6,0) and abs(e['t']-220.3)<.04
                            for e in b.stage.events))
        return b
