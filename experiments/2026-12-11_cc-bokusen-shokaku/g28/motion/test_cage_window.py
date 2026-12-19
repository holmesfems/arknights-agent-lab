from unittest import TestCase
import sys
sys.path.insert(0,'g28/motion')
import cage_window as c
import nerve_view

class CageWindow(TestCase):
    def test_guard(self):
        rows=[(i/30,i,on) for i,on in enumerate([False,True,True,False,True,True,True,False,False])]
        self.assertEqual(c.transitions(rows),[rows[4]])
        self.assertFalse(c.transitions(rows[:5]+rows[6:]))

    def test_region(self):
        a=c.np.zeros((900,1600,3),'uint8')
        a[490:496,912:965]=255
        self.assertFalse(c.cyan(a))
        a[490:496,912:965]=[235,205,80]
        self.assertTrue(c.cyan(a))

    def test_recapture(self):
        cage="彷徨の檻@6,3"
        log=[dict(event="hit",t=1,target=cage,hp=1),
             dict(event="capture",t=2,pos=[6,3],ids=[2,3]),
             dict(event="hit",t=3,target=cage,hp=1),
             dict(event="hit",t=4,target=cage,hp=0),
             dict(event="death",t=4,name=cage)]
        self.assertEqual(c.predict(log,0,5)['edges'],[(1,True),(2,False),(3,True),(4,False)])

    def test_simultaneous_hits(self):
        def hit(t,hp):
            return dict(event="hit",target="彷徨の檻@6,3",hp=hp,t=t)
        log=[hit(1.,1),hit(1.,0),hit(1.0333333,1),hit(1.0666667,0)]
        r=c.predict(log,0,2)
        self.assertEqual(r["events"],log)
        self.assertEqual(r["edges"],[(1.0333333,True),(1.0666667,False)])

    def test_clock(self):
        data=dict(clock=[[114.17,6041,0]],frames=[dict(t=115)],log=[])
        nerve_view.attach('</nav></script>',data,'D02')
        self.assertEqual(data["nerveMarks"],[[114.17,"録画　右檻付近の水色バー出現 #6041"]])

    def test_film(self):
        marks=c.json.loads(c.Path(nerve_view.__file__).with_name('cage_v2.json').read_text())
        self.assertEqual(len(marks),7)
        for v in marks.values():
            self.assertEqual([a[2] for a in v['edges'][:3]],[True,False,True])
            self.assertAlmostEqual(v['edges'][2][0]-v['edges'][0][0],2.5,delta=.1)

