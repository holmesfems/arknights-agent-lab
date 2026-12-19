"""Inspect official game data: tmp/cc/jp-stage.json and tmp/cc/panel.json (no simulator code!)."""
import json

stage = json.load(open("tmp/cc/jp-stage.json", encoding="utf-8"))
print("=== ENEMY DB REFS ===")
for ref in stage.get("enemyDbRefs", []):
    ov = ref.get("overwrittenData")
    if ov:
        attrs = {k: v["m_value"] for k, v in (ov.get("attributes") or {}).items() if isinstance(v, dict) and v.get("m_defined")}
        tb = ov.get("talentBlackboard")
        print(f"  {ref['id']} lvl={ref['level']} attrs={attrs} tb={tb}")
    else:
        print(f"  {ref['id']} lvl={ref['level']}")

print("\n=== PREDEFINES / CHARACTERS / TOKENS / RUNES IN jp-stage.json ===")
for k in ("predefines", "runes", "options", "extraInfo"):
    if k in stage and stage[k]:
        s = json.dumps(stage[k], ensure_ascii=False)
        print(f"  {k}: {s[:600]}")

print("\n=== ALL ROUTES TOUCHING col=10 (x=9) ===")
for rid, rt in enumerate(stage["routes"]):
    if not rt:
        continue
    pts = [(rt["startPosition"]["col"], rt["startPosition"]["row"])]
    pts += [(cp["position"]["col"], cp["position"]["row"]) for cp in rt["checkpoints"] if cp["type"] in ("MOVE", "APPEAR_AT_POS")]
    pts.append((rt["endPosition"]["col"], rt["endPosition"]["row"]))
    if any(c == 10 for c, r in pts):
        sp = rt["startPosition"]
        cps = " -> ".join(
            f"{cp['type'][:4]}({cp['position']['col']},{cp['position']['row']},{cp['time']})"
            for cp in rt["checkpoints"][:8]
        )
        print(f"  Route {rid:2d} ({rt['motionMode']:4s}): start=({sp['col']},{sp['row']}) [x={sp['col']-1},y={6-sp['row']}] -> {cps}")

print("\n=== PANEL.JSON (870 CONTRACTS) ===")
panel = json.load(open("tmp/cc/panel.json", encoding="utf-8"))
print("panel keys:", list(panel.keys()) if isinstance(panel, dict) else type(panel))
if isinstance(panel, dict):
    for k, v in panel.items():
        s = json.dumps(v, ensure_ascii=False)
        print(f"  [{k}]: len={len(s)} preview={s[:250]}")
