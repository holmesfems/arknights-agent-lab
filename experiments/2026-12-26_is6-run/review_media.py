"""Build optional browser copies of this run's local clips. No emulator or audio.

Capture indices refer to battle.mp4. The joined review inserts actual stills in
the gaps and therefore uses a different index. No original is ever overwritten.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from stages import HERE, ROOT, RAW, load, write
sys.path.insert(0, str(ROOT / 'scripts'))
from recording_review import read_clip, render, video_info

LOCAL = RAW.parent
MARKS = {
    '915': (45, 'グムと怒潮ズィマーが退場'),
    '935': (19, '地獄変相で梁を迎撃'),
    '967': (38, '2400表示とレイディアン退場'),
    '983': (21, 'ケルシー・エスペランタの5234表示'),
    '986': (4, '易の第一形態のHPが尽きた後'),
    '1015': (22, '易の撃破を確認'),
    '1027': (11, '右の着弾光の間隔を測った区間'),
    '1036': (19, 'MISSION ACCOMPLISHED'),
}
FPS = 15


def clip_order(p):
    return (1, int(p.name)) if p.name.isdigit() else (0, p.name)


def clips(battle):
    root = LOCAL / battle
    folders = sorted((p.parent for p in root.glob('*/battle.meta.json')), key=clip_order)
    if not folders:
        raise FileNotFoundError(root)
    notes = {}
    if battle == 'b09':
        for seg, pair in MARKS.items():
            notes[seg] = dict(title=f'{seg}　{pair[1]}', highlights=[pair])
        for image, _, name, op, *_ in load(HERE / 'trace.json')['events']:
            notes[str(image)] = dict(title=f'{image}　{name} {op}')
    doc = [read_clip(folder, root, notes) for folder in folders]
    dest = root / 'recording-review.html'
    html = render(doc)
    if dest.exists() and dest.read_text(encoding='utf8') != html:
        raise FileExistsError(dest)
    if not dest.exists():
        dest.write_text(html, encoding='utf8', newline='\n')
    print(battle, len(doc), 'clips', sum(c['frames'] for c in doc), 'frames', flush=True)
    return doc


def ffmpeg(*args):
    binary = shutil.which('ffmpeg')
    if not binary:
        from imageio_ffmpeg import get_ffmpeg_exe
        binary = get_ffmpeg_exe()
    subprocess.run([binary, '-nostdin', '-n', '-loglevel', 'error', *map(str, args)],
                   check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def join(doc):
    """Join actual battle recordings and confirmed stills in chronological order."""
    root = LOCAL / 'b09'
    target = root / 'review-run.mp4'
    index = root / 'review-index.json'
    if target.exists() or index.exists():
        raise FileExistsError(target)
    shots = {int(c['key']): c for c in doc if c['key'].isdigit()}
    entries = []
    count = 0
    # The separate 16 fps opening movie remains in recording-review.html.
    # This 15 fps copy starts on the first paused board and ends at victory.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        scratch = Path(tmp)
        sources = []
        for n in range(min(shots)-1, max(shots)+1):
            if n in shots:
                src = root / str(n) / 'review.mp4'
                num = shots[n]['frames']
                if abs(shots[n]['fps'] - FPS) > .001:
                    raise ValueError(str(src))
                kind = 'movie'
            else:
                path = LOCAL / f'{n}.png'
                src = scratch / f'{n}.mp4'
                num = 12
                ffmpeg('-loop', '1', '-framerate', FPS, '-i', path, '-frames:v', num,
                       '-an', '-map_metadata', '-1', '-c:v', 'libx264', '-threads', 3,
                       '-preset', 'veryfast', '-crf', 21, '-pix_fmt', 'yuv420p', '-g', 30, src)
                kind = 'still'
            sources.append("file '" + src.relative_to(root).as_posix() + "'")
            entries.append(dict(image=n, kind=kind, start_frame=count,
                                sec=round(count/FPS, 4), frames=num))
            count += num
        playlist = scratch / 'concat.txt'
        playlist.write_text(''.join(line.replace("file '", "file '../") + '\n'
                                    for line in sources), encoding='ascii')
        dest = scratch / 'review-run.mp4'
        ffmpeg('-f', 'concat', '-safe', 0, '-i', playlist, '-map', '0:v:0',
               '-an', '-c', 'copy', '-movflags', '+faststart', dest)
        length, fps = video_info(dest)
        if length != count or abs(fps-FPS) > .03:
            raise ValueError((count, length, fps))
        dest.rename(target)
        write(index, dict(fps=FPS, frames=count, clips=entries))
    print('b09', len(entries), 'entries', count, 'frames', round(count/FPS, 2), 'sec')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('battles', nargs='*')
    ap.add_argument('--join', action='store_true')
    args = ap.parse_args()
    for name in args.battles or ['b09']:
        if name not in [f'b0{i}' for i in range(2,10)]:
            ap.error('choose b02 through b09')
        result = clips(name)
        if name == 'b09' and args.join:
            join(result)
