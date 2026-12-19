"""Goal2 audit: edge cases, hand-calculated checks, counterfactuals.
python -X utf8 review_goal2_out/audit_adversarial.py
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from battle import simulate, load, brief, damage  # noqa: E402

res = {}


def b(r):
    x = brief(r)
    x.pop("first_error", None)
    x["first_error"] = r["errors"][0] if r["errors"] else None
    return x


def case(name, plan, **kw):
    try:
        r = simulate(plan, **kw)
        res[name] = b(r)
    except Exception as e:  # simulate should never raise
        res[name] = {"RAISED": repr(e)}
    return res[name]


base = load("water8")
first_deploy = next(e for e in base["events"] if e["op"] == "deploy")

# --- 1. degenerate plans ---------------------------------------------------
case("empty_plan_five", {"events": [], "contract": "five"}, until=165)
case("empty_plan_seven", {"events": [], "contract": "seven"}, until=165)
case("center_only", {"events": [{"t": 0, "op": "device", "pos": [2, 0], "value": "Center"}]}, until=165)
case("unknown_field_observation", dict(base, kills=[1]), until=10)
case("negative_time", {"events": [dict(first_deploy, t=-1)]})
case("unsorted", {"events": [dict(first_deploy, t=5), {"t": 1, "op": "skill", "name": "クロージャ", "slot": 2}]})
case("bad_facing", {"events": [dict(first_deploy, facing="north")]})
case("unknown_operator", {"events": [dict(first_deploy, name="存在しない")]})
case("float_pos", {"events": [dict(first_deploy, pos=[2.0, 3])]})
case("nan_time", {"events": [dict(first_deploy, t=float("nan"))]})
case("bool_seed", dict(base, seed=True), until=5)
case("cheap_cost_claim", {"events": [dict(first_deploy, cost=1)]})
case("dp_insufficient", {"events": [{"t": 0, "op": "deploy", "name": "トラゴーディア", "pos": [3, 0], "facing": "down"}]})
case("double_deploy_same_tile", {"events": [dict(first_deploy, t=0), dict(first_deploy, t=0, name="イネス")]})
case("skill_without_sp", {"events": [dict(first_deploy, t=0), {"t": 0.1, "op": "skill", "name": "クロージャ", "slot": 2}]})
case("wrong_slot", {"events": [dict(first_deploy, t=0), {"t": 30, "op": "skill", "name": "クロージャ", "slot": 1}]})
case("retreat_absent", {"events": [{"t": 0, "op": "retreat", "name": "イネス"}]})
case("immediate_retreat_redeploy", {"events": [dict(first_deploy, t=0), {"t": 0.1, "op": "retreat", "name": "クロージャ"},
                                               dict(first_deploy, t=0.2)]})
case("until_huge", {"events": []}, until=3600)
case("until_over", {"events": []}, until=3601)
case("hz_invalid", {"events": []}, hz=7)

# --- 2. hand checks of damage formula -------------------------------------
res["damage_hand"] = {
    "phys_1000_vs_def_300": [damage(1000, "physical", 300), 700],
    "phys_min_5pct": [damage(1000, "physical", 5000), 50],
    "arts_1000_res_30": [damage(1000, "arts", 0, 30), 700],
    "arts_res_100_min": [damage(1000, "arts", 0, 100), 50],
    "true_ignores": [damage(1000, "true", 9999, 99), 1000],
}

# --- 3. no attacker vs full: kill count must be 0 when nobody attacks ------
p = {"events": [{"t": 0, "op": "device", "pos": [2, 0], "value": "Center"}]}
r = simulate(p, until=165, diagnostic=True)
res["no_attacker_diag"] = {"kills": r["metrics"]["kills"] if r["metrics"] else None,
                           "leaks": len(r["metrics"]["leaks"]) if r["metrics"] else None,
                           "status": r["status"]}

# --- 4. strict mode stops at leak / life=1 --------------------------------
res["strict_empty_defeat_time"] = simulate({"events": []}, until=165)["metrics"]

# --- 5. center counterfactual robustness (D02 without ResetCenter) ---------
def ines_alive(p, t=99.7, hz=10, model=None):
    q = copy.deepcopy(p)
    if model:
        q["model"] = {**q.get("model", {}), **model}
    q["events"] = [a for a in q["events"] if a["t"] <= 117.8]
    r = simulate(q, until=117.8, samples=[t], hz=hz, diagnostic=True)
    f = next(f for f in r["frames"] if abs(f["t"] - t) < 1e-6)
    return "イネス" in f["units"], f["kills"]


d02 = load("D02"); e05 = load("E05")
d02_noreset = dict(d02, events=[a for a in d02["events"] if a.get("value") != "ResetCenter"])
cf = {}
for hz in (5, 10, 15, 30, 60):
    cf[f"hz{hz}"] = {"D02": ines_alive(d02, hz=hz), "D02_noreset": ines_alive(d02_noreset, hz=hz),
                     "E05": ines_alive(e05, hz=hz)}
for k, v in {"delay0.3": {"delay": 0.3}, "delay0.7": {"delay": 0.7}, "windup0.5": {"windup": 0.5},
             "windup0.9": {"windup": 0.9}, "block_r0.5": {"block_radius": 0.5}, "paired0.2": {"paired_slow": 0.2},
             "cage1": {"cage_limit": 1}, "reach0": {"reach": 0.0}}.items():
    cf[k] = {"D02": ines_alive(d02, model=v), "D02_noreset": ines_alive(d02_noreset, model=v),
             "E05": ines_alive(e05, model=v)}
res["center_counterfactual_ines_alive_at_99_7"] = cf

# --- 6. Retreat events of center in D02 ------------------------------------
res["D02_center_events"] = [a for a in d02["events"] if a["op"] == "device" and "Center" in a["value"]]
res["E05_center_events"] = [a for a in e05["events"] if a["op"] == "device" and "Center" in a["value"]]

(HERE / "audit_adversarial.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf8")
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
