"""HUD template recognizer trained only on D02. Unknown glyphs abstain."""
from collections import defaultdict

import cv2
import numpy as np

from g25_data import CACHE, OUT, dump, read
from g25_data_clock import GEM, csv_rows, replay

CROPS = {"kills":(681,22,725,51), "dp":(1500,619,1588,672),
         "slots":(1551,686,1584,719), "life":(936,20,968,54)}


def feature(image, key):
    x,y,u,v = CROPS[key]
    a = image[y:v,x:u]
    if key=="life":
        a = a[:,:,2].astype(float)-a[:,:,0]
    else:
        a = cv2.cvtColor(a,cv2.COLOR_BGR2GRAY)
    mask = a > (a.min()*.35+a.max()*.65)
    return mask.ravel().astype(np.float32)


def cuts(label, rows):
    vt = np.array([r["vid_t"] for r in rows])
    return [(int(np.argmin(abs(vt-float(r["録画秒目安"])))),
             [int(r[k]) for k in ("撃破","コスト","残枠")],r["操作"])
            for r in csv_rows(CACHE/"film"/label/"cuts.csv")
            if r["撃破"] and r["コスト"] and r["残枠"]]


def train(offset=0):
    data = defaultdict(list)
    rows, *_ = replay("D02")
    marks = defaultdict(dict)
    for i, vals, _ in cuts("D02",rows):
        marks[i-offset].update(dict(zip(CROPS,vals)))
    for ev in csv_rows(GEM/"dataset"/"kill_timelines_comparison.csv"):
        if ev["trial"]=="D02":
            val = int(ev["transition"].split("/")[0].split("->")[-1])
            if val:
                marks[int(ev["frame"])]["kills"] = val
    # D02 manual labels immediately before and after first loss of life.
    marks[8754]["life"] = 1
    marks[8755]["life"] = 0
    cap = cv2.VideoCapture(str(CACHE/"film/D02/battle.mp4"))
    for i, d in sorted(marks.items()):
        cap.set(cv2.CAP_PROP_POS_FRAMES,i)
        ok, img = cap.read()
        if not ok:
            raise ValueError(i)
        for k,v in d.items():
            data[k].append((v,feature(img,k)))
    cap.release()
    return {k:(np.array([v for v,_ in pairs]),
               np.stack([f for _,f in pairs]))
            for k,pairs in data.items()}


def identify(image, key, templates):
    vals, masks = templates[key]
    f = feature(image,key)
    dist = np.abs(masks-f).sum(axis=1) / np.maximum(masks.sum(axis=1)+f.sum(),1)
    j = int(dist.argmin())
    return int(vals[j]) if dist[j]<.16 else None


def sample(label, templates, offset=0):
    rows, *_ = replay(label)
    cap = cv2.VideoCapture(str(CACHE/"film"/label/"battle.mp4"))
    keys = ("kills","dp","slots")
    report = []
    sheet = []
    for idx,(i,ref,step) in enumerate(cuts(label,rows)):
        i -= offset
        cap.set(cv2.CAP_PROP_POS_FRAMES,i)
        ok,f = cap.read()
        if not ok:
            raise ValueError(i)
        values = [identify(f,k,templates) for k in keys]
        report.append(dict(frame=i,step=step,log=ref,hud=values))
        if idx%6==0:
            line = np.hstack([f[5:125,590:1000],f[608:728,1420:1600]])
            cv2.putText(line,f"{i}  {values}",(4,115),0,.6,(0,255,0),1,cv2.LINE_AA)
            sheet.append(line)
    cap.release()
    cv2.imwrite(str(OUT/f"{label}-verification-{offset}.png"),np.vstack(sheet))
    counts = {k:dict(n=len(report),readable=sum(r["hud"][j] is not None for r in report),
                     exact=sum(r["hud"][j]==r["log"][j] for r in report))
              for j,k in enumerate(keys)}
    return dict(columns=keys,counts=counts,checks=report)


