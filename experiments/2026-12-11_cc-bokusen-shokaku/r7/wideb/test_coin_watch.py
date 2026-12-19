"""Replay the selected-unit frames only. No live emulator connection."""
from live_fall import *
sys.path.insert(0,str(HERE.parents[1]))
from play import bagpipe_coin_score
import unittest
def seq(k):
 d=FILM/f'G3A{k}'
 v=cv2.VideoCapture(str(d/'battle.mp4'))
 with (d/'battle.frames.csv').open(encoding='utf-8-sig') as f: ts=np.array([float(r['elapsed_sec']) for r in csv.DictReader(f)])
 z=[json.loads(l) for l in (d/'index.jsonl').read_text('utf8').splitlines()]
 t=next(x['wall_s'] for x in z if x['id']=='aim')
 end=next(x['wall_s'] for x in z if x['id']=='retreat_decoy')
 i=int(np.searchsorted(ts,t));v.set(1,i)
 while i<len(ts) and ts[i]<end:
  ok,x=v.read()
  if not ok:raise IOError(i)
  yield ts[i],x
  i+=1
 v.release()

class CoinWatch(unittest.TestCase):
    def test_wrong_size(self):
        self.assertEqual(bagpipe_coin_score(np.zeros((450,800,3),np.uint8)),0)

    @unittest.skipUnless((FILM/'G3A81/battle.mp4').exists(),'needs local recordings')
    def test_flight(self):
        for k in (74,75,76,78,79,81,82,84,85):
            with self.subTest(k=k):
                scores=[(t,bagpipe_coin_score(x[:,:,::-1])) for t,x in seq(k)]
                times=[t for t,v in scores if v>=.86]
                print(k,round(max(v for _,v in scores),3),list(map(float,times[:1])),len(times))
                if k in (79,81,82,84,85):
                    self.assertTrue(times)
                    self.assertAlmostEqual(times[0],{79:248.48,81:248.94,82:248.008,84:248.841,85:247.774}[k],delta=.075)
                else:
                    self.assertFalse(times)
if __name__=='__main__':unittest.main()
