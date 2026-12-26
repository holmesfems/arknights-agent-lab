"""Reproduce and verify phase 2 without device access. No downloads unless --fetch."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

from stages import BASE, REV, ROOT, RAW, HERE, RUN, FIRST, load, stage, topic, level

# Each job reads a frozen input and writes only below the provided new directory.
# challenge.py compares against the sealed b09a frontier. Its regenerated copy
# is compared with that input as part of the same audit.
JOBS = {
    'b09': 'fortify', 'b09a': 'fortify', 'b09check': 'challenge',
    'b09late': 'late', 'b08reuse': 'redeploy', 'b08cap': 'redeploy',
    'b09rot': 'redeploy', 'b09third': 'redeploy', 'b09finish': 'finish',
}


def require(test, msg):
    if not test:
        raise ValueError(msg)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def sources(fetch=False):
    manifest = load(HERE / 'sources.json')
    require((manifest['revision'], manifest['base']) == (REV, BASE), 'wrong revision')
    if fetch:
        RAW.mkdir(parents=True, exist_ok=True)
    for name, expected in manifest['sha256'].items():
        require(name.startswith(('levels/', 'excel/')) and name.endswith('.json')
                and '..' not in name and all(c.isalnum() or c in '_-./' for c in name), name)
        dest = RAW / Path(name).name
        if not dest.exists() and fetch:
            with urlopen(BASE + name, timeout=60) as response:
                blob = response.read()
            require(hashlib.sha256(blob).hexdigest() == expected, name)
            with dest.open('xb') as f:
                f.write(blob)
        require(dest.exists(), f'{name} missing. Use audit_run.py --fetch to restore missing raw files.')
        require(digest(dest) == expected, f'changed source {name}')
    print('sources', len(manifest['sha256']), REV)


def records():
    return [json.loads(line) for line in (HERE / 'decisions.jsonl').read_text(encoding='utf8').splitlines()]


def identity():
    a = load(HERE / 'run.json')
    front = load(HERE / a['initial'])
    rows = records()
    require(front['run_id'] == a['run_id'] == RUN and not a['runs_started_in_phase2'], 'run id')
    require(a['data_revision'] == REV and a['topic'] == front['topic'] == 'rogue_5', 'theme')
    require(a['grade'] == load(FIRST / 'case.json')['grade'], 'difficulty')
    require(topic()['difficulties'][a['grade']]['name'] == a['difficulty'], 'grade name')
    required = {'evidence', 'node', 'state', 'choices', 'action', 'reason', 'predicted', 'actual'}
    require(all(r['run_id'] == RUN and all(r.get(k) for k in required) for r in rows), 'decision')
    require(rows[0]['evidence'].startswith('087') and rows[-1]['evidence'].endswith('1063'), 'bounds')
    totals = Counter()
    expected_ids = {f'b{i:02}' for i in range(1, 10)}
    require({b['battle_id'] for b in a['battles']} == expected_ids, 'incomplete battle list')
    for entry in a['battles']:
        sid, name = entry['stage_id'], entry['name']
        require(entry['battle_id'] in {r['node'] for r in rows}, 'no decision for ' + sid)
        require(load(HERE / entry['plan'])['stage'] == name == stage(sid)['name'], sid)
        require((HERE / entry['input']).is_file(), 'input ' + sid)
        require((stage(sid)['difficulty'] == 'FOUR_STAR') == (entry['kind'] == 'elite'), sid)
        require(level(sid, entry['model_alt'])['waves'], 'no stage data')
        real = entry['actual']
        require(real['won'] and real['display'][0] == real['display'][1] > 0, 'completion ' + sid)
        totals[entry['kind']] += 1
    require(all(totals[k] == a['summary'][k] for k in ('normal', 'elite', 'boss')), 'battle counts')
    end = a['ending']
    require(end['confirmed'] and end['battle_id'] == a['battles'][-1]['battle_id'], 'ending')
    require(topic()['endings'][end['id']]['name'] == end['name'], 'JP ending')
    bank = a['investment']
    paid = bank['deliberate_investment']
    require(bank['wallet_before'] - bank['wallet_after'] == paid and
            bank['balance_before'] + paid == bank['balance_after_shop'], 'shop flow')
    require(bank['balance_after_shop'] + sum(bank['bonus_on_ending'].values()) ==
            bank['balance_final'], 'end bonus')
    exp = a['post_battle']['raidian_exp']
    require(exp['from'][1] + exp['added'] - exp['from'][2] == exp['to'][1], 'EXP')
    print('records', len(rows), dict(totals), end['name'])


def sealed():
    seal = load(HERE / 'b09check/seal.json')
    require(seal['run_id'] == RUN and seal['version'] == REV, 'seal')
    for key, expected in seal['hashes'].items():
        file = HERE / key
        # Git on Windows may change LF to CRLF, including for CSV.
        data = file.read_bytes()
        lf = data.replace(b'\r\n', b'\n')
        require(any(hashlib.sha256(v).hexdigest() == expected for v in
                    (data, lf, lf.replace(b'\n', b'\r\n'))), f'changed sealed file {key}')
    with (HERE / 'b09check/grid.csv').open(encoding='utf8') as f:
        rows = [v for v in csv.DictReader(f) if v['option'] == seal['first']]
    print('seal', len(seal['hashes']), 'resolved scenarios', sum(v['result'] == 'resolved' for v in rows), '/', len(rows))


def local():
    from postflight import pulses
    import cv2
    import numpy as np
    info = load(HERE / 'evidence.json')
    root = RAW.parent
    require(info['run_id'] == RUN and ROOT / info['local'] == root, 'local paths')
    for path, check in info['sha256'].items():
        require(digest(root / path) == check, f'changed evidence {path}')
    end = load(HERE / 'run.json')['ending']
    for item, image in zip(end['video_frames'], end['proof'][:2], strict=True):
        video = cv2.VideoCapture(str(root / item['path']))
        try:
            video.set(cv2.CAP_PROP_POS_FRAMES, item['frame'])
            ok, frame = video.read()
        finally:
            video.release()
        ref = cv2.imread(str(root / image))
        require(ok and ref is not None and ref.shape == frame.shape == (900,1600,3), image)
        require(np.abs(frame.astype(np.int16) - ref).mean() < 1, f'mismatch with video {image}')
    last = load(root / 'b09/1035/readings.json')[-1]
    require(last['life'] == 15 and last['enemies'] == [53, 53], 'last HUD')
    print('verified local files', len(info['sha256']), 'key frames', len(end['video_frames']))
    print(pulses(root / 'b09/1027'))


def call(script, *args):
    p = subprocess.run([sys.executable, '-X', 'utf8', str(script), *map(str, args)],
                       cwd=ROOT, capture_output=True, text=True, encoding='utf8')
    if p.returncode:
        raise RuntimeError(f'{script} {args}\n{p.stdout}\n{p.stderr}')
    return p.stdout


def charts():
    docs = sorted(HERE.rglob('*.chart.json'))
    total = 0
    for doc in docs:
        reply = json.loads(call(ROOT / 'scripts/timeline.py', 'check', doc))
        require(reply['ok'] and reply['format'] == 'chart/1', str(doc))
        total += reply['events']
    print('timeline checks', len(docs), 'steps', total)


def validate_escape_change(path, before, after):
    """Only a documented summary correction, verified against the original event."""
    from copy import deepcopy
    revised = deepcopy(before)
    changes = []
    for i, r in enumerate(revised['results']):
        escaped = [ev for ev in r['leaks'] if ev[2] == '易']
        if r['reason'] == 'life' and escaped and r['boss']['remaining'] == 0:
            hp = escaped[0][4]
            require(hp > 0 and escaped[0][-1] == 30, 'unexpected boss escape')
            changes.append((i, hp))
            r['boss']['remaining'] = hp
    require(changes and revised == after, f'other changes to {path}')
    print('historical delta', path, 'boss.remaining 0 -> original leaked HP', changes)
    return len(changes)


def compare(root, jobs=JOBS):
    count = 0
    changed = 0
    for key in jobs:
        before = HERE / key
        after = root / key
        originals = {p.relative_to(before) for p in before.rglob('*')
                     if p.is_file() and p.name != 'seal.json'}
        regenerated = {p.relative_to(after) for p in after.rglob('*') if p.is_file()}
        require(originals and regenerated == originals, f'file set {key}')
        for path in sorted(originals):
            a, b = before / path, after / path
            if path.suffix == '.json':
                stored, current = load(a), load(b)
                if stored != current and key in ('b09', 'b09a') and path.as_posix() == 'static/report.json':
                    validate_escape_change(key + '/static/report.json', stored, current)
                    changed += 1
                else:
                    require(stored == current, f'different result {key}/{path}')
            else:
                require(a.read_text(encoding='utf8') == b.read_text(encoding='utf8'), f'different CSV {key}/{path}')
        count += len(originals)
    print('reproduction', len(jobs), 'jobs', count - changed, 'matching files,',
          changed, 'corrected static reports')


def repeat(root, workers):
    if workers < 1:
        raise ValueError('jobs must be positive')
    root.mkdir(exist_ok=False, parents=True)
    for job, module in JOBS.items():
        args = ['--jobs', workers] if module in ('fortify', 'challenge', 'late') else []
        print('recompute', job, flush=True)
        call(HERE / f'{module}.py', HERE / f'{job}.json', '--out', root / job, *args)
    compare(root)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--charts', action='store_true')
    ap.add_argument('--local', action='store_true', help='verify the optional local captures')
    work = ap.add_mutually_exclusive_group()
    work.add_argument('--repeat', type=Path, help='new output directory')
    work.add_argument('--compare', type=Path, help='existing reproduction output directory')
    ap.add_argument('--jobs', type=int, default=1)
    args = ap.parse_args()
    sources(args.fetch)
    identity()
    sealed()
    if args.local:
        local()
    if args.charts:
        charts()
    if args.repeat:
        repeat(args.repeat.resolve(), args.jobs)
    if args.compare:
        compare(args.compare.resolve())


if __name__ == '__main__':
    main()
