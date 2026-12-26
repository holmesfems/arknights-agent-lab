"""Reduce the pinned Japanese raw tables to a portable, screen-conditioned fixture.

Offline by default. --fetch reads only the named public JSON blobs. No device access.
"""
from __future__ import annotations

import argparse
from hashlib import sha1
import json
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REV = "40b8daff438a09f3b560b807a8b1c69f16545fda"
BASE = f"https://raw.githubusercontent.com/ArknightsAssets/ArknightsGamedata/{REV}/jp/gamedata/"
TABLES = ("excel/roguelike_topic_table", "excel/character_table", "excel/range_table",
          "excel/skill_table", "excel/enemy_handbook_table", "levels/enemydata/enemy_database")


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                          encoding="utf-8", newline="\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def values(board):
    return {a["key"]: a["valueStr"] or a["value"] for a in board or ()}


def pos(obj):
    return [obj["col"], obj["row"]]


def tile(z, obj):
    """Route/predefine y is bottom-up. The map array and chart y are top-down."""
    return [obj["col"], len(z["mapData"]["map"]) - 1 - obj["row"]]


def enemy_stats(ref, db, handbook):
    key = ref["id"]
    require(ref["useDb"], "non-DB enemy")
    base = {}
    for row in db[key]:
        if row["level"] <= ref["level"]:
            data = row["enemyData"]
            for k, v in {**data, **(data.get("attributes") or {})}.items():
                if isinstance(v, dict) and v.get("m_defined"):
                    base[k] = v["m_value"]
    overwrite = ref.get("overwrittenData") or {}
    patch = {k: v["m_value"] for k, v in {**overwrite, **(overwrite.get("attributes") or {})}.items()
             if isinstance(v, dict) and v.get("m_defined")}
    base.update(patch)
    require(base["applyWay"] == "MELEE" and base["motion"] == "WALK", key)
    return dict(name=base["name"], code=handbook[key]["enemyIndex"], level=ref["level"],
                hp=base["maxHp"], atk=base["atk"], armor=base["def"], res=base["magicResistance"],
                speed=base["moveSpeed"], interval=base["baseAttackTime"], aspd=base["attackSpeed"],
                loss=base["lifePointReduce"], override=patch)


def read_operators(info, chars, ranges, skills):
    result = {}
    for key, row in info["operator"].items():
        image, level, slot, rank, cost, hp, atk, armor, res, blocks, potential = row
        c = chars[key]
        phase = info["all_phase"]
        stats = c["phases"][phase]
        require(level == stats["maxLevel"], "needs level interpolation")
        data = stats["attributesKeyFrames"][-1]["data"]
        require(data["blockCnt"] == blocks, "block count mismatch")
        kind = {"MEDIC": "heal", "CASTER": "arts"}.get(c["profession"], "physical")
        talent = {}
        if c["talents"]:
            candidates = [x for x in c["talents"][0]["candidates"]
                          if x["unlockCondition"]["phase"] == f"PHASE_{phase}"
                          and x["unlockCondition"]["level"] <= level
                          and x["requiredPotentialRank"] <= (potential or 1) - 1]
            talent = values(candidates[-1]["blackboard"])
        skill = {}
        if slot:
            sid = c["skills"][slot - 1]["skillId"]
            s = skills[sid]["levels"][rank-1]
            sp = s["spData"]
            require(sp["spType"] == "INCREASE_WITH_TIME", "SP type")
            skill = dict(id=sid, slot=slot, name=s["name"], start=sp["initSp"], need=sp["spCost"],
                         charges=sp["maxChargeTime"], duration=s["duration"],
                         params=values(s["blackboard"]), mode=s["skillType"])
            if s["rangeId"]:
                skill["range"] = [pos(t) for t in ranges[s["rangeId"]]["grids"]]
        result[c["name"]] = dict(id=key, level=level, image=image, cost=cost, hp=hp, atk=atk,
                                 armor=armor, res=res, block=blocks, position=c["position"],
                                 interval=data["baseAttackTime"], kind=kind, talent=talent, skill=skill,
                                 respawn=data["respawnTime"] + sum(
                                     x["value"] for p in list(c["potentialRanks"])[:(potential or 1)-1]
                                     for x in ((p.get("buff") or {}).get("attributes") or {}).get("attributeModifiers", [])
                                     if x["attributeType"] == "RESPAWN_TIME"),
                                 range=[pos(t) for t in ranges[stats["rangeId"]]["grids"]])
    return result


