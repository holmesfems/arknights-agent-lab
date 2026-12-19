"""Concatenate paused segments of one real attempt and retain the action index."""
from pathlib import Path
import subprocess,json,csv,sys,cv2,imageio_ffmpeg
film=Path('../../tmp/cc/film').resolve()
def join(name,parts):
    assert parts and all(p.isalnum() for p in [name]+parts)
    out=film/name
    out.mkdir()
    paths=[film/p for p in parts]
    (out/'list.txt').write_text(''.join(f"file '../{p}/battle.mp4'\n" for p in parts),encoding='utf8')
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-f','concat','-safe','0','-i','list.txt','-c','copy','battle.mp4']
    subprocess.run(cmd,cwd=out,check=True)
    elapsed=game=0
    count=0
    with (out/'index.jsonl').open('w',encoding='utf8') as log,(out/'battle.frames.csv').open('w',newline='') as frames:
        wr=csv.writer(frames)
        wr.writerow(['frame','elapsed_sec','bar_px'])
        for path in paths:
            meta=json.loads((path/'battle.meta.json').read_text('utf8'))
            with (path/'battle.frames.csv').open() as src:
                for row in csv.DictReader(src):
                    end=elapsed+float(row['elapsed_sec'])
                    wr.writerow([count,round(end,6),row['bar_px']])
                    count+=1
            t=0
            for line in (path/'index.jsonl').read_text('utf8').splitlines():
                row=json.loads(line)
                # A gauge-synchronised run resets the player's local clock to
                # absolute battle seconds. Later rows share that time base.
                if 'gauge_s' in row and 'adjusted_ms' in row:
                    game=0
                t=row.get('game_t',t)
                row.update(segment=path.name,game_t=round(game+t,3),wall_s=round(elapsed+row['wall_s'],4))
                print(json.dumps(row,ensure_ascii=False),file=log)
            game+=t
            elapsed=end+1/meta['target_fps']
    cap=cv2.VideoCapture(str(out/'battle.mp4'))
    assert int(cap.get(7))==count
    cap.set(1,count-1)
    assert cap.read()[0]
    cap.release()
    print(name,count,game)
if __name__=='__main__':join(sys.argv[1],sys.argv[2:])
