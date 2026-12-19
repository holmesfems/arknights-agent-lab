"""Inspect jp-stage.json contract runes, sim_events_extracted.json summary, and battle_stage.py wall logic."""
import json
import os

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"


def main():
    # 1. Print sim_events_extracted.json cleanly
    with open(os.path.join(EXP_DIR, "gemini_review_out", "phase4", "sim_events_extracted.json"), encoding="utf-8") as f:
        d = json.load(f)
    for tr, v in d.items():
        print(f"\n=== SIM {tr} ===")
        print(f"  kills ({len(v['kills'])}):")
        for k in v["kills"]:
            print(f"    t={k['t']:6.2f} id={k['id']:2d} {k['name']:14s} by={k.get('by') or k.get('source')}")
        print("  deaths:")
        for dt in v["deaths"]:
            print("   ", dt)
        print("  leaks:")
        for lk in v["leaks"]:
            print("   ", lk)

    # 2. Check jp-stage.json runes & enemy overrides
    with open("tmp/cc/jp-stage.json", encoding="utf-8") as f:
        jp = json.load(f)
    print("\n=== jp-stage.json enemyDbRefs overwrittenData ===")
    for e in jp.get("enemyDbRefs", []):
        od = e.get("overwrittenData")
        if od:
            non_null = {k: v for k, v in od.items() if isinstance(v, dict) and v.get("m_defined")}
            if not non_null and "attributes" in od:
                non_null = {k: v for k, v in od["attributes"].items() if isinstance(v, dict) and v.get("m_defined")}
            print(f"  {e['id']}: {non_null}")
    print("\n=== jp-stage.json runes (key & blackboard) ===")
    for rn in jp.get("runes", []) or []:
        print("  rune:", rn.get("key"), rn.get("blackboard"))

    # 3. Check what runes / contracts are enabled in lab_routes.py RULES
    with open(os.path.join(EXP_DIR, "lab_routes.py"), encoding="utf-8") as f:
        txt = f.read()
    print("\n=== lab_routes.py RULES excerpt ===")
    idx = txt.find("RULES")
    if idx >= 0:
        print(txt[idx : idx + 2200])

    # 4. Check battle_stage.py for 'wall' / 'Highland' / '抜山' handling
    with open(os.path.join(EXP_DIR, "battle_stage.py"), encoding="utf-8") as f:
        lines = f.readlines()
    print("\n=== battle_stage.py wall/Highland/抜山 mentions ===")
    for ln_i, ln in enumerate(lines, 1):
        if any(w in ln for w in ("wall", "Highland", "抜山", "destroy", "break")):
            print(f"  L{ln_i:3d}: {ln.rstrip()}")


if __name__ == "__main__":
    main()
