"""Export discrete, silent reference frames only. Keep game and video clocks separate."""
from pathlib import Path
import cv2,csv,json
here=Path(__file__).resolve().parent
folder=here/'sync'
folder.mkdir(exist_ok=True)
for lab,path,end in [('D02','film/D02/battle.mp4',8756),('water8','water8.mp4',2044)]:
    rows=list(csv.DictReader(open('gemini_review_out/telemetry/'+lab+'_telemetry_v2.csv')))
    valid=[(int(r['frame']),float(r['est_game_t'])) for r in rows if r['est_game_t'] and int(r['frame'])<=end]
    chosen={min(valid,key=lambda x:abs(x[1]-t)) for t in range(171)}
    chosen.update((n,t) for n,t in valid if n in ({350,2220,6300,6352,7039,7175,7482,7484,8321,8756} if lab=='D02' else {1533,1876,1908,1909,1944,1992,2044}))
    indexed=dict(sorted(chosen))
    cap=cv2.VideoCapture('../../tmp/cc/'+path)
    for n in range(max(indexed)+1):
        assert cap.grab()
        if n in indexed:
            ok,img=cap.retrieve()
            assert ok and cv2.imwrite(str(folder/f'{lab}-{n}.jpg'),img,[cv2.IMWRITE_JPEG_QUALITY,83])
    cap.release()
    (folder/(lab+'.json')).write_text(json.dumps(list(indexed.items())))
    print(lab,len(indexed),max(indexed))
