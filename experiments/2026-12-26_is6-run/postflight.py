"""Compare matched observations and counterfactuals. Offline, never replay on device.

Inputs from the decision point, later estimates and measured display counts are
kept separate. An unavailable retreat or an uncast manual skill disqualifies a branch.
"""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from stages import HERE, RAW, RUN, load, write, table
from plan import scenarios
from predict import EY, HOS, KAL, RAI, TEX, HZ
from reuse import retreat
from trace_chart import split


def strict(plan, casts, model):
    # No extra button presses after the observed end. Continue the model to see
    # how much time/damage it would still require. Record missing skills.
    model.conf['cast_after'] = {k: [*casts.get(k, []), 10**6] for k in model.units}
    result = model.run(plan, True)
    used = [[a[0], a[2]] for a in result['events'] if a[1] in ('skill', 'ver')]
    expected = sorted((t, k) for k, times in casts.items() for t in times)
    ok = len(used) == len(expected) and all(
        abs(a - b) <= 1 / HZ + 1e-6 and k == name
        for (a, k), (b, name) in zip(used, expected))
    result['skill_match'] = ok
    return result


def summary(r, plan):
    complete = (r['reason'] == 'resolved' and r['used'] == len(plan)
                and not r['pending'] and not r['alive'] and r.get('skill_match', True))
    return dict(complete=complete, reason=r['reason'], sec=r['sec'],
                loss=r['loss'] if complete else None, used=r['used'],
                alive=r['alive'], pending=r['pending'], deaths=r['deaths'])


def opening(doc):
    """Keep the three observed deployments, the withheld skill and the same route."""
    plan, _ = split(doc)
    plan = plan[:3]
    answer = {}
    for job in ['b09live', 'b09r']:
        conf = load(HERE / (job + '.json'))
        conf['seconds'] = 75
        conf['scenarios'] = [v for v in conf['scenarios'] if v['route_draw']['t4'] == 42][:1]
        trial = scenarios(conf, conf['candidates'][0])[0]
        r = strict(plan, {}, trial)
        answer[job] = dict(stop=r['reason'], deaths=r['deaths'],
                           kills=[e[0] for e in r['events'] if e[1] == 'kill'])
    return answer


def decision_time(conf, doc):
    """The final comparison as evaluated before the last retreat.

    The leading plan used rounded estimates and allowed emergency follow-up
    skills. These four options all start at the same observed 38/53 checkpoint.
    """
    prefix = load(HERE / 'b09finish/best.json')['steps']
    last = next(a for a in reversed(doc['steps']) if a['name'] == TEX and a['op'] == 'deploy')
    cases = scenarios(conf, conf['candidates'][0])
    rows = []
    for at in [None, 535, 536, 539]:
        seq = prefix + ([] if at is None else [retreat(514.2), [at, TEX, last['pos'], last['facing']]])
        outcomes = []
        for case in cases:
            case.conf['cast_after'] = {KAL: [569.4], EY: [569.6],
                                       HOS: [569.2], RAI: [495.2, 558.2]}
            r = case.run(seq, True)
            outcomes.append(dict(**summary(r, seq),
                                 hits=[e[5] for e in r['events'] if e[1] == 's3' and e[3] == 4],
                                 skills=[e[:3] for e in r['events'] if e[1] == 'skill']))
        rows.append(dict(return_at=at, outcomes=outcomes))
    return rows


def observed_tail(conf, doc, marks, **change):
    """Start from the empty interval. Use only input confirmed after that point."""
    resume = conf['resume']
    plan, casts = split(doc, resume['now'])
    cases = scenarios({**conf, **change}, conf['candidates'][0])
    rows = []
    for m in cases:
        r = strict(plan, casts, m)
        # This particular interval has no derived bodies and all spawns count.
        # Once an action is invalid we have no forecast for the later samples.
        if r['extra'] or m.m.count != resume['total']:
            raise ValueError('the suffix count requires one HUD entry per enemy')
        times = [e[0] for e in r['events'] if e[1] in ('kill', 'leak')]
        counts = [resume['resolved'] + sum(t <= sec for t in times)
                  if r['sec'] >= sec or r['reason'] == 'resolved' else None for sec in marks]
        rows.append(dict(**summary(r, plan), resolved_counts=counts,
                         skill_match=r['skill_match'], leaks=r['leaks'],
                         kills=[e[:3] for e in r['events'] if e[1] == 'kill'],
                         ledger=[e for e in r['events'] if e[1] in
                                 ('checkpoint', 'spend', 's3', 'reset', 'retreat', 'skill')]))
        if change.get('trace_focus'):
            rows[-1]['focus'] = [e for e in r['events'] if e[1] == 'focus']
    return rows


def pulses(folder):
    """Measure an image effect in the recording. It is not a damage detector."""
    import cv2
    import numpy as np
    with (folder / 'battle.frames.csv').open(encoding='utf8') as f:
        times = [float(a['elapsed_sec']) for a in csv.DictReader(f)]
    video = cv2.VideoCapture(str(folder / 'battle.mp4'))
    scores = []
    try:
        for frame in range(65):
            ok, image = video.read()
            if not ok or image.shape[:2] != (900, 1600):
                raise ValueError('unexpected recording')
            region = image[445:530, 1090:1280]
            scores.append(int(np.all(region > 235, axis=2).sum()))
    finally:
        video.release()
    peaks = [i for i in range(10, 64)
             if scores[i] > 1450 and scores[i] > max(scores[i-1], scores[i+1])]
    periods = [(times[b] - times[a]) * 2 for a, b in zip(peaks, peaks[1:])]
    return dict(battle='b09', segment='1027', speed=2, video_frames=peaks,
                avg_game_sec=round(mean(periods), 4), samples=len(periods))


def report():
    doc = load(HERE / 'b09actual.chart.json')
    conf = load(HERE / 'b09finish.json')
    # Values read on the JP HUD, taken after the original search. They do not
    # determine where the solver deploys or which candidate it selects.
    marks = [(1025, 496.7, 39), (1027, 514, 46), (1030, 531, 48),
             (1034, 535.3, 48), (1035, 546, 53)]
    at = [v[1] for v in marks]
    skill = table('character_table')['char_4195_radian']['talents'][1]
    shares = [next(v['value'] for v in spec['blackboard'] if v['key'] == 'atk')
              for spec in skill['candidates'] if spec['unlockCondition']['phase'] == 'PHASE_2']
    return dict(run_id=RUN, battle_id='b09', checkpoint=conf['resume']['evidence'],
                opening=opening(doc), decision=decision_time(conf, doc), marks=marks,
                recorded=observed_tail(conf, doc, at),
                post_only=[dict(aspd=speed, inspire=ratio,
                                cases=observed_tail(conf, doc, at, summon_aspd=speed, inspire=ratio))
                           for speed in (0, 35) for ratio in [0, *shares] if speed or ratio])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--video', action='store_true', help='also measure a local recording')
    args = ap.parse_args()
    data = report()
    if args.out:
        if args.out.exists():
            raise FileExistsError(args.out)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        write(args.out, data)
    elif json.loads(json.dumps(data)) != load(HERE / 'postflight.json'):
        raise ValueError('nonmatching report')
    print('opening', data['opening'])
    for row in data['decision']:
        print('forecast', row['return_at'], [r['loss'] for r in row['outcomes']])
    for row in data['recorded']:
        print('observed inputs', row['reason'], row['loss'], row['resolved_counts'])
    if args.video:
        print('bright peaks', pulses(RAW.parent / 'b09/1027'))


if __name__ == '__main__':
    main()
