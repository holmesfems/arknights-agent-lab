"""Parse official jp-stage.json and gameplay execution logs (Phase 1)."""
import json
import os

EXP_DIR = "experiments/2026-12-11_cc-bokusen-shokaku"
CC_DIR = "tmp/cc"
OUT_DIR = os.path.join(EXP_DIR, "gemini_review_out")


def dump_stage_info():
    with open(os.path.join(CC_DIR, "jp-stage.json"), encoding="utf-8") as f:
        jp = json.load(f)

    md = jp["mapData"]
    grid = md["map"]
    tiles = md["tiles"]
    H = len(grid)
    W = len(grid[0])

    print(f"=== Map Layout ({W}x{H}) ===")
    # Note: In Arknights mapData, row 0 in grid is top (visual y=0) or bottom (game row=H-1)?
    # Let's check tileKeys and routes to be 100% certain of coordinate convention!
    tile_types = {}
    special_tiles = []
    for r in range(H):
        row_chars = []
        for c in range(W):
            t = tiles[grid[r][c]]
            tk = t["tileKey"]
            tile_types[tk] = tile_types.get(tk, 0) + 1
            # Map row index in Arknights: usually row 0 of mapData["map"] is top of screen,
            # while route coordinates use row = (H - 1 - r) (bottom=0). Let's verify!
            short = {
                "tile_road": ".",
                "tile_wall": "#",
                "tile_start": "S",
                "tile_end": "E",
                "tile_hole": "O",
                "tile_forbidden": "X",
                "tile_telin": "I",
                "tile_telout": "U",
                "tile_floor": "_",
            }.get(tk, "?")
            if short == "?" or tk not in ("tile_road", "tile_wall", "tile_forbidden"):
                special_tiles.append((r, c, H - 1 - r, tk, t.get("buildableType"), t.get("blackboard")))
            row_chars.append(short)
        print(f"  map_row={r} (ak_y={H-1-r}): " + " ".join(row_chars))

    print("\nTile type counts:", tile_types)
    print("Special tiles (map_row, col, ak_y, tileKey, buildable, blackboard):")
    for st in special_tiles:
        print(" ", st)

    # Check predefines (glyphs, tokens, traps, etc.)
    print("\n=== Predefines ===")
    for k, v in (jp.get("predefines") or {}).items():
        if v:
            print(f"  {k}: {len(v)} items")
            for item in v:
                pos = item.get("position")
                key = item.get("key") or item.get("inst", {}).get("characterKey")
                alias = item.get("alias")
                print(f"    key={key} alias={alias} pos={pos} hidden={item.get('hidden')} dir={item.get('direction')}")

    # Check routes start/end
    print("\n=== Sample Routes (first 8) ===")
    for idx, rt in enumerate(jp.get("routes", [])[:8]):
        if not rt:
            continue
        sp = rt.get("startPosition")
        ep = rt.get("endPosition")
        cps = [(cp.get("type"), cp.get("position"), cp.get("time")) for cp in rt.get("checkpoints", [])]
        print(f"  route {idx:2d}: start={sp} end={ep} motion={rt.get('motionMode')} cps={cps}")

    # Parse wave spawns
    print("\n=== Enemy Spawns Timeline (jp-stage.json) ===")
    spawns = []
    t_wave = 0.0
    for wi, w in enumerate(jp.get("waves", [])):
        t_wave += w.get("preDelay", 0.0)
        t_frag = t_wave
        for fi, frag in enumerate(w.get("fragments", [])):
            t_frag += frag.get("preDelay", 0.0)
            for ai, act in enumerate(frag.get("actions", [])):
                if act.get("actionType") == "SPAWN":
                    cnt = act.get("count", 1)
                    iv = act.get("interval", 0.0)
                    base_t = t_frag + act.get("preDelay", 0.0)
                    for k in range(cnt):
                        spawns.append({
                            "t": round(base_t + k * iv, 3),
                            "key": act.get("key"),
                            "route": act.get("routeIndex"),
                            "hidden": act.get("hiddenGroup"),
                        })
    spawns.sort(key=lambda x: (x["t"], x["route"]))
    print(f"Total SPAWN entries: {len(spawns)}")
    for idx, s in enumerate(spawns):
        print(f"  #{idx:2d} t={s['t']:6.2f}s  route={s['route']:2d}  key={s['key']:24s} hidden={s['hidden']}")

    # Save parsed stage reference to gemini_review_out
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "stage_spawns_jp.json"), "w", encoding="utf-8") as f:
        json.dump({"spawns": spawns, "special_tiles": special_tiles}, f, ensure_ascii=False, indent=2)


def dump_logs():
    print("\n=== Film last_run.json structure (D02, E05, E05b) ===")
    for name in ["D02", "E05", "E05b"]:
        p = os.path.join(CC_DIR, "film", name, "last_run.json")
        with open(p, encoding="utf-8") as f:
            lr = json.load(f)
        print(f"\n--- film/{name}/last_run.json ---")
        print("keys:", list(lr.keys()))
        for k, v in lr.items():
            if isinstance(v, list):
                print(f"  {k}: list len={len(v)}")
                if v:
                    print("    first:", str(v[0])[:180])
                    print("    last :", str(v[-1])[:180])
            else:
                print(f"  {k}: {str(v)[:180]}")

    print("\n=== battle_plans vs history (water8, seven23, D02, E05) ===")
    for name in ["water8", "seven23", "D02", "E05"]:
        bp = os.path.join(EXP_DIR, "battle_plans", f"{name}.json")
        if os.path.exists(bp):
            with open(bp, encoding="utf-8") as f:
                d = json.load(f)
            print(f"\nbattle_plans/{name}.json: contract={d.get('contract')} loadout={d.get('loadout')} events={len(d.get('events', []))}")
            for ev in d.get("events", [])[:8]:
                print("  ", ev)
            if len(d.get("events", [])) > 8:
                print(f"   ... ({len(d['events']) - 11} more) ...")
                for ev in d.get("events", [])[-3:]:
                    print("  ", ev)


if __name__ == "__main__":
    dump_stage_info()
    dump_logs()
