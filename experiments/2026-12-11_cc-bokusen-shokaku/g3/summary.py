"""Summarize observed play states. Never infer defeat or a clear from a halt."""
import csv,json,sys
from pathlib import Path
import cv2

here=Path(__file__).resolve().parent
def summarize(run):
    folder=here.parents[2]/'tmp/cc/film'/run
    args=json.loads((folder/'arguments.json').read_text(encoding='utf8'))
    rows=[json.loads(x) for x in (folder/'index.jsonl').read_text(encoding='utf8').splitlines()]
    fail=next((r for r in rows if r.get('error')),None)
    last=rows[-1] if rows else {}
    ok=rows[:-1] if fail else rows
    seen=next((r for r in reversed(rows) if r.get('enemies')), {})
    cap=cv2.VideoCapture(str(folder/'battle.mp4'))
    n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    frame=None
    evidence=[]
    if n and (folder/'battle.frames.csv').exists():
        with (folder/'battle.frames.csv').open() as f:
            frames=list(csv.reader(f))[1:]
        if frames: frame=int(frames[-1][0])
        # film.py records wall_s just before launching the recorder. Calibrate
        # the offset with the two seconds of post-roll, keeping the estimate
        # separate from frame numbers verified by inspection.
        if frames and rows:
            offset=last['wall_s']+2-float(frames[-1][1])
            for r in rows:
                if r is fail or r['id'] in ('retreat_decoy','aim','stone3','mountain','ines4','after_stamp','fetch',
                    'cashA','release_middle','retire_ines','to_print','stamp140','decoy','ines_return','upper160'):
                    i=min(frames,key=lambda pair:abs(float(pair[1])+offset-r['wall_s']))
                    evidence.append([r['id'],int(i[0])])
    sync=[(r['id'],r['gauge_s'],r.get('game_t')) for r in rows if 'adjusted_ms' in r and 'gauge_s' in r]
    result=dict(trial=run,battle=run.rstrip('abcdefghijklmnopqrstuvwxyz'),arguments=args,
                initial_clock='relative' if '--from' in args else 'battle',sync=sync,
                result='halt' if fail else 'plan_end' if rows else None,
                last_ok=ok[-1]['id'] if ok else None,game_s=last.get('game_t'),
                last_seen_kills=seen.get('enemies',[None])[0],kills_at_s=seen.get('game_t'),
                first_error={k:fail.get(k) for k in ('id','game_t','error','cost','deploy_left','scene')} if fail else None,
                last_frame=frame,screen='fail_'+fail['id']+'.jpg' if fail and (folder/('fail_'+fail['id']+'.jpg')).exists() else 'end.jpg',
                estimated_frames=evidence,first_prediction_delta=None,hypothesis=None)
    (here/(run+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    for run in sys.argv[1:]: summarize(run)
