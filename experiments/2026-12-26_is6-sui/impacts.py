"""Check whether changing the splash radius alone can explain the observed hit series."""
from __future__ import annotations

from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path

from diagnose import AFTER, DiagnosticCombat, Mode, adjusted, as_recorded, calibrate, metrics
from extract import load, require, write
from field import Field


def inspect_impacts():
    notes = load(AFTER/"landmarks.json")
    m = load(AFTER/"measurement.json")
    hits = load(AFTER/"reflection.json")
    b = Field()
    for key in ("run_id", "battle_id"):
        require(all(x[key] == b.case[key] for x in (notes,m,hits)), "wrong run")
    actual = as_recorded(b,m)
    fit = calibrate(b,actual,notes)
    mode = Mode(True,True,True,True)
    scaled = adjusted(b,notes,fit,mode,enemy_factor=fit["hp_ratio"],
                      box_factor=fit["hp_ratio"]*b.case["enemy_hp_factor"])
    tile = tuple(notes["other_observations"]["box"]["tile"])
    rows = []
    for radius in (1.,1.25,1.5,1.75,2.):
        f = Field(scaled.case, replace(scaled.rules,splash=radius))
        r = DiagnosticCombat(f,actual,fit,mode).run()
        summary = metrics(r,m,notes)
        reflect = [e["F"] for e in r["trace"] if e["event"]=="reflection"]
        gone = next((e["F"] for e in summary["object_down"] if e["pos"]==tile),None)
        opening = [e for e in r["trace"] if e["event"]=="fire" and e["kind"]=="arts"][:5]
        rows.append(dict(radius=radius, opening=opening, reflection_F=reflect,
                         box_gone_F=gone, hud_mean_abs_F=summary["mean_abs_F"],
                         result=summary["result"], fences=summary["fences"]))
    first = load(AFTER/"diagnosis.json")["variants"]["scaled"]
    require(rows[0]["result"]==first["result"] and rows[0]["hud_mean_abs_F"]==first["mean_abs_F"],
            "scaled baseline changed")
    return dict(run_id=m["run_id"],battle_id=m["battle_id"],phase="post hoc, same video",
                observed_reflection_F=[e["F"] for e in hits["events"]],variants=rows)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    a=p.parse_args()
    report=inspect_impacts()
    if a.out:
        require(not a.out.exists(),"will not overwrite")
        write(a.out,report)
    else:
        require(report==load(AFTER/"impacts.json"),"impact series changed")
    for r in report["variants"]:
        print(r["radius"], r["reflection_F"], r["box_gone_F"], r["hud_mean_abs_F"])
