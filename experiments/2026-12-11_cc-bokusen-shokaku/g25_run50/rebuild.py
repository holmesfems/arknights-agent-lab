"""Rebuild the static replay from unmodified Run 50 files. No device access."""
import csv
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
LAB = OUT.parent
CC = LAB.parents[1] / "tmp/cc"
SCRIPT = LAB / "run.json"
LOG = CC / "play50_01/last_run.json"
VIDEO = CC / "rec/run50.mp4"
TRACE = VIDEO.with_suffix(".mp4.log")
CLEAR = CC / "clear50.jpg"

ROSTER = {
    "saileach": ("サイラッハ", 1), "ines": ("イネス", 3),
    "closure": ("クロージャ", 2), "silverash": ("凛御シルバーアッシュ", 3),
    "mantra": ("マントラ", 3), "tragodia": ("トラゴーディア", 3),
    "hoshiguma": ("斬業ホシグマ", 3), "suzuran": ("スズラン", 3),
    "exusiai": ("新約エクシア", 3), "ascalon": ("アスカロン", 2),
    "kaltsit": ("ケルシー・エスペランタ", 3), "bagpipe": ("バグパイプ", 3),
    "eyja": ("エイヤフィヤトラ", 3),
}
# Zero-based board coordinates. Match actual JP card labels, not CN reference.
TILES = {(1035,265):(6,1), (1415,615):(9,5), (937,350):(5,2),
         (1135,350):(7,2), (1145,445):(7,3), (672,252):(2,0),
         (1040,352):(6,2), (455,580):(0,4), (752,308):(3,1),
         (1260,330):(8,2), (492,268):(0,0), (1112,240):(7,0),
         (950,358):(5,2), (835,285):(4,1), (1035,285):(6,1),
         (1035,225):(6,0), (935,225):(5,0), (1265,425):(8,3),
         (1380,425):(9,3), (950,350):(5,2), (760,298):(3,1),
         (855,365):(4,2), (745,225):(3,0)}
PRICES = {"saileach":[10,15], "ines":[0,9,13,18], "closure":[11,19],
          "silverash":[12,18], "mantra":[11,0], "tragodia":[15,0],
          "hoshiguma":[25], "suzuran":[15,22], "exusiai":[24],
          "ascalon":[40], "kaltsit":[18], "bagpipe":[40]}
DEVICES = {"deploy_cmd_center":("Center",0), "knife_mountain":("Knife",20),
           "knife_wealth":("Knife",20), "place_mountain":("Highland",0),
           "place_wealth":("Fortune",0), "deploy_delivery":("Delivery",0),
           "deploy_anchor":("Anchor",3)}
# Sign corrections belong exclusively in observations. Frame references in signs.png.
NEGATIVE = {"s006":108, "s007":112, "s008":116, "s012":144, "s013":148,
            "s015":161, "s017":190, "s023":238, "s027":287, "s032":374}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=1)+"\n", encoding="utf8")


def event(s, t, prices):
    op = s["op"]
    key = s["id"].split("_",1)[1]
    if op in ("until","run"):
        return
    base = dict(op=op,t=t)
    if op in ("deploy","device"):
        base["pos"] = list(TILES[s["tx"],s["ty"]])
        if s["dir"] != "none":
            base["facing"] = s["dir"]
    if op=="device":
        value,cost = DEVICES[key]
        return dict(base,value=value,cost=cost)
    code = key.split("_")[1 if op in ("retreat","deploy") else 0]
    name,slot = ROSTER[code]
    if op=="deploy":
        return dict(base,name=name,cost=next(prices[code]))
    if op=="retreat":
        return dict(base,name=name)
    assert op=="skill"
    assert key.endswith("stop") or f"_s{slot}" in key or key=="ascalon_s3"  # f951: 恩賜 (S2)
    if key.endswith("stop"):
        base["stop"] = True
    return dict(base,name=name,slot=slot)


