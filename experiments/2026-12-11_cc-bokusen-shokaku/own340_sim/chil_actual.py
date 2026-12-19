"""Use measured opening actions and DP, then let Video2 continue without resets."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import json

from own340_sim.replay340 import ACTIONS, OUT, CC, build, sim16, Video2
from own340_sim.chil_cut import metrics, variant


def logs(run):
    f = CC / "film" / run / "index.jsonl"
    return {x["id"]:x for x in map(json.loads,f.read_text(encoding="utf8").splitlines())}


def replay(run, seed, route, frames=9):
    d=logs(run)
    p=build()
    p["model"]["medic_windup_frames"]=frames
    for a,step in zip(p["events"][:19],ACTIONS):
        a["t"]=d[step["id"]]["game_t"]
    wang=d.get("s31_wang",{}).get("game_t",26.8)
    p=variant(p,"skip" if route=="skip2" else route,wang)
    if route=="normal":
        p["events"][20]["t"]=wang
    if route=="skip2":
        del p["events"][22]
    class Recorded(Video2):
        def dispatch(self,a):
            # Reproduce observed first and second pickup totals, including the
            # Trago timing. Never carry observations past the fork at Wang.
            key = {("deploy","トラゴーディア"):"s23_wait_trag_dp",
                   ("retreat","チルチャック"):"s25_wait_chil_dp",
                   ("deploy","ウァン"):"s30_wait_wang"}.get((a["op"],a.get("name")))
            if key and a["t"]<30:
                self.dp = d[key]["cost"] if key!="s30_wait_wang" or "s31_wang" in d else 6
            super().dispatch(a)
    b=sim16(p,seed,100,Recorded)
    row=metrics(b)
    row["two_by_stone2"]=sum(x["event"]=="kill" and x["id"]<57 and x["t"]<=29.88
                              for x in b.log)>=2
    row["stone2_dp"]=next((x["before"]["dp"] for x in b.actions if x["action"]["t"]==29.88),None)
    row["strict"]= all(row[k] for k in ("flyers","bag","wall","asc","knife"))
    row.update(run=run,seed=seed,route=route,frames=frames,wang=wang,
               first=d["s21_wait_17"]["cost"],second=d["s25_wait_chil_dp"]["cost"],
               kal=d["s29_kal1_s2"]["game_t"])
    return row


def trial(job):
    return replay(*job)


if __name__=="__main__":
    with (CC/"chil_gacha.csv").open(encoding="utf8") as f:
        runs=list(csv.DictReader(f))
    jobs=[]
    for r in runs:
        d=logs(r["run"])
        if d["s28_mountain"]["game_t"]>=19.6:
            continue
        v=int(r["dp_before_chil_ret"])
        route="normal" if v>=17 else "skip" if v>=15 else "skip2"
        for seed in (108524,108529,108564,108602,108580,108581,108582,108583):
            jobs.append((r["run"],seed,route,9))
        if v in (15,16):
            jobs.append((r["run"],108524,route,0))
            for seed in (108524,108529,108564,108602):
                jobs.append((r["run"],seed,"skip2",9))
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(trial,jobs))
    with (OUT/"chil_actual.csv").open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    for route in ("normal","skip","skip2"):
        a=[r for r in rows if r["route"]==route and r["frames"]==9]
        print(route,len(a),Counter(r["ines"] for r in a),Counter(r["end"] for r in a),
              {k:sum(r[k] for r in a) for k in ("flyers","bag","wall","asc","knife","strict")})
