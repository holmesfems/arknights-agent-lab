import json
import unittest
from pathlib import Path
from model import Model


class DroneCooldownTests(unittest.TestCase):
    plan = json.loads((Path(__file__).parent/'wideb'/'ed2.json').read_text('utf8'))

    def test_g3a37_card(self):
        b = Model(dict(self.plan, seed=2001))
        b.run(500, pause=120.56)
        self.assertAlmostEqual(b.drone_ready, 127.58)
        self.assertAlmostEqual(b.drone_ready - 120.56, 7.1, delta=.1)
        a = dict(op='device', value='Drone', pos=[7,1], cost=3)
        before = b.dp
        with self.assertRaisesRegex(ValueError,'cooldown'):
            b.device(a)
        self.assertEqual(b.dp,before)
        b.t = b.drone_ready
        b.dp = 10
        with self.assertRaises(ValueError):
            b.device(dict(a,pos=[2,1]))
        self.assertEqual(b.drone_ready,b.t)
        b.device(a)
        self.assertEqual(b.drone_ready,b.t+18)

    def test_wideb(self):
        b = Model(dict(self.plan,seed=2001))
        self.assertEqual(b.run(500)['outcome'],'INVALID')
        self.assertEqual(b.errors[0]['reason'],'drone redeploy cooldown')
        self.assertAlmostEqual(b.errors[0]['t'],164.8666667)
        old = Model(dict(self.plan,seed=2001,model=dict(drone_cd_f=0,keep_mountain_glyph=False,stamp_drones=False)))
        old.run(500)
        self.assertEqual((old.t,old.kills),(230.3,43))

    def test_bad_cd(self):
        for value in [True,-1,2.5]:
            with self.assertRaises(ValueError):
                Model(dict(self.plan,model=dict(drone_cd_f=value)))

    def test_ridge_break_reprint_and_extract(self):
        b=Model(dict(self.plan,seed=2001))
        b.run(500,pause=149)
        stage=b.stage
        p=(6,0)
        self.assertNotIn(p,stage.walls)
        self.assertEqual(stage.glyphs[p],'Highland')
        stage._print(180.3,[],[],[])
        self.assertIn(p,stage.walls)
        self.assertEqual(stage.ridges[p]['hp'],stage.cfg['wall_hp'])
        self.assertTrue(stage.device(p,'Knife',181))
        stage.tick(182,[],[])
        self.assertNotIn(p,stage.walls)
        self.assertEqual(stage.glyphs[p],'Empty')
        self.assertEqual(stage.hand,'Highland')