def map_info(z, selection, chars):
    m = z["mapData"]
    tiles = [[m["tiles"][n] for n in row] for row in m["map"]]
    def find(tile_key):
        return [[x, y] for y, row in enumerate(tiles) for x, v in enumerate(row) if v["tileKey"] == tile_key]
    def symbol(v):
        if v["tileKey"] == "tile_hole":
            return "O"
        if v["buildableType"] == "RANGED":
            return "H"
        if v["buildableType"] == "MELEE":
            return "G"
        return "." if v["passableMask"] == "ALL" else "#"
    grid = ["".join(map(symbol, row)) for row in tiles]
    fences = []
    statue = None
    boxes = []
    for obj in z["predefines"]["tokenInsts"]:
        key = obj["inst"]["characterKey"]
        c = chars[key]
        s = c["phases"][0]["attributesKeyFrames"][0]
        require(s["level"] == obj["inst"]["level"], key)
        a = s["data"]
        trap = dict(id=key, hp=a["maxHp"], armor=a["def"], res=a["magicResistance"], block=a["blockCnt"])
        if a["blockCnt"] and not obj["hidden"]:
            fences.append(dict(trap, pos=tile(z, obj["position"])))
        elif key == "trap_222_rgdysm":
            buff = values(c["talents"][0]["candidates"][0]["blackboard"])
            summon = values(obj["overrideSkillBlackboard"])
            statue = dict(trap, pos=selection["statue"], aura=buff, interval=summon["talent@interval"],
                          summon=summon["enemy_key"])
        elif key == selection["box_guess"] and not boxes:
            boxes = [dict(trap, pos=p) for p in selection["boxes"]]
    require(statue and len(boxes) == len(selection["boxes"]), "unidentified object")
    for item in [statue, *boxes]:
        allowed = next(values(r["blackboard"])["tile"].split("|") for r in z["runes"]
                       if values(r["blackboard"]).get("token_key") == item["id"])
        x, y = item["pos"]
        require(tiles[y][x]["tileKey"] in allowed, "random object outside legal tiles")
    return dict(grid=grid, starts=find("tile_start"), goals=find("tile_end"), fences=fences,
                statue=statue, boxes=boxes)


def read_waves(z, selection):
    groups = set(selection["active_extra_groups"])
    groups.update(values(r["blackboard"])["key"] for r in z["runes"]
                  if r["difficultyMask"] in ("NORMAL", "ALL") and r["key"] == "level_hidden_group_enable")
    choices = selection["packs"]
    packs, used, routes, waves = set(), {}, {}, []
    for i, w in enumerate(z["waves"]):
        require(len(w["fragments"]) == 1, "need multi-fragment timing")
        frag = w["fragments"][0]
        wave = dict(pre=w["preDelay"] + frag["preDelay"], post=w["postDelay"],
                    cap=w["maxTimeWaitingForNextWave"], spawns=[])
        for a in frag["actions"]:
            if a["hiddenGroup"] and a["hiddenGroup"] not in groups:
                continue
            if a["actionType"] in ("PREVIEW_CURSOR", "ACTIVATE_PREDEFINED"):
                continue
            g, pack = a["randomSpawnGroupKey"], a["randomSpawnGroupPackKey"]
            if g:
                if choices[g] != (pack or a["key"] or a["actionType"]):
                    continue
                require(g not in used, "duplicate group selection")
                used[g] = choices[g]
                if pack:
                    packs.add(pack)
            elif pack and pack not in packs:
                continue
            if a["actionType"] == "EMPTY":
                continue
            require(a["actionType"] == "SPAWN" and not a["dontBlockWave"], "unmodelled action")
            n = a["routeIndex"]
            r = z["routes"][n]
            require(r["motionMode"] == "WALK" and not any(r["spawnRandomRange"].values())
                    and not any(r["spawnOffset"].values()), "different route semantics")
            points = []
            for cp in r["checkpoints"] or []:
                if cp["type"] == "MOVE":
                    require(not cp["randomizeReachOffset"], "random waypoint")
                    offset = cp["reachOffset"]
                    points.append(dict(move=tile(z, cp["position"]), offset=[offset["x"], -offset["y"]]))
                elif cp["type"] == "WAIT_FOR_SECONDS":
                    points.append(dict(wait=cp["time"]))
                else:
                    raise ValueError(cp["type"])
            routes[str(n)] = dict(start=tile(z, r["startPosition"]), points=points, end=tile(z, r["endPosition"]))
            wave["spawns"].append(dict(key=a["key"], route=n, delay=a["preDelay"],
                                       interval=a["interval"], count=a["count"]))
        waves.append(wave)
    require(used == choices, "unverified draw")
    return sorted(groups), routes, waves


