"""Offline sensitivity test from 249 s with the less restrictive DP contract.

Keep the 920 enemy checkpoints for a paired comparison. Only change natural
income after the fork, the observed start DP and the phase of its next tick.
Do not infer a full-run clear probability from these boards.
"""
import argparse
import json
from copy import copy
from multiprocessing import Pool
from pathlib import Path

from own340_sim.loop920_direct import BOARDS, compare_from, report, start
from seven_sim import Recovery


class FasterRecovery(Recovery):
    """Spend two recovery centiseconds per game centisecond."""

    def advance(self, dp, end):
        elapsed = end - self.at
        if elapsed < 0:
            raise ValueError("time reversed")
        if elapsed == 0:
            return dp
        sim = Recovery(0, self.phase)
        dp = sim.advance(dp, 2 * elapsed)
        self.at, self.phase = end, sim.phase
        self.debt_time += sim.debt_time / 2
        return dp

    def next_tick(self, dp):
        return self.at + (super().next_tick(dp) - self.at + 1) // 2


def attempt(job):
    board, dp, seed, phase = job
    origin = copy(start(board))
    origin.rec = FasterRecovery(origin.rec.at, phase)
    row = compare_from(origin, board, dp, seed, True)
    row.update(phase=phase, natural=0.5)
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    parser.add_argument("seed", type=int)
    parser.add_argument("count", type=int, help="trials per board")
    parser.add_argument("--dp", type=int, nargs="+", required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--boards", type=int, nargs="+", default=BOARDS)
    args = parser.parse_args()
    if min(args.dp) < 20 or max(args.dp) > 99:
        parser.error("DP outside the range of the Mantra comparison")
    jobs = [(b, args.dp[(i+j) % len(args.dp)], args.seed + i, (i*219+j*123) % 800)
            for i in range(args.count) for j, b in enumerate(args.boards)]
    path = Path("../../tmp/cc/codex920") / f"direct_lower_{args.label}.jsonl"
    results = []
    with path.open("x", encoding="utf8") as out, Pool(args.workers) as pool:
        for row in pool.imap(attempt, jobs):
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
            results.append(row)
    report(results)
