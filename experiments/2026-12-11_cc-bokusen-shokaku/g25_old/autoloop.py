"""Replay run.json again and again until it clears.

A run that stops with "unlucky" (a known bad branch, see abort_below_enemies in play.py) is
retried at once from inside the battle (--retry). Any other stop ends the loop, so a person can
look at it. The first attempt uses --start (squad screen) or --retry, as given.

    python autoloop.py --first start|retry --max 10 --out tmp/cc/loop
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def restart_from_contract() -> None:
    import time
    cc = [sys.executable, str(HERE / "cc.py")]
    for (x, y), wait in [((800, 450), 4), ((1430, 840), 3), ((1375, 290), 3), ((410, 500), 3), ((1140, 750), 3)]:
        subprocess.run(cc + ["tap", str(x), str(y)], capture_output=True)
        time.sleep(wait)
    subprocess.run(cc + ["shot", "autoloop_squad"], capture_output=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--restart-after-defeat", action="store_true")
    ap.add_argument("--first", choices=("start", "retry"), default="retry")
    ap.add_argument("--max", type=int, default=10)
    ap.add_argument("--out", default="tmp/cc/loop")
    a = ap.parse_args()
    mode = a.first
    for i in range(1, a.max + 1):
        out = Path(f"{a.out}{i:02d}")
        cmd = [sys.executable, str(HERE / "run.py"), str(HERE / "run.json"), f"--{mode}", "--out", str(out)]
        log = Path(f"{out}.log")
        with log.open("w", encoding="utf-8") as f:
            code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
        halt = next((l for l in log.read_text(encoding="utf-8", errors="replace").splitlines()
                     if l.startswith("HALT")), None)
        print(json.dumps({"attempt": i, "code": code, "halt": halt}, ensure_ascii=False), flush=True)
        if code == 0 and halt is None:
            print("CLEARED or plan finished", flush=True)
            return 0
        if halt and "unlucky" in halt:
            mode = "retry"
            continue
        if halt and "battle exited" in halt and a.restart_after_defeat:
            # Defeat with defense line 1 goes back to the contract screen. Set the support again
            # (仙人's Closure, 2nd in the list, S2 already chosen) and start from the squad screen.
            restart_from_contract()
            mode = "start"
            continue
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
