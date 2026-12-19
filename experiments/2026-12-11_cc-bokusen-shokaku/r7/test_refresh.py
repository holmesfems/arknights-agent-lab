import unittest
from windup import TickProbe, OUT, M, F, r6

class RefreshTests(unittest.TestCase):
    def test_same_prisoner(self):
        p=r6.read(OUT/'observed/G3A18.json')
        for enabled in (False,True):
            opts={} if enabled else dict(heal_on_burst=False)
            b=TickProbe(p,enemy_windup_f={M:18,F:14},**opts)
            self.assertEqual(b.heal_on_burst,enabled)
            b.run(82,pause=52)
            name=b.cage_name((3,2))
            cage=b.units[name]
            self.assertEqual(cage['hp'],1)
            expiry=cage['expire']
            b.run(82,pause=53)
            self.assertIs(cage,b.units[name])
            self.assertEqual(cage['expire'],expiry)
            self.assertEqual(cage['hp'],2 if enabled else 1)
            b.run(82)
            hits=[x['t'] for x in b.log if x['event']=='hit' and x.get('target')==name and x['t']>70]
            self.assertEqual(hits,[76.4,80.2] if enabled else [76.4])
            self.assertEqual(sum(x['event']=='cage_heal' and x['pos']==(3,2) for x in b.log),int(enabled))
