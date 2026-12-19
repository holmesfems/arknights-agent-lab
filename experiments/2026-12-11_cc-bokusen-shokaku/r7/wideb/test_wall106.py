"""Classify the 106 s mountain independently of kill and card counts."""
from live_fall import HERE, FILM, sys, cv2, np
import unittest
sys.path.insert(0,str(HERE.parents[1]))
from play import upper_wall_state, Runner

class WallTest(unittest.TestCase):
    def test_assertions(self):
        st=dict(scene='battle_paused',life=1)
        step=dict(expect=dict(upper_wall_106=True))
        check=Runner.check_assertions
        self.assertIn('unconfirmed',check(None,step,st)[1])
        self.assertEqual(check(None,{},st),([],None))
        frame=np.zeros((900,1600,3),np.uint8)
        frame[152:202,910:970]=[106,101,97]
        self.assertEqual(check(None,step,st,frame),([],None))
        self.assertIn('unconfirmed',check(None,step,dict(st,scene='battle_running'),frame)[1])
        frame[152:202,910:940]=0
        frame[152:202,940:970]=80
        self.assertTrue(check(None,step,st,frame)[1].startswith('unlucky:'))

    def test_unknown(self):
        for size in ((450,800,3),(900,1600,3),(720,1280,3)):
            self.assertEqual(upper_wall_state(np.zeros(size,np.uint8)),'unknown')

    @unittest.skipUnless((FILM/'G3A92/check_fortune.jpg').exists(),'requires local footage')
    def test_paused(self):
        for k in [*range(74,86),87,90,91,92]:
            with self.subTest(k=k):
                expected='open' if k in (83,87,91,92) else 'wall'
                folder=FILM/f'G3A{k}'
                im=cv2.cvtColor(cv2.imread(str(folder/'check_fortune.jpg')),cv2.COLOR_BGR2RGB)
                self.assertEqual(upper_wall_state(im),expected)
                self.assertEqual(upper_wall_state(cv2.resize(im,(1600,900))),expected)

if __name__=='__main__':unittest.main()
