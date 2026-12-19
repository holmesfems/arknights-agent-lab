import unittest
import fish_phase as f
import replay

class ReturnTests(unittest.TestCase):
    def setUp(self):
        replay.install()

    def test_observed(self):
        t,events=f.trial(1)
        self.assertIsNotNone(t)
        self.assertEqual([(round(30*(e['t']-4)),e['op'],e['pos']) for e in events],
            [(0,'surface',f.X),(1,'surface',f.X),(44,'return_start',f.B),
             (52,'dive',f.B),(58,'swim',f.D)])

    def test_clock(self):
        for hz in (30,60):
            for start in (4,5.175,157,157+1/30):
                r=f.lab.board(True)
                s=r.s
                s.glyphs[f.A]='Fortune'
                for n,q in enumerate([f.B,f.C],1):
                    s._dive(r.add(n,pos=q),q,0)
                e=r.b.enemies[1]
                e['_hop']=start
                s._hop(e)
                for j in range(1,2*hz):
                    s.move(e,round(start+j/hz,7),1/hz,1)
                    if j==46*hz//30:
                        self.assertEqual(s.glyphs[f.B],'Occupied')
                        self.assertFalse(s.device(f.B,'Knife'))
                self.assertEqual(s.events[-1]['op'],'dive')
                self.assertEqual(round((s.events[-1]['t']-start)*30),52)
                self.assertAlmostEqual(e['_hop'],start+172/30,places=5)

    def test_print(self):
        r=f.lab.board(True)
        e=r.add(1,pos=f.B)
        r.s._dive(e,f.B,0)
        r.s._surface(e,f.B,1,True)
        self.assertEqual(e['_wait'],0)
        self.assertEqual(e['_lock'],41)

    def test_control(self):
        replay.install(returns=False)
        try:
            self.assertFalse(any(hidden for _,hidden in f.lab.three(False)['final']))
        finally:
            replay.install()

    def test_routes(self):
        self.assertEqual(f.lab.single(True)[3:],[f.B,f.C]*3)
        self.assertEqual(f.lab.single(False)[3:],[f.B,f.C,f.D,f.E,(6,3)])

if __name__=='__main__':unittest.main(verbosity=2)
