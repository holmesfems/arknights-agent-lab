import unittest
from run50_mid import Trial,squad,examine

class MidTest(unittest.TestCase):
    # Replay the archived route that reaches the 185s coin pair.
    def test_aim_and_recovery(self):
        b=Trial(dict(squad.inputs(),seed=50002,model=dict(soldier_wait_f=0)))
        b.mode='floor'
        b.fish_cost=2
        b.run(330,pause=186.5)
        for i in (40,41):
            def first(event):
                return next(x['t'] for x in b.log if x['event']==event and x.get('id')==i)
            self.assertEqual(first('spawn'),first('aim'))
        self.assertEqual(b.enemies[41]['coins'],2)
        upper,lower=b.enemies[40],b.enemies[41]
        self.assertAlmostEqual(upper['stop'],185+25/30+(18+45)/30)
        self.assertAlmostEqual(lower['stop'],first('cancel')+19/30)
        self.assertAlmostEqual(lower['next'],first('aim')+90/30)
        b.run(330,pause=189)
        self.assertEqual(b.enemies[40]['coins'],0)
        shots=[x['t'] for x in b.log if x['event']=='coin' and x['id']==40]
        self.assertAlmostEqual(shots[0],185+25/30+18/30)
        self.assertAlmostEqual(shots[-1]-shots[0],51/30)
        self.assertAlmostEqual(b.enemies[40]['stop'],shots[-1]+45/30)
        aims=[x['t'] for x in b.log if x['event']=='aim' and x['id']==41]
        self.assertEqual(len(aims),2)
        self.assertAlmostEqual(aims[1]-aims[0],90/30)
        self.assertAlmostEqual(b.enemies[40]['pos'][0],10,places=5)

    def test_fixed_recovery_with_short_period(self):
        b=Trial(dict(squad.inputs(),seed=50002,model=dict(soldier_wait_f=0,coin_interval=52/30)))
        b.mode='floor'
        b.fish_cost=2
        b.run(330,pause=188.5)
        shots=[x['t'] for x in b.log if x['event']=='coin' and x['id']==40]
        self.assertEqual(len(set(shots)),2)
        self.assertAlmostEqual(b.enemies[40]['stop']-shots[-1],45/30)

    def test_coin_options(self):
        b=Trial(dict(squad.inputs(),model=dict(coin_interval=1.8,coin_windup=.4,cancel_pause=.7)))
        self.assertEqual((b.cfg['coin_interval'],b.cfg['coin_windup']),(1.8,.4))
        self.assertIsNone(b.coin_cancel_f)
        from model import Model,r6
        old=Model(r6.read(r6.HERE/'plans/bridge.json'),measured_coins=False)
        self.assertEqual((old.cfg['coin_interval'],old.cfg['coin_windup']),(2,.5))

    def test_retry(self):
        x=examine((52,True,50002))
        self.assertTrue(x['later'])
        self.assertEqual(x['hits'],[[186.88333,188.61667],[189.91667,191.68333]])

