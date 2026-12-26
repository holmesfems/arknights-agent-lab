"""Offline regression suite for the pinned JP run. No emulator or screenshots."""
from collections import Counter
from copy import deepcopy
import csv
import json
from random import Random
from types import SimpleNamespace
import unittest

from stages import HERE, FIRST, RAW, RUN, load, stage
from routes import HZ, remaining_distance
from priority import measure
from intercept import run as approach
from predict import TEX, GUM, ZIMA, RAI
from reuse import Rotation, retreat
from plan import chart, scenarios
from redeploy import evaluate, read_job, targets
from trace_chart import export, split
from postflight import report, summary
from audit_run import identity, sealed, validate_escape_change


def read(name):
    return load(HERE / (name + '.json'))


def cases(conf):
    return scenarios(conf, conf['candidates'][0])


raw = unittest.skipUnless((RAW / 'roguelike_topic_table.json').exists(),
                          'restore public inputs using audit_run.py --fetch')


class Archive(unittest.TestCase):
    def test_distance_excludes_wait_and_warp(self):
        path = [(0, 0, False, True, 0, 0), (1, 0, False, True, .5, 0),
                (1, 0, True, False, 1, 0), (1, 0, True, False, 1, 0),
                (9, 2, False, True, 9, 2), (9, 3, False, True, 9, 2.5)]
        self.assertEqual(remaining_distance(path), [2, 1.5, 1, 1, 1, .5])
        self.assertEqual(remaining_distance([]), [])

    def test_original_inputs(self):
        sealed()
        self.assertEqual(load(FIRST / 'case.json')['run_id'], RUN)
        self.assertEqual(read('b09check/initial.chart')['squad'], read('b09actual.chart')['squad'])
        self.assertEqual(len(read('b09check/initial.chart')['steps']), 28)

    def test_escaped_hp_is_not_a_kill(self):
        before = read('b09/static/report')
        after = deepcopy(before)
        for r in after['results']:
            for leak in r['leaks']:
                if leak[2] == '易':
                    r['boss']['remaining'] = leak[4]
        self.assertEqual(validate_escape_change('static', before, after), 2)
        after['results'][1]['loss'] = 0
        with self.assertRaises(ValueError):
            validate_escape_change('corrupt', before, after)

    def test_scan_really_varies_all_three_axes(self):
        for key, n, ok, selected in [('b08reuse', 156, 125, 'stay'),
                                      ('b09rot', 60, 40, 'reuse'),
                                      ('b09third', 86, 72, 'reuse')]:
            with self.subTest(key=key):
                with (HERE/key/'scan.csv').open(encoding='utf8') as f:
                    stay, *rows = csv.DictReader(f)
                self.assertEqual(stay['exit'], 'stay')
                self.assertEqual(len(rows), n)
                valid = [v for v in rows if int(v['invalid']) == 0]
                self.assertEqual(len(valid), ok)
                for field in ('exit', 'return', 'facing'):
                    self.assertGreater(len({v[field] for v in valid}), 1)
                self.assertGreater(len({(v['x'], v['y']) for v in valid}), 1)
                self.assertEqual(read(key + '/comparison')['selected'], selected)


