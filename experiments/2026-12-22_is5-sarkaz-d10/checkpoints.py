"""Plan one wait for IS5 緊急授業 from a reviewed observation. No device access.

The operator must first confirm that Fremont is gone, the line is defended,
the skill decision has been made, and the battle is paused at double speed.
The counter by itself cannot provide these facts. Never concatenate waits.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


STAGE = "緊急授業"
# Lower bound of the reviewed window, next counter, wall-clock cap in ms.
# The first window starts at the earliest confirmed checkpoint in these runs.
WINDOWS = {"boss": (24, 51, 90_000), "51": (51, 61, 75_000), "61": (61, 70, 65_000)}


def wait_spec(state: dict, *, after: str, expected_life: int, expected_free: int) -> dict:
    """Return one step_ctrl wait_until spec, or reject an unverified interval."""
    if after not in WINDOWS:
        raise ValueError("確認した区間を指定する")
    if state.get("stage") != STAGE or state.get("scene") != "battle_paused":
        raise ValueError("緊急授業の一時停止画面を確認する")
    if state.get("speed") != "2x" or state.get("check"):
        raise ValueError("速度と前の停止理由を確認する")
    enemies = state.get("enemies")
    if not isinstance(enemies, (list, tuple)) or len(enemies) != 2:
        raise ValueError("敵カウンターを確認する")
    killed, total = enemies
    life, free = state.get("life"), state.get("deploy_left")
    if not all(type(v) is int for v in (killed, total, life, free, expected_life, expected_free)):
        raise ValueError("読み取れない数値がある")
    first, target, limit = WINDOWS[after]
    if total != 70 or not first <= killed < target:
        raise ValueError("撃破数と確認区間が一致しない")
    if life < 1 or free < 0 or (life, free) != (expected_life, expected_free):
        raise ValueError("耐久または空き枠の変化を確認する")
    return {
        "op": "wait_until",
        "until": [f"life<{life}", f"deploy_left>{free}", f"killed>={target}"],
        "timeout_ms": limit,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path, help="目視確認した状態のJSONファイル")
    parser.add_argument("--after", choices=WINDOWS, required=True,
                        help="ボス撃破後、撃破51付近、撃破61付近のいずれかを確認済み")
    parser.add_argument("--life", type=int, required=True, help="想定するシールド込みの耐久")
    parser.add_argument("--free", type=int, required=True, help="想定する空き配置枠")
    args = parser.parse_args()
    try:
        state = json.loads(args.state.read_text(encoding="utf-8-sig"))
        if not isinstance(state, dict):
            raise ValueError("状態はJSONオブジェクトで指定する")
        spec = wait_spec(state, after=args.after, expected_life=args.life, expected_free=args.free)
    except (OSError, ValueError) as exc:
        print(f"STOP  {exc}", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(spec, ensure_ascii=False))


if __name__ == "__main__":
    main()
