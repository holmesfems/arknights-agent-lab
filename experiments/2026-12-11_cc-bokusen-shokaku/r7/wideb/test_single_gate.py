import unittest
from single_gate import HERE, json
from observe85 import observed
from live_compare import FILM

class GateTest(unittest.TestCase):
    def test_plan(self):
        steps=json.loads((HERE/'live85.json').read_text('utf8'))['steps']
        gate=[s for s in steps if s.get('lab_pos')==[3,0] and s['op']=='device']
        self.assertEqual([(s['tx'],s['ty']) for s in gate],[(740,247)])
        self.assertFalse(any(s['id']=='gate_second' or (s.get('tx'),s.get('ty'))==(762,209) for s in steps))

    @unittest.skipUnless((FILM/'G3A85/index.jsonl').exists(),'needs local A85')
    def test_observation(self):
        from observe85 import setup,branch,trial
        a=observed()
        self.assertEqual(a[42]['t'],152.427)
        self.assertEqual(a[-1]['pos'],[3,0])
        b=setup(a,3106)
        self.assertIs(b.run(500,pause=139),b)
        b=branch(b,21,False)
        self.assertIs(b.run(500,pause=147),b)
        c=trial(b,a[41]['t'],a[42]['t'],3.97,.6,0,.18,1.13,resume=True)
        self.assertTrue(any(e['event']=='coin_miss' and e['id']==31 for e in c.log))
        c.shape='tile'
        self.assertIs(c.run(500,pause=160.9),c)
        self.assertEqual((c.kills,c.checks[-1]['auto']),(22,(4,0)))
        self.assertIs(c.run(500,pause=165),c)
        self.assertNotIn((3,0),c.stones)
        self.assertGreaterEqual(c.t-c.last_stone,4)
        with self.assertRaisesRegex(ValueError,'enemy on stone tile'):
            c.device(dict(a[-1],t=c.t))

if __name__=='__main__':unittest.main()
