import unittest
from run50 import audit, replay, squad


class Run50Tests(unittest.TestCase):
    def test_strict(self):
        original = squad.inputs()
        row = replay(('default', 0, True))
        self.assertFalse(row['strict'])
        self.assertEqual((row['outcome'], row['done'], row['kills'], row['life']),
                         ('DEFEAT', 28, 19, 0))
        self.assertAlmostEqual(row['t'], 116.8666667)
        self.assertEqual(row['leak'][0]['id'], 19)
        self.assertEqual(original, squad.inputs())

    def test_audit(self):
        a = audit(legacy=True)
        self.assertEqual(len(a['states']), 35)
        self.assertEqual(a['mae'], [0.543, 0.543, 0.029])
        self.assertEqual([x['op'] for x in a['stage'] if x.get('id') == 19],
                         ['dive', 'surface'])

    def test_contact(self):
        a = audit('contact', 27597, legacy=True)
        events = [x['event'] for x in a['events'] if x.get('id') == 19]
        self.assertIn('block', events)
        self.assertIn('kill', events)
        self.assertEqual(a['leak'][0]['id'], 84)
        self.assertAlmostEqual(a['leak'][0]['t'], 269.9666667)


class Run50GateTests(unittest.TestCase):
    def test_gate(self):
        from run50_gate import probe, phase_probe
        ref = probe(('0000', 16))
        self.assertTrue(ref['match'])
        self.assertIsNone(ref['block19'])
        alt = probe(('1101', 16))
        self.assertTrue(alt['match'])
        self.assertEqual(alt['block19'], 108.76667)
        phase = phase_probe(('local2', 16))
        self.assertEqual(phase['leak'][0]['id'], 18)
        self.assertEqual(phase['counters'][13:15], [(107.8, 14), (108.8333333, 15)])
        self.assertTrue(any(x['event']=='block' and x['id']==19 and x['t']==108.8333333
                            for x in phase['events']))

class Run50ClockTests(unittest.TestCase):
    def test_deploy_frame(self):
        from run50_block import trial
        first = trial(('deployment', 0, 2))
        earlier = trial(('deployment', -1, 2))
        rounded = trial(('floor', 0, 2))
        self.assertEqual(first['leaks'][0]['id'], 19)
        self.assertEqual(earlier['leaks'][0]['id'], 18)
        self.assertEqual(earlier['upper']['events'][0][:2], ('block', 108.8333))
        self.assertEqual(rounded['upper']['events'][0], earlier['upper']['events'][0])
        self.assertEqual(rounded['lower']['stage'][0]['op'], 'dive')
