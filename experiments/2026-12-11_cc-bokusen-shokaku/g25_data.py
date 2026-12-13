"""Goal 2.5 frozen split, asset provenance and paired offline fixtures."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from battle_history import SPECIAL, STONE
from channel import DEPLOY, LEAVE, SKILLS
from seven_stage import CACHE, read

BASE = Path(__file__).resolve().parent
OUT = BASE / "g25_data"
SPLIT = read(OUT / "split.json")


def dump(path, data):
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf8")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inventory():
    import cv2

    paths = sorted([*CACHE.glob("*.mp4"), *CACHE.glob("rec/*.mp4"),
                    *CACHE.glob("film/*/battle.mp4")])
    entries = []
    hashes = defaultdict(list)
    for p in paths:
        rel = p.relative_to(CACHE).as_posix()
        film = rel.startswith("film/")
        key = p.parent.name if film else p.stem
        group = key[:3] if film else ("seven23" if key == "shadow138" else key)
        split = next((k for k in ("development", "validation", "holdout")
                      if group in SPLIT[k]), "excluded")
        if film:
            logs = [p.parent / name for name in
                    ("last_run.json", "plan.json", "battle.frames.csv", "cuts.csv")]
            if group == "E00":
                reason = "no opening deployment"
            elif key == "E05b":
                reason = "merged into E05"
            elif key != group:
                reason = "suffix clip, grouped and censored"
            elif not logs[0].exists():
                reason = "no last_run"
            else:
                reason = "initial clip"
        else:
            logs = [Path(str(p) + ".log")]
            reason = ("historical" if split == "development" else
                      "other contract or plan format" if rel.startswith("rec/") else
                      "no paired film plan/log")
        cap = cv2.VideoCapture(str(p))
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()
        sha = digest(p)
        hashes[sha].append(rel)
        entries.append(dict(path=rel, group=group, split=split, reason=reason,
                            fps=fps, frames=frames, bytes=p.stat().st_size, sha256=sha,
                            sidecars={s.name: digest(s) if s.exists() else None for s in logs}))
    catalog = read(BASE / "gemini_review_out/phase5_unused_data_catalog.json")
    old = {key:len(v) for key,v in catalog.items() if isinstance(v, list)}
    dump(OUT / "inventory.json", dict(split_sha256=digest(OUT / "split.json"),
         gemini_counts=old, duplicates=[v for v in hashes.values() if len(v)>1], files=entries))


TILES = {**STONE, (1155,545):(7,4), (1033,209):(6,0), (945,207):(5,0),
         (747,320):(3,1), (762,246):(3,0), (856,222):(4,0), (1035,451):(6,3)}
FIXED = {**SPECIAL, "reset_center3":SPECIAL["reset_center"],
         "remove172":SPECIAL["remove_right"]}


def action(step, t):
    k, op = step["id"], step["op"]
    base = dict(t=t, op=op)
    if op == "deploy":
        name, x, y, cost = DEPLOY[k]
        return dict(base, name=step.get("lab_name", name), pos=step.get("lab_pos", [x,y]),
                    cost=step.get("lab_cost", cost), facing=step["dir"])
    if op == "skill":
        name, slot = next(v for prefix,v in SKILLS.items() if k.startswith(prefix))
        return dict(base, name=step.get("lab_name", name), slot=step.get("lab_slot",slot))
    if op == "retreat":
        return dict(base, name=LEAVE[k])
    if op in ("device", "withdraw_token"):
        if k in FIXED and FIXED[k][0] != "Drone":
            kind, x, y = FIXED[k]
        else:
            x, y = TILES[step["tx"], step["ty"]]
            if step.get("expect_stone_cooldown"):
                kind = "Stone"
            elif step.get("expect_cost_drop") and step.get("select_first"):
                kind = "Drone"
            else:
                raise ValueError(step)
        return dict(t=t, op="device", pos=[x,y], value=kind,
                    cost={"Knife":20, "Stone":2, "Drone":3}.get(kind,0))
    if op not in ("run","until","wait","pause","sync","gauge"):
        raise ValueError(step)


def extract(folder):
    steps = {s["id"]:s for s in read(folder/"plan.json")["steps"]}
    events, observations = [], []
    records = read(folder/"last_run.json")
    end = None
    for row in records:
        if row.get("error"):
            break
        k, t = row["id"], row["game_t"]
        s = steps[k]
        assert row["op"] == s["op"] and (end is None or t >= end)
        e = action(s, t)
        if e:
            events.append(e)
        if row.get("enemies") and row.get("cost") is not None and row.get("deploy_left") is not None:
            observations.append([t,k,row["enemies"][0],row["cost"],row["deploy_left"]])
        end = t
    # Use the full scheduled loadout, even for runs cut before the first cast.
    planned = [action(s, 0) for s in steps.values() if s["op"] == "skill"]
    loadout = {e["name"]:e["slot"] for e in planned}
    loadout.update({"ウァン":2, "バグパイプ":3})
    return (dict(contract="seven", loadout=loadout, events=events),
            dict(observations=observations, end=end, last_step=row["id"],
                 error=row.get("error"), censored=True, last_observed=observations[-1][0]))


def fixtures(split):
    if split == "holdout":
        from g25_freeze import verify
        verify()
    dest = OUT/split
    dest.mkdir(exist_ok=True)
    actual = {}
    for label in SPLIT[split]:
        folder = CACHE/"film"/label
        if not (folder/"last_run.json").exists():
            if label == "H01":
                continue
            raise FileNotFoundError(folder)
        entry = next(x for x in read(OUT/"inventory.json")["files"]
                     if x["path"] == f"film/{label}/battle.mp4")
        for filename in ("plan.json","last_run.json"):
            if digest(folder/filename) != entry["sidecars"][filename]:
                raise ValueError(f"changed input {label}/{filename}")
        source, actual[label] = extract(folder)
        dump(dest/f"{label}.json", source)
    dump(dest/"observed.json", actual)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inventory","validation","holdout"))
    args = parser.parse_args()
    if args.mode == "inventory":
        inventory()
    else:
        fixtures(args.mode)

