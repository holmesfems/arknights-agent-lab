"""Offline diagnostic. Compare the approach of the last pack to the observed map."""
import argparse
import csv
import json
from pathlib import Path
from itertools import takewhile

from audit_run import digest
from stages import HERE, RAW, RUN, load, write
from routes import HZ
from plan import scenarios
from predict import TEX
from trace_chart import split
from postflight import strict, summary


def frames(data):
    """Check local evidence and 2x clock estimates, not the visual classification."""
    root = RAW.parent
    for key, sha in data['sha256'].items():
        if digest(root/key) != sha:
            raise ValueError('recording changed: ' + key)
    for sample in data['samples']:
        folder = root/'b09'/str(sample['segment'])
        readings = load(folder/'readings.json')
        with (folder/'battle.frames.csv').open(encoding='utf8') as f:
            capture = list(csv.DictReader(f))[sample['frame']]
        running = readings[1]
        if running['speed'] != '2x' or running['scene'] != 'battle_running':
            raise ValueError('clock assumption failed')
        dt = float(capture['elapsed_sec']) - running['wall']
        elapsed = max(0, min(readings[-1]['game'], running['game'] + 2*dt))
        if round(sample['game_start'] + elapsed, 1) != sample['game_sec']:
            raise ValueError('frame mapping changed')


def run():
    obs = load(HERE/'approach.json')
    if obs['run_id'] != RUN or obs['battle_id'] != 'b09':
        raise ValueError('different recording')
    conf = load(HERE/'b09finish.json')
    conf.update(summon_aspd=35, samples=[v['game_sec'] for v in obs['samples']])
    plan, casts = split(load(HERE/'b09actual.chart.json'), conf['resume']['now'])
    final_number = conf['resume']['tex_deployments'] + sum(
        name == TEX and face != 'retreat' for _, name, _, face in plan)
    sid = conf['candidates'][0]
    base = scenarios(conf, sid)[0]
    items = base.m.waves[-1][0]
    group = items[-1][1:]
    n = len(list(takewhile(lambda a: a[1:] == group, reversed(items))))
    numbers = set(range(base.m.count-n, base.m.count))
    rows = {}
    for kind, patch in [('nominal', {}), ('carry_all', dict(carry_walk=True)),
                        ('carry_last', dict(carry_walk=True)), ('distance', dict(summon_priority='distance')),
                        ('no_slow', dict(allow_slow=False))]:
        model = scenarios({**conf, **patch}, sid)[0]
        if kind == 'carry_last':
            model.tracks = {**base.tracks, group: model.tracks[group]}
        r = strict(plan, casts, model)
        if r['extra']:
            raise ValueError('cannot use spawn order for a derived pack')
        observed = []
        for evt in r['events']:
            if evt[1] == 'sample':
                points = [p for k, p, _ in evt[2] if k in numbers]
                observed.append(dict(sec=evt[0], tiles=points))
        valid = summary(r,plan)
        if valid['complete'] and len(observed) != len(conf['samples']):
            raise ValueError('incomplete samples')
        final = [v for v in r['events'] if v[1] == 's3' and v[3] == final_number]
        rows[kind] = dict(**valid, positions=observed, first_hit=final[0][5] if final else None,
                          rearmed=len(final) > 1 if final else None,
                          first_kill=next((v for v in r['events'] if v[1]=='kill'), None))
    return dict(run_id=RUN, battle_id='b09', route=group[1], enemy=base.es[group[0]].name,
                group_size=n, measurements=obs['samples'], comparisons=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--video', action='store_true')
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    result = run()
    if args.video:
        frames(load(HERE/'approach.json'))
    if args.out:
        if args.out.exists():
            raise FileExistsError(args.out)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        write(args.out,result)
    elif json.loads(json.dumps(result)) != load(HERE/'intercept.json'):
        raise ValueError('route comparison changed')
    for name, item in result['comparisons'].items():
        print(name, item['reason'], item['first_hit'], item['loss'], item['deaths'])


if __name__ == '__main__':
    main()