def extract(raw, obs, fetch=False):
    sources = {}
    def table(relative):
        rel = relative + ".json"
        path = raw / Path(rel).name
        if fetch and not path.exists():
            raw.mkdir(exist_ok=True, parents=True)
            with urlopen(BASE + rel, timeout=120) as response:
                b = response.read()
            json.loads(b)
            with path.open("xb") as f:
                f.write(b)
        b = path.read_bytes().replace(b"\r\n", b"\n")
        if relative.startswith("levels/obt/"):
            b = b.rstrip(b"\n")
        sources[rel] = sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
        return json.loads(b)
    topic, chars, ranges, skills, handbook, db = map(table, TABLES)
    name = topic["topics"][obs["topic"]]["name"]
    data = topic["details"][obs["topic"]]
    stages = data["stages"]
    levels, candidates = {}, {}
    for sid in obs["candidates"]:
        s = stages[sid]
        require(not s["isElite"] and not s["isBoss"] and s["difficulty"] == "NORMAL", sid)
        elite = next(q for q in stages.values() if q["linkedStageId"] == sid and q["isElite"])
        level = table("levels/" + s["levelId"].lower())
        levels[sid] = level
        other = table("levels/" + s["levelReplaceIds"][0].lower())
        candidates[sid] = dict(name=s["name"], level=s["levelId"], replacement=s["levelReplaceIds"][0],
                               emergency_id=elite["id"], emergency_mask=elite["difficulty"],
                               match_before_last_wave=level["waves"][:-1] == other["waves"][:-1],
                               match_routes=level["routes"] == other["routes"][:len(level["routes"])],
                               match_map=level["mapData"] == other["mapData"])
    stage = obs["stage_id"]
    z = levels[stage]
    groups, routes, waves = read_waves(z, obs["selection"])
    board = map_info(z, obs["selection"], chars)
    require(all(r["end"] in board["goals"] for r in routes.values()), "goal mismatch")
    need = {a["key"] for w in waves for a in w["spawns"]} | {board["statue"]["summon"]}
    enemies = {v["id"]: enemy_stats(v, db, handbook["enemyData"]) for v in z["enemyDbRefs"]
               if v["id"] in need}
    require(set(enemies) == need, "missing enemy")
    coin_effects = {k: values(data["relics"][k]["buffs"][0]["blackboard"]) for k in obs["active_coins"]}
    factor = 1 + sum(e.get("max_hp", 0) for e in coin_effects.values() if e.get("key") == "enemy_max_hp_down")
    require(obs["grade"] == 0 and obs["mode"] == "NORMAL", "difficulty effects not covered")
    require(sum(a["count"] for w in waves for a in w["spawns"]) == obs["start"]["total"], "HUD total")
    slot_delta = next(values(b["blackboard"]) for b in data["relics"][obs["band"]]["buffs"]
                      if b["key"] == "level_char_limit_add")
    options = z["options"]
    require(obs["start"]["slots"] == options["characterLimit"] + next(iter(slot_delta.values())), "slots")
    require(obs["start"]["cost"] == options["initialCost"] and
            obs["start"]["hud_life"] == obs["before"]["life"] + obs["before"]["shield"], "start")
    case = dict(run_id=obs["run_id"], battle_id=obs["battle_id"], topic=name, id=stage,
                stage=stages[stage]["name"], grade=obs["grade"], groups=groups,
                start=obs["start"], shield=obs["before"]["shield"], enemy_hp_factor=factor,
                movement=options["moveMultiplier"], dp_s=options["costIncreaseTime"],
                cap=options["maxCost"], **board, routes=routes, waves=waves, enemies=enemies,
                units=read_operators(obs["observations"], chars, ranges, skills))
    return case, dict(base=BASE, revision=REV, blobs=sources, candidates=candidates, coins=coin_effects)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--out", type=Path, help="new case and sources directory, otherwise verify")
    args = p.parse_args()
    case, sources = extract(args.raw, load(HERE / "observed.json"), args.fetch)
    if args.out:
        args.out.mkdir(exist_ok=True, parents=True)
        for k, result in [("case", case), ("sources", sources)]:
            dest = args.out / (k + ".json")
            require(not dest.exists(), f"will not overwrite {dest}")
            write(dest, result)
    else:
        require(case == load(HERE / "case.json") and sources == load(HERE / "sources.json"), "input changed")
    print(case["stage"], len(case["units"]), "units,", len(case["routes"]), "routes")
