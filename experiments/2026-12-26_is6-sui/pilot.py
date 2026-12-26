"""Time independent random candidates before choosing the equal comparison budget."""
import argparse
from random import Random
from time import perf_counter

from combat import Combat
from extract import write
from field import Field
from search import Pool


def pilot(n=100, seed=261226):
    start = perf_counter()
    field = Field()
    pool = Pool(field)
    rng = Random(seed)
    start_eval = perf_counter()
    records = []
    unique = set()
    while len(records) < n:
        actions = pool.build(pool.random(rng))
        if actions in unique:
            continue
        unique.add(actions)
        r = Combat(field, actions, detailed=False).run()
        records.append([r["reason"], r["loss"], len(actions)])
    return dict(seed=seed, n=n, distinct=len(unique), prepare_s=start_eval-start, elapsed_s=perf_counter()-start_eval,
                wins=sum(r[0]=="cleared" for r in records), no_leak=sum(r[:2]==["cleared",0] for r in records),
                invalid=sum(r[0]=="invalid" for r in records), options=len(pool.coverage))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output")
    args = p.parse_args()
    metrics = pilot()
    print(metrics)
    if args.output:
        write(args.output, metrics)
