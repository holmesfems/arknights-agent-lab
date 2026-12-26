"""Export observed operations, keeping their estimates separate from forecast ticks.

This is a log conversion only. It never connects to the emulator. Input column 0
is the screenshot after acceptance, not an instruction to touch the screen.
"""
import argparse
from collections import Counter
from pathlib import Path

from plan import chart, scenarios
from reuse import Rotation, TEX
from stages import HERE, RUN, load, write
from routes import HZ


def export(trace):
    conf = load(HERE / trace['squad_source'])
    if (trace['run_id'] != RUN or conf['run_id'] != RUN or
            trace['stage_id'] not in conf['candidates'] or trace['alt'] != conf['alt']):
        raise ValueError('inconsistent identity')
    trial = scenarios(conf, trace['stage_id'])[0]
    changes = []
    last_time, last_image = -1, -1
    active = {}
    for image, at, name, op, *args in trace['events']:
        if image <= last_image or at < last_time:
            raise ValueError('non-monotone evidence')
        last_time, last_image = at, image
        if op == 'deploy':
            pos, facing = args
            if (tuple(pos), facing) not in trial.options[name]:
                raise ValueError(f'unknown placement at #{image}')
            changes.append([at, name, pos, facing])
            active[name] = pos
        elif op == 'retreat':
            if name not in active or args != [active.pop(name)]:
                raise ValueError(f'wrong occupant at #{image}')
            changes.append([at, name, args[0], 'retreat'])
        elif op != 'skill' or args or name not in active:
            raise ValueError(f'unknown action at #{image}')

    doc = chart(trial, changes, trace['battle_id'])
    # Preserve acceptance order even for two operations within one clock tick.
    steps = iter(doc['steps'])
    doc['steps'] = []
    for image, at, name, op, *_ in trace['events']:
        if op == 'skill':
            item = dict(op=op, name=name, at=at, when=[f'ready({name})'])
        else:
            item = next(steps)
            del item['by']
        item['id'] = f'obs{image}'
        doc['steps'].append(item)
    doc['note'] = (RUN + '/' + trace['battle_id'] +
                   ' 実機の成立順。atは概算ゲーム秒。途中の退場・観測による判断を含むため、観測と照合する資料。')
    check_costs(doc, trace, trial)
    return doc


def check_costs(doc, trace, trial):
    ledger = Rotation(trial.units[TEX], trial.conf['rotation'])
    receipts = {f"obs{r['evidence']}": r for r in trace['texas']}
    for step in doc['steps']:
        if step['name'] != TEX:
            continue
        receipt = receipts.pop(step['id'])
        tick = round(step['at'] * HZ)
        if step['op'] == 'deploy':
            cost = ledger.deploy(tick)
            before, after = receipt['dp']
            if (step['when'] != [f'dp>={cost}'] or
                    receipt['cost'] != cost or before - after != cost):
                raise ValueError('inconsistent price')
        else:
            refund = ledger.release(tick)
            if ledger.price() != receipt['next'] or ledger.ready - tick != receipt['cooldown'] * HZ:
                raise ValueError('inconsistent redeploy timing or next price')
            if receipt['refund'] is not None:
                before, after = receipt['dp']
                if receipt['refund'] != refund or after - before != refund:
                    raise ValueError('inconsistent visible refund')
    if receipts:
        raise ValueError('unmatched receipts')


def split(doc, after=0):
    """Decode grid actions and separate manual skill input from auto activation."""
    plan, casts = [], {}
    for step in doc['steps']:
        if step['at'] < after:
            continue
        at, name = step['at'], step['name']
        if step['op'] == 'skill':
            casts.setdefault(name, []).append(at)
        elif step['op'] in ('deploy', 'retreat'):
            plan.append([at, name, step.get('pos'), step.get('facing', 'retreat')])
        else:
            raise ValueError(step)
    return plan, casts


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    doc = export(load(HERE / 'trace.json'))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        if args.out.exists():
            raise FileExistsError(args.out)
        write(args.out, doc)
    elif doc != load(HERE / 'b09actual.chart.json'):
        raise ValueError('stored chart is out of date')
    print(doc['stage'], len(doc['steps']), dict(Counter(step['op'] for step in doc['steps'])))


if __name__ == '__main__':
    main()
