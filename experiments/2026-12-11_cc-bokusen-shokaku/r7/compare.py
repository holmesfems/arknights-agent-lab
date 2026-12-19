"""Offline R7 comparison. The recording stays local under tmp/."""
import argparse
import csv
import json
import sys
from pathlib import Path
from bisect import bisect_left

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE / 'wideb'), str(ROOT / 'scripts'), str(HERE.parent)]
FILM = ROOT / 'tmp/cc/film'
OUT = ROOT / 'tmp/cc/compare'


def recording(folder):
    import cv2
    import state_detect as hud

    dest = OUT / folder.name
    dest.mkdir(exist_ok=True, parents=True)
    cache = dest / 'clock2.json'
    sources = [folder / name for name in ('index.jsonl', 'battle.frames.csv', 'battle.mp4')]
    if cache.exists() and cache.stat().st_mtime > max(p.stat().st_mtime for p in sources):
        return json.loads(cache.read_text())
    rows = [json.loads(s) for s in sources[0].read_text('utf-8-sig').splitlines()]
    if any(r.get('speed') not in ('1x', None) for r in rows):
        raise ValueError('Only 1x captures are supported')
    with sources[1].open(encoding='utf-8-sig') as f:
        wall = [float(row['elapsed_sec']) for row in csv.DictReader(f)]
    cfg = hud.hud_config(json.loads((ROOT/'knowledge/profiles/mumu-cn.json').read_text('utf8')))
    buttons = hud.load_templates(cfg.get('template_dir')).buttons
    box = cfg['boxes']['pause_btn']
    video = cv2.VideoCapture(str(sources[2]))
    frames = []
    try:
        for i, w in enumerate(wall):
            ok, im = video.read()
            if not ok or im.shape[:2] != (900, 1600):
                raise ValueError(f'Expected 1600x900 frame {i}')
            if w < rows[0]['wall_s']:
                continue
            scores = hud.match_button(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), box, buttons,
                                      ['btn_play', 'btn_pause'])
            if scores.get('btn_pause', 0) < max(cfg['button_min_score'], scores.get('btn_play', 0)):
                continue
            if not cv2.imwrite(str(dest/f'{i}.jpg'), cv2.resize(im, (960,540)), [cv2.IMWRITE_JPEG_QUALITY,88]):
                raise IOError(dest)
            frames.append(i)
    finally:
        video.release()
    # Re-anchor each play interval independently. Do not stretch the failed final run.
    clock = []
    for a,b in zip(rows,rows[1:]):
        segment = frames[bisect_left(frames,bisect_left(wall,a['wall_s'])):
                         bisect_left(frames,bisect_left(wall,b['wall_s']))]
        if not segment or b['game_t'] <= a['game_t']:
            continue
        # Ignore brief button flashes around UI transitions.
        groups = [[]]
        for i in segment:
            if groups[-1] and i > groups[-1][-1]+2:
                groups.append([])
            groups[-1].append(i)
        segment = max(groups, key=len)
        start = b.get('gauge_s',a['game_t'])
        for i in segment:
            t = round(start+wall[i]-wall[segment[0]],5)
            if not clock or t > clock[-1][0]:
                clock.append([t,i,wall[i]])
    if not clock:
        raise ValueError('No running frames found')
    clock.sort()
    cache.write_text(json.dumps(clock))
    return clock


def samples(lo, hi):
    return [round(i/30, 7) for i in range(int(lo*30), int(hi*30)+2)
            if lo <= round(i/30, 7) < hi]


def a116():
    from delay116 import WaitStone, recorded, start, T, trial, branch, diagonal
    frames = []

    class Observed(WaitStone):
        def run(self, until, *, pause=None):
            times = samples(self.cut or 0, pause or until)
            result = super().run(until, samples=times, pause=pause)
            frames.extend(self.frames)
            self.frames = []
            return result

    actions = recorded(116)[:50]
    actions[49] = dict(actions[49], t=173.8)
    b = Observed(start(dict(T, events=actions), 3185, 'launch').plan)
    b.interval_f, b.shape = 9, 'tile'
    # Same conditional assumptions as delay116 / match116, with no position shift.
    def advance(t):
        if b.run(500, pause=t) is not b:
            raise ValueError((b.t, b.errors, b.leaks))
    advance(104.811)
    b.dp, b.rec.phase = 16, 461
    advance(139)
    b = branch(b, 21, False)
    advance(147)
    b = trial(b, actions[41]['t'], actions[42]['t'], 3.97, .6, 0, .18, 1.07, resume=True)
    advance(159.5)
    advance(161)
    for enemy in b.enemies.values():
        diagonal(enemy)
    b.shadow = b.shadow - b.units['イネス']['area']
    advance(173.5)
    b.cfg = dict(b.cfg, coin_radius=3.97, coin_projectile=.18)
    advance(177.01)
    return dict(frames=frames, log=b.log, errors=b.errors, status="ongoing")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', nargs='?', type=Path, help='R7 model JSON (default A116 conditional replay)')
    parser.add_argument('--film', help='1x capture folder name under tmp/cc/film')
    parser.add_argument('--until', type=float, default=380)
    args = parser.parse_args()
    import model
    import battle_view
    if args.plan:
        result = model.Model(model.r6.read(args.plan)).run(args.until, samples=samples(0, args.until))
        name = args.plan.stem
    else:
        result = a116()
        name = 'A116'
    film = args.film or (None if args.plan else 'G3A116')
    if film and not film.isalnum():
        parser.error('Expected capture directory name')
    clock = recording(FILM/film) if film else []
    OUT.mkdir(exist_ok=True, parents=True)
    output = OUT / (name+'.html')
    data = dict(frames=result['frames'], tiles=[r[:4] for r in battle_view.DATA['tiles']],
                log=result['log'], errors=result['errors'], status=result['status'],
                clock=clock, film=film, name=name, preset=not args.plan)
    template = (HERE/'compare.html').read_text('utf8')
    payload = json.dumps(data, ensure_ascii=False, separators=(',',':'), allow_nan=False)
    output.write_text(template.replace('__PAYLOAD__',payload.replace('<',r'\u003c')), 'utf8')
    print(output, len(result['frames']), result['status'], result['errors'][:1])


if __name__ == '__main__':
    main()


