"""Record an isolated MuMu attempt and keep the exact plan and a time index."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

import cv2
from finish_watch import is_deep, record_finish

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from cv_files import write_image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--profile", type=Path, default=ROOT / "knowledge/profiles/mumu-cn.json",
                        help="MuMu profile JSON for recording, replay and finish detection")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--lead", type=float, default=2)
    parser.add_argument("--record-finish", action="store_true",
                        help="keep recording a potential clear through the manual handoff")
    args, rest = parser.parse_known_args()
    profile = args.profile.resolve()
    if not profile.is_file():
        parser.error(f"profile not found: {profile}")
    if not args.name.replace("-", "").isalnum():
        parser.error("use a unique alphanumeric run name")
    plan = args.plan.read_bytes()
    json.loads(plan.decode("utf-8-sig"))
    out = ROOT / "tmp/cc/film" / args.name
    out.mkdir(exist_ok=False, parents=True)
    (out / "plan.json").write_bytes(plan)
    (out / "arguments.json").write_text(json.dumps(rest))
    stop = out / "stop"
    movie = out / "battle.mp4"
    deep = False
    py = [sys.executable, "-X", "utf8"]
    with (out / "record.log").open("w", encoding="utf8") as log:
        t0 = time.perf_counter()
        rec = subprocess.Popen(
            [
                *py,
                ROOT / "scripts/ak_recorder.py",
                "record",
                "--profile",
                profile,
                "--out",
                movie,
                "--fps",
                str(args.fps),
                "--stop-file",
                stop,
                "--max-duration",
                "1800",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            while (
                not movie.exists()
                and rec.poll() is None
                and time.perf_counter() - t0 < 15
            ):
                time.sleep(0.1)
            time.sleep(args.lead)
            if not movie.exists() or rec.poll() is not None:
                raise RuntimeError("capture did not start")
            with (
                (out / "play.log").open("w", encoding="utf8") as raw,
                (out / "index.jsonl").open("w", encoding="utf8") as index,
            ):
                with subprocess.Popen(
                    [*py, HERE / "play.py", out / "plan.json", "--out", out, "--profile", profile, *rest],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    encoding="utf8",
                    errors="replace",
                ) as player:
                    for line in player.stdout:
                        raw.write(line)
                        try:
                            row = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(row, dict) or "id" not in row:
                            continue
                        deep = deep or is_deep(row)
                        row["wall_s"] = round(time.perf_counter() - t0, 3)
                        print(
                            json.dumps(row, ensure_ascii=False), file=index, flush=True
                        )
                        print(
                            row["id"],
                            row.get("game_t"),
                            row.get("enemies"),
                            row.get("cost"),
                            row.get("error", ""),
                            flush=True,
                        )
            if args.record_finish and deep:
                record_finish(out, rec, t0, profile=profile)
            else:
                time.sleep(2)
        finally:
            stop.touch()
            rec.wait(timeout=45)
    cap = cv2.VideoCapture(str(movie))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, n - 2))
    ok, last = cap.read()
    cap.release()
    if rec.returncode or not ok:
        raise RuntimeError("check record.log")
    write_image(out / "end.jpg", cv2.resize(last, (800, 450)))
    print("recorded", n, "frames", movie)
    return player.returncode


if __name__ == "__main__":
    raise SystemExit(main())
