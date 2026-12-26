"""Paired, post-run test of two summon targeting rules on the recorded inputs."""
import argparse
import json
from pathlib import Path
from itertools import zip_longest

from stages import HERE, RUN, load, write
from postflight import observed_tail


def compare_focus(a, b):
    # Once one shot differs the later state is allowed to diverge.
    for left, right in zip_longest(a, b):
        if left is None or right is None or left[:3] != right[:3]:
            raise ValueError('unpaired shots before the first change of target')
        if left[3] != right[3]:
            if sorted(left[-1]) != sorted(right[-1]):
                raise ValueError('different target sets at the first decision')
            return dict(sec=left[0], tower=left[2], time_id=left[3], distance_id=right[3],
                        candidates=left[-1])
    return None


def measure():
    saved = load(HERE/'postflight.json')
    conf = load(HERE/'b09finish.json')
    doc = load(HERE/'b09actual.chart.json')
    marks = [v[1] for v in saved['marks']]
    pairs = []
    for item in saved['post_only']:
        if item['aspd'] != 35:
            continue
        a, b = (observed_tail(conf, doc, marks, summon_aspd=item['aspd'],
                              inspire=item['inspire'], summon_priority=rule,
                              trace_focus=True) for rule in ('time', 'distance'))
        for i, (left, right, old) in enumerate(zip(a, b, item['cases'], strict=True)):
            first = compare_focus(left.pop('focus'), right.pop('focus'))
            if json.loads(json.dumps(left)) != old:
                raise ValueError('baseline changed')

            def row(r):
                keys = ('sec', 'complete', 'reason', 'loss', 'resolved_counts', 'leaks')
                return {k: r[k] for k in keys}

            pairs.append(dict(inspire=item['inspire'], scenario=i, first=first,
                              time=row(left), distance=row(right)))
    return dict(run_id=RUN, battle_id='b09', checkpoint=conf['resume']['evidence'],
                summon_aspd=35, marks=saved['marks'],
                candidate_columns=['id', 'name', 'nominal_seconds', 'walk_tiles'],
                pairs=pairs)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    data = measure()
    if args.out:
        if args.out.exists():
            raise FileExistsError(args.out)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        write(args.out, data)
    elif json.loads(json.dumps(data)) != load(HERE/'priority.json'):
        raise ValueError('nonmatching priority report')
    for pair in data['pairs']:
        print('share', pair['inspire'], 'scenario', pair['scenario'],
              'split', (pair['first'] or {}).get('sec'),
              'loss', [pair[k]['loss'] for k in ('time', 'distance')],
              'counts', [pair[k]['resolved_counts'] for k in ('time', 'distance')])


if __name__ == '__main__':
    main()