@raw
class RunState(unittest.TestCase):
    def test_jp_ending_and_difficulty(self):
        identity()
        self.assertEqual(stage('ro5_e_1_1')['difficulty'], 'FOUR_STAR')
        self.assertEqual(stage('ro5_b_4')['name'], '歳破りし陣を祀る')

    def test_all_pre_boss_baselines(self):
        folders = ['b02', 'b03b', 'b04d', 'b05live', 'n14', 'n17', 'b08p']
        for b, folder in zip(read('run')['battles'][1:-1], folders, strict=True):
            with self.subTest(battle=b['battle_id']):
                conf = load(HERE / b['input'])
                sid = b['stage_id']
                saved = read(folder + '/report')[sid]
                trials = scenarios(conf, sid)
                for m, old in zip(trials, saved['results'], strict=True):
                    r = m.run(saved['steps'])
                    self.assertEqual((r['sec'], r['loss'], r['reason'], r['pending'], r['alive']),
                                     (old['sec'], old['loss'], 'resolved', 0, 0))
                self.assertEqual(b['model']['loss'], [r['loss'] for r in saved['results']])
                self.assertEqual(b['model']['sec'], [r['sec'] for r in saved['results']])

    def test_wave_order_revision(self):
        conf = read('b05live/input')
        steps = read('b05live/report')['ro5_b_1']['steps']
        a = cases(conf)[0].run(steps)
        b = cases({**conf, **read('b05rev')['change']})[0].run(steps)
        self.assertEqual([a['sec'], b['sec']], [191.4, 230.6])
        self.assertEqual([a['spawned'], b['spawned']], [30, 30])

    def test_hud_excludes_only_zero_loss_bonus(self):
        job = read('b08reuse')
        before = cases(read('b08'))[0]
        after, _ = read_job(job)
        self.assertEqual(before.m.count, 55)
        self.assertEqual(after[0].m.count, 54)
        job['options']['observed_total'] = 53
        other, _ = read_job(job)
        self.assertEqual(other[0].m.count, 55)
        self.assertEqual(read_job(read('b08cap'))[0][0].cap, 100)

    def test_ties_and_dp_from_confirmed_actions(self):
        trace = read('trace')
        doc = export(trace)
        self.assertEqual(doc, read('b09actual.chart'))
        self.assertEqual(Counter(z['op'] for z in doc['steps']),
                         dict(deploy=17, retreat=3, skill=15))
        self.assertEqual([z['id'] for z in doc['steps'] if z['at'] == 381.2], ['obs977', 'obs981'])
        costs = [z['when'][0] for z in doc['steps'] if z['op'] == 'deploy' and z['name'] == TEX]
        self.assertEqual(costs, ['dp>=8', 'dp>=12', 'dp>=16', 'dp>=16'])
        bad = deepcopy(trace)
        bad['texas'][3]['refund'] = 5
        with self.assertRaises(ValueError):
            export(bad)


