from live_fall import HERE, FILM, sys, cv2, np
import unittest
sys.path.insert(0,str(HERE.parents[1]))
from play import ready_stone_x

class LateStone(unittest.TestCase):
    def test_uncertain(self):
        for level in (0,255):
            self.assertIsNone(ready_stone_x(np.full((900,1600,3),level,np.uint8)))

    @unittest.skipUnless((FILM/'G3A98d/battle.mp4').exists(),'requires local footage')
    def test_hand_changes(self):
        for k,t,expected in [('98',302,929),('98b',18.6,780),('98c',1,780),
                             ('98d',0,None),('98d',3.5,634),('98e',.1,None)]:
            with self.subTest(k=k,t=t):
                v=cv2.VideoCapture(str(FILM/f'G3A{k}/battle.mp4'))
                v.set(cv2.CAP_PROP_POS_MSEC,t*1000)
                ok,a=v.read()
                v.release()
                self.assertTrue(ok)
                self.assertEqual(ready_stone_x(a),expected)

if __name__=='__main__':
    unittest.main()
