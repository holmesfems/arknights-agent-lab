"""Rebuild the development-only mechanism trace and generated report appendix."""
import json
from pathlib import Path

from battle import MODEL, TRAG, load, simulate
from battle_history import checkpoints
from battle_stage import DEFAULTS, FISH

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "g25_results"
SPECS = {
    "default": {},
    "no_target_tokens": {"model": {"coin_decoys": False}},
    "instant": {"model": {"coin_projectile": 0}},
    "one_target": {"model": {"coin_targets": 1}},
    "one_hit": {"stage": {"wall_hits": 1}},
    "mid_edge": {"stage": {"finish_step": False}},
    "no_seal": {"stage": {"cage_seals": False}},
    "no_hit": {"stage": {"wall_hits": 0}},
    "vacancy_off": {"stage": {"fish_contention": "reserve"}},
    "surface": {"stage": {"swim_rule": "surface"}},
    "reroute_toggle": {"stage": {"local_repath": not DEFAULTS["local_repath"]}},
}
TRIALS = {"water8": 156.72, "D02": 169.37, "seven23": 157.42}


def trace(label, options, observations):
    data = checkpoints(observations[label])
    stop = TRIALS[label]
    samples = set(data) | {stop, 155, 165.13, 156.32}
    r = simulate(dict(load(label), **options), 180, True, samples, hz=10)
    frames = {f["t"]: f for f in r["frames"]}
    late = [t for t in data if t >= 140]
    fish = {t: {i: e for i, e in frames[t]["enemies"].items() if e["name"] == FISH}
            for t in (156.32, 165.13, stop)}
    log = r["log"]
    return {
        "first_error": next(iter(r["errors"]), None),
        "first_invasion": r["metrics"]["cause"],
        "walls": [e for e in r["stage_events"] if e["op"].startswith("wall")],
        "combat": [e for e in log if e["event"] in ("coin", "coin_miss", "aim", "unblock")
                   or e["event"] in ("retreat", "death", "block") and e["t"] >= 115],
        "fish_events": [e for e in r["stage_events"] if e["op"] in
                        ("dive", "swim", "swim_wait", "surface") and e["t"] >= 100],
        "fish_snapshots": fish,
        "late_slots": [sum(frames[t]["slots"] == data[t][2] for t in late), len(late)],
        "dp_final_error": frames[max(data)]["dp"] - data[max(data)][1],
        "alive_at_stop": TRAG in frames[stop]["units"],
        "predicted_kills_at_stop": frames[stop]["kills"],
        "stop": stop,
    }


def main():
    observations = json.loads((ROOT / "battle_plans/observed.json").read_text(encoding="utf8"))
    runs = {k: {trial: trace(trial, spec, observations) for trial in TRIALS}
            for k, spec in SPECS.items()}
    OUT.mkdir(exist_ok=True)
    payload = dict(model=MODEL, stage=DEFAULTS, diagnostic=True, hz=10, variants=SPECS, runs=runs)
    (OUT / "mechanisms.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                         encoding="utf8")
    rows = ["# 山・銅貨・潜行の開発用対照実験", "",
            "g25_mech_trace.py の生成物。10 Hz 診断、打切り180秒。予測には不成立操作後・敗北後の仮想値も含む。",
            "DP差は最終ログ時点の予測−観測。枠は140秒以降の一致数/観測数。生存と撃破はwater8 156.72秒、D02 169.37秒、seven23 157.42秒の予測。",
            "銅貨欄は同時複数対象を含む発射時刻と宛先。命中可否と個体別魚HP・潜行履歴は [JSON](mechanisms.json) 参照。", "",
            "|仮説|試行|最初の操作エラー|山(6,0)被弾|銅貨（停止まで）|枠|DP差|トラゴ生存|撃破|初侵入・ID|",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for k, trials in runs.items():
        for name, q in trials.items():
            err = q["first_error"]
            hit = [str(e["t"]) for e in q["walls"] if e["op"] == "wall_hit"
                   and tuple(e["pos"]) == (6, 0)]
            coin = [f"{e['t']} {e['target']}" for e in q["combat"]
                    if e["event"] == "coin" and e["t"] <= q["stop"]]
            leak = q["first_invasion"]
            fields = [k, name, err["t"] if err else "なし", " / ".join(hit) or "なし",
                      " / ".join(coin) or "なし", "%s/%s" % tuple(q["late_slots"]),
                      q["dp_final_error"], "○" if q["alive_at_stop"] else "×",
                      q["predicted_kills_at_stop"],
                      f"{leak['t']} {leak['name']} #{leak['id']}" if leak else "打切り"]
            rows.append("|" + "|".join(map(str, fields)) + "|")
    (OUT / "mechanisms.md").write_text("\n".join(rows) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