@raw
class Texas(unittest.TestCase):
    def setUp(self):
        self.conf = read('b09finish')
        self.trial = cases(self.conf)[0]
        self.plan = read('b09finish/best')['steps']
        self.card = self.trial.units[TEX]

    def test_cost_cooldown_death(self):
        rot = Rotation(self.card, {'rank': 6})
        self.assertEqual(rot.deploy(0), 8)
        with self.assertRaises(ValueError):
            rot.deploy(HZ)
        self.assertEqual(rot.release(HZ), 4)
        with self.assertRaises(ValueError):
            rot.release(HZ)
        with self.assertRaises(ValueError):
            rot.deploy(17*HZ-1)
        self.assertEqual(rot.deploy(17*HZ), 12)
        self.assertEqual(rot.release(18*HZ), 6)
        self.assertEqual(rot.deploy(34*HZ), 16)
        self.assertEqual(rot.release(35*HZ, death=True), 0)
        self.assertEqual(rot.price(), 16)
        self.assertEqual(rot.ready, 51*HZ)

    def test_first_kill_rearms_once_per_body(self):
        unit = SimpleNamespace(start=0, hp=8, s=self.card)
        rot = Rotation(self.card, {'rank': 6})
        rot.deploy(0)
        self.assertTrue(rot.first_kill(unit, HZ, 1.5))
        self.assertEqual(unit.hp, self.card['hp']*1.5)
        self.assertEqual(unit.refresh_at, HZ+1)
        self.assertFalse(rot.first_kill(unit, 2*HZ, 1.5))
        rot.release(2*HZ)
        unit.start = 18*HZ
        rot.deploy(unit.start)
        self.assertTrue(rot.first_kill(unit, unit.start, 1))

    def test_out_of_skill_and_disallowed_branch(self):
        for refresh, time in [(True, 8*HZ+1), (False, 1)]:
            rot = Rotation(self.card, {'refresh': refresh})
            rot.deploy(0)
            self.assertFalse(rot.first_kill(SimpleNamespace(start=0), time, 1))
        with self.assertRaises(ValueError):
            Rotation({**self.card, 'skill': {'slot': 2}}, {})

    def test_full_return_at_cooldown_boundary(self):
        final = read('b09actual.chart')['steps'][-1]
        seq = self.plan + [retreat(514.2), [530.2, TEX, final['pos'], final['facing']]]
        r = self.trial.run(seq, True)
        self.assertTrue(summary(r, seq)['complete'])
        self.assertEqual([e[3] for e in r['events'] if e[1] == 's3'], [3, 4])
        self.assertEqual([e[4] for e in r['events'] if e[1] == 'spend'], [113, 113])
        seq[-1][0] -= 1 / HZ
        r = self.trial.run(seq, True)
        self.assertEqual((r['reason'], r['used']), ('invalid', 3))
        self.assertIsNone(summary(r, seq)['loss'])

    def test_unavailable_or_wrong_origin(self):
        for action in [[514, TEX, [0, 0], 'retreat'], self.plan[-1]]:
            self.assertEqual(self.trial.run(self.plan + [action])['reason'], 'invalid')
        self.assertEqual(self.trial.run([retreat(482)])['reason'], 'invalid')
        with self.assertRaises(ValueError):
            read_job({**read('b09rot'), 'start': 10})

    def test_checkpoint_counts_each_spawn_once(self):
        orig = deepcopy(self.trial.ritual.mark)
        r = self.trial.run(self.plan, True)
        self.assertEqual(r, self.trial.run(self.plan, True))
        self.assertEqual(self.trial.ritual.mark, orig)
        self.assertEqual([e[2] for e in r['events'] if e[1] == 'spawn'], list(range(38, 53)))
        self.assertEqual((r['spawned'], r['pending'], r['alive']), (53, 0, 0))
        doc = chart(self.trial, self.plan, 'test')
        self.assertEqual(doc['steps'][-1]['when'], ['dp>=16'])
        for field, value in [('empty', False), ('resolved', 39), ('total', 54)]:
            obj = deepcopy(self.conf)
            obj['resume'][field] = value
            with self.assertRaises(ValueError):
                cases(obj)[0].run(self.plan)

    def test_timeout_and_unreached_input(self):
        self.trial.conf['seconds'] = 489
        score, results = evaluate([self.trial], self.plan)
        self.assertEqual((score[0], results[0]['reason']), (1, 'timeout'))
        self.assertGreater(results[0]['pending'], 0)
        self.trial.conf['seconds'] = 750
        score, results = evaluate([self.trial], self.plan + [retreat(740)])
        self.assertEqual((score[0], results[0]['reason']), (1, 'resolved'))

    def test_subtick_target_projection(self):
        p = self.trial.options[TEX][0][0]
        result = {'events': [[535.2, 'sample', [[1, p, 8000]]]]}
        options = targets([self.trial], [result], 535.3, Random(6), 2)
        self.assertTrue(any(tile == p for tile, _ in options))

    def test_final_counterfactual_and_actual_inputs(self):
        data = report()
        self.assertEqual(json.loads(json.dumps(data)), read('postflight'))
        self.assertEqual(data['opening']['b09live']['deaths'], [])
        self.assertEqual([e[:2] for e in data['opening']['b09r']['deaths']],
                         [[72.8, GUM], [72.8, ZIMA]])
        self.assertEqual([[r['loss'] for r in z['outcomes']] for z in data['decision']],
                         [[0, 3, 4], [0, 0, 1], [0, 0, 1], [0, 2, 1]])
        self.assertEqual([r['loss'] for r in data['recorded']], [5, None, 4])
        self.assertEqual(data['recorded'][1]['reason'], 'invalid')
        self.assertTrue(all(r['skill_match'] for r in data['recorded']))
        self.assertEqual(split(read('b09actual.chart'), 476.8)[1], {RAI: [496.7]})

    def test_targeting_only_changes_summons(self):
        pairs = measure()
        self.assertEqual(json.loads(json.dumps(pairs)), read('priority'))
        self.assertEqual(len(pairs['pairs']), 9)
        a = pairs['pairs'][0]
        self.assertEqual([a['first'][k] for k in ('sec', 'time_id', 'distance_id')],
                         [521.8, 48, 40])
        self.assertEqual([a[k]['loss'] for k in ('time', 'distance')], [3, 2])
        self.assertTrue(all(p['time']['resolved_counts'][2] == p['distance']['resolved_counts'][2]
                            for p in pairs['pairs']))
        self.trial.conf['summon_priority'] = 'typo'
        with self.assertRaises(ValueError):
            self.trial.run(self.plan)

    def test_pack_position_and_first_kill_sensitivity(self):
        data = approach()
        self.assertEqual(json.loads(json.dumps(data)), read('intercept'))
        rows = data['comparisons']
        self.assertEqual(data['group_size'], 5)
        self.assertEqual(rows['nominal']['first_hit'], [])
        self.assertEqual(len(rows['distance']['first_hit']), 3)
        self.assertTrue(rows['distance']['rearmed'])
        self.assertEqual(rows['carry_all']['first_kill'][-1], GUM)
        self.assertEqual(rows['carry_all']['reason'], 'invalid')
        self.assertIsNone(rows['carry_all']['loss'])
        self.assertEqual(rows['carry_last']['first_kill'][-1], TEX)
        self.assertEqual(len(rows['carry_last']['positions']), len(data['measurements']))


if __name__ == '__main__':
    unittest.main()
