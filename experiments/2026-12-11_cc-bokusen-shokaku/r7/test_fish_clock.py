"""Sub-frame scheduling, not evidence for which fish wins a same-frame tie."""
import json
import unittest
from pathlib import Path
from model import Model, fish_deadline


class FishClock(unittest.TestCase):
    def test_frame_quantum(self):
        self.assertEqual(fish_deadline(221.63333336666668), 221.6333333)
        self.assertEqual(fish_deadline(221.633334), 221.633334)
        self.assertEqual(fish_deadline(221.64), 221.64)

    def test_vacated_tile(self):
        path = Path(__file__).parent / 'wideb' / 'frames_729.json'
        p = json.loads(path.read_text(encoding='utf8'))
        for e in p['events']:
            if e['t']==104:
                e['t']=104.5
            elif e['t']==198:
                e['pos']=[4,2]
            elif e['t']==202.5:
                e['t']=203
        for aligned in (False, True):
            with self.subTest(aligned=aligned):
                b=Model(dict(p,seed=1184,model=dict(align_fish_clock=aligned)))
                self.assertIs(b.run(500,pause=221.64),b)
                self.assertEqual(b.enemies[50]['hidden'],aligned)
                self.assertEqual(b.stage.glyphs[4,3],'Fish' if aligned else 'Empty')