def cohort(ref, steps):
    records = []
    for i in range(44,51):
        p, = CC.glob(f"play{i}*/last_run.json")
        run = read(p)
        with p.open("rb") as f:
            sha = hashlib.file_digest(f,"sha256").hexdigest()
        diffs = [a["id"] for a,b in zip(run,ref) if a["id"]!=b["id"]]
        changes = [a["id"] for a,b in zip(run,ref) if a["id"]==b["id"]
                   and (a["op"]!=b["op"] or a.get("condition")!=b.get("condition"))]
        status = run[-1].get("error")
        rec = dict(run=i, path=p.relative_to(CC).as_posix(),sha256=sha,rows=len(run),
                   same_ids=not diffs, same_ops_conditions=not (diffs or changes),
                   first_id_mismatch=next(iter(diffs),None), changed_conditions_or_ops=changes,
                   terminal_step=run[-1]["id"], terminal_log_time=run[-1]["game_t"],
                   error=status, last_hud=next(r for r in reversed(run) if r.get("enemies")),
                   warnings=[(r["id"],r["warns"]) for r in run if r.get("warns")])
        if rec["same_ops_conditions"]:
            prices = {k:iter(v) for k,v in PRICES.items()}
            prefix = []
            for s,row in zip(steps,run):
                if row.get("error"):
                    break
                action = event(s,row["game_t"],prices)
                if action:
                    prefix.append(action)
            save(f"prefix{i}.json",dict(contract="five",loadout=dict(ROSTER.values()),events=prefix))
            rec["prefix_actions"] = len(prefix)
        records.append(rec)
    save("cohort.json",records)


def rebuild():
    steps = read(SCRIPT)["steps"]
    rows = read(LOG)
    assert len(steps)==len(rows)==120
    cohort(rows,steps)
    events,observations,corrections,index = [],[],[],[]
    prices = {k:iter(v) for k,v in PRICES.items()}
    for s,row in zip(steps,rows):
        assert s["op"] == row["op"] and s["id"] == row["id"] and not row.get("error")
        t = row["game_t"]
        key = s["id"]
        e = event(s,t,prices)
        if e:
            events.append(e)
        cost = row["cost"]
        prefix = key.split("_")[0]
        if prefix in NEGATIVE:
            assert cost>0
            corrections.append(dict(step=key,frame=NEGATIVE[prefix],raw=cost,observed=-cost))
            cost = -cost
        observations.append([t,key,row["enemies"][0],cost,row["deploy_left"]])
        index.append([key,t,s["op"],len(events)-1 if e else "",json.dumps(s,ensure_ascii=False),
                      json.dumps(e,ensure_ascii=False) if e else ""])
    assert all(next(it,None) is None for it in prices.values())
    assert all(a["t"]<=b["t"] for a,b in zip(events,events[1:]))
    save("plan.json",dict(contract="five",loadout=dict(ROSTER.values()),events=events))
    trace = [json.loads(line) for line in TRACE.read_text(encoding="utf8").splitlines()]
    finish = next(r for r in trace if r.get("enemies")==[57,57] and r.get("life")==1)
    save("observed.json",dict(observations=observations,end=rows[-1]["game_t"],
        last_step=rows[-1]["id"],error=None,sign_corrections=corrections,
        result=dict(state="VICTORY",rating=870,video_first_57_sample=finish,
                    source=["rec/run50.mp4.log","clear50.jpg"])))
    with (OUT/"steps.csv").open("w",encoding="utf-8-sig",newline="") as handle:
        out = csv.writer(handle)
        out.writerow(["step","logged_game_s","op","event_index","original","replay"])
        out.writerows(index)
    files = {}
    for p in (SCRIPT,LOG,VIDEO,TRACE,CLEAR):
        with p.open("rb") as f:
            files[p.relative_to(LAB.parents[1]).as_posix()] = hashlib.file_digest(f,"sha256").hexdigest()
    save("sources.json",files)


if __name__=="__main__":
    rebuild()