def progression(label, templates):
    rows,begin,end,_prints,_diff = replay(label)
    path = CACHE/"film"/label/"battle.mp4" if label in ("D02","E05") else CACHE/f"{label}.mp4"
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES,begin)
    stable = {}
    pending = {}
    events = defaultdict(list)
    for i in range(begin,min(end+6,len(rows))):
        ok,f = cap.read()
        if not ok:
            break
        if f.shape[1]!=1600:
            f = cv2.resize(f,(1600,900))
        for k in ("kills","slots","life"):
            x = identify(f,k,templates)
            prev = pending.get(k)
            if x is not None and x==prev and stable.get(k)!=x:
                stable[k] = x
                events[k].append(dict(frame=i-1, value=x, t=rows[i-1]["est_game_t"] or None))
            pending[k] = x
    cap.release()
    return events


def life(name):
    # Twin peaks of a fading zero vs center stroke of 1. Limit to HUD exit.
    rows,_,end,*_ = replay(name)
    path = CACHE/"film"/name/"battle.mp4" if name in ("D02","E05") else CACHE/f"{name}.mp4"
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES,end-6)
    evidence = []
    series = []
    for i in range(end-6,end+5):
        ok,f = cap.read()
        if not ok:
            break
        f = cv2.resize(f,(1600,900))
        col = f[26:49,938:963,2].mean(axis=0)
        center = max(col[10:14])
        sides = min(max(col[1:6]),max(col[15:20]))
        digit = 1 if center-sides>20 else 0 if sides-center>3 else None
        series.append(dict(frame=i,t=rows[i]["est_game_t"] or None,life=digit))
        tile = f[12:65,905:979].copy()
        cv2.putText(tile,str(i),(0,10),0,.35,(0,255,0))
        evidence.append(tile)
    cap.release()
    cv2.imwrite(str(OUT/f"{name}-life-check.png"),np.hstack(evidence))
    return series


def onset():
    dest = OUT/"onset"
    dest.mkdir(exist_ok=True)
    obs = read(OUT/"sync"/"observed.json")
    evidence = {}
    for name in obs:
        src = read(OUT/"sync"/f"{name}.json")
        changes = read(OUT/f"{name}-events.json")["slots"]
        cuts_by_step = {p["step"]:p for p in read(OUT/"clock.json")[name]["cuts"]["samples"]}
        events = iter(src["events"])
        evidence[name] = []
        for row in read(CACHE/"film"/name/"last_run.json"):
            if row.get("error"):
                break
            if row["op"] not in ("deploy","withdraw_token","device","skill","retreat"):
                continue
            event = next(events)
            if row["op"] != "deploy":
                continue
            point = cuts_by_step[row["id"]]
            change, = [s for s in changes if 0 <= point["frame"]-s["frame"] <= 30]
            evidence[name].append(dict(step=row["id"], cut=point["frame"],
                 change=change["frame"], logged=row["game_t"],gauge=event["t"],onset=change["t"]))
            event["t"] = change["t"]
            for o in obs[name]["observations"]:
                if o[1]==row["id"]:
                    o[0] = change["t"]
        for ts in ([e["t"] for e in src["events"]],[o[0] for o in obs[name]["observations"]]):
            assert ts==sorted(ts)
        dump(dest/f"{name}.json",src)
    dump(dest/"observed.json",obs)
    dump(OUT/"onset_audit.json",evidence)


if __name__ == "__main__":
    bank = train()
    result = sample("E05",bank)
    print(result["counts"])
    dump(OUT/"hud.json",result)
    for label in ("E05","D02","water8"):
        dump(OUT/f"{label}-events.json",progression(label,bank))
    checks = {name:life(name) for name in ("D02","water8","E05")}
    dump(OUT/"life.json", checks)
    onset()
    dump(OUT/"hud_paused.json",sample("E05",train(8),8))

