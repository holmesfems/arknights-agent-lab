"""A97/A98 slot change and A101 loss of the hidden drone to the stamp."""
import json
import unittest
from pathlib import Path
from model import Model


class StampDroneTests(unittest.TestCase):
    plan = json.loads((Path(__file__).parent / 'wideb' / 'policy_1791.json').read_text('utf8'))

    def test_hidden_drone_on_glyph_only(self):
        b = Model(self.plan)
        self.assertIs(b.run(500, pause=179.99), b)
        self.assertEqual(set(b.drones), {(3, 1), (7, 0)})
        self.assertGreater(b.drone_targets[3, 1]['exposed'], 180)
        before = b.slots()
        self.assertIs(b.run(500, pause=181), b)
        self.assertEqual(set(b.drones), {(7, 0)})
        self.assertEqual(set(b.drone_targets), {(7, 0)})
        self.assertEqual(b.slots(), before + 1)
        hits = [(e['t'], e['pos']) for e in b.log if e['event'] == 'stamp_drone']
        self.assertEqual(hits, [(180, (3, 1))])

    def test_a101_highland_and_intact_wall(self):
        b = Model(self.plan)
        b.run(500, pause=179.99)
        p = (6, 0)
        self.assertIn(p, b.stage.glyphs)
        b.drones[p] = b.drones.pop((3, 1))
        b.drone_targets[p] = dict(b.drone_targets.pop((3, 1)), pos=p)
        b.stage.walls = frozenset({p})
        b._stamp_drones()
        self.assertIn(p, b.drone_targets)
        b.stage.walls = frozenset()
        b._stamp_drones()
        self.assertNotIn(p, b.drone_targets)
        self.assertNotIn(p, b.drones)

    def test_invalid_flag(self):
        with self.assertRaisesRegex(ValueError, 'stamp_drones'):
            Model(dict(self.plan, model={'stamp_drones': 1}))

if __name__ == '__main__':
    unittest.main()
