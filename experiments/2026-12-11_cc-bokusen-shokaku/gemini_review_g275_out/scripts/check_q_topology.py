import json
import sys
from pathlib import Path

ROOT = Path(r"g:\Videos\an39_risei2\riseiCalculator\git\arknights-agent-lab")
EXP = ROOT / "experiments" / "2026-12-11_cc-bokusen-shokaku"
sys.path.insert(0, str(EXP / "g275"))
sys.path.insert(0, str(EXP))
sys.path.insert(0, str(ROOT / "tmp" / "cc"))
from battle_stage import TILES, ground_path

print("=== MAP GRID (x=0..9, y=0..5) ===")
for y in range(6):
    row = []
    for x in range(10):
        t = TILES.get((x,y), {})
        tk = t.get("tileKey", "?")
        ht = t.get("heightType", "?")
        pm = t.get("passableMask", "?")
        if tk == "tile_character":
            c = "CH"
        elif tk == "tile_start":
            c = "RD"
        elif tk == "tile_end":
            c = "BL"
        elif ht == "HIGHLAND":
            c = "HI"
        elif tk in ("tile_fence", "tile_fence_bound", "tile_forbidden", "tile_hole"):
            c = "XX"
        else:
            c = ".."
        row.append(f"{c}")
    print(f"y={y}: " + " ".join(f"({x},{y}):{c}" for x, c in enumerate(row)))

goal = (4, -1)
print("\n=== Q PATH WEIGHTS FROM (4,2) AND (4,3) TO (4,-1) ===")
for name, high in [
    ("Case A: only (5,3) Camp & (9,2) Camp & (6,0) Mtn", {(5,3), (9,2), (6,0)}),
    ("Case B: + (3,2) in high (blocked)", {(5,3), (9,2), (6,0), (3,2)}),
    ("Case C: + (3,1) Fortune in high", {(5,3), (9,2), (6,0), (3,1)}),
]:
    print(f"\n--- {name} ---")
    for origin in [(4,2), (4,3)]:
        x, y = origin
        print(f"  Origin {origin}:")
        for order, q in enumerate(((x-1,y), (x+1,y), (x,y+1), (x,y-1))):
            t = TILES.get(q, {})
            if t.get("passableMask") != "ALL" or t.get("heightType") != "LOWLAND" or t.get("tileKey") in ("tile_fence","tile_fence_bound","tile_hole","tile_forbidden"):
                continue
            r = ground_path(q, goal, high)
            w = sum(1000 if v in high else 1 for v in r[1:]) if r else None
            print(f"    order={order} q={q} tile={t.get('tileKey'):14s} weight={w} route={r}")
