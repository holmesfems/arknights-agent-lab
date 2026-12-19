"""Development-only counterfactuals. One change at a time, no fitted responses."""
from concurrent.futures import ProcessPoolExecutor
from g25_eval import DEV,ROOT,OUT,read,save,observations,avg,aggregate,movie,movies,DATA
from battle import simulate,load,INES,CAGE

SPECS={
    "default":{}, "early_hit":{"delay":.3}, "late_hit":{"delay":.7},
    "windup_old":{"windup":.7}, "windup_long":{"windup":.9},
    "ally_long":{"ally_windup":.5}, "old_elite":{"elite_traits":False},
    "half_hp":{"cage_hp":1.5}, "retarget":{"lock_target":False},
    "old_module":{"burst_all":False}, "old_traits":{"elite_traits":False,"burst_all":False},
    "old_pair":{"paired_slow":.1},
    "cell_effect":{"effect_touch":False}, "cell_aura":{"aura_touch":False},
    "entry":{"cage_entry":True},"first_cage":{"cage_first":True,"cage_limit":1},
    "old_geometry":{"stone_occupancy":.4,"line_radius":.8,"stone_nearest":False},
    "cardinal":{"stone_nearest":False},"simultaneous":{"simultaneous_layers":True},
    "precise":{"precise_impacts":True},"no_seal":{"stage":{"cage_seals":False}},
    "wide_dive":{"dive_radius":.71}, "tight_dive":{"dive_radius":.2},
    "mid_edge":{"stage":{"finish_step":False}},
    "block_small":{"block_radius":.5}, "old_slow":{"paired_slow":.2},
    "one_cage":{"cage_limit":1}, "no_reach":{"reach":0},
    "single_layer":{"stone_layers":1}, "instant_stone":{"stone_delay":0},
    "short_fuse":{"stone_delay":1}, "long_fuse":{"stone_delay":1.5},
    "no_shortcut":{"ground_shortcuts":False},"no_gate":{"gate_delay":0},
    "no_deadlines":{"deadlines":0},"no_reset":{"reset_on_skill":False},
    "add_vanguard":{"vanguard_additive":True},"no_decoys":{"coin_decoys":False},
    "old_coin":{"coin_scale":2,"coin_projectile":0,"coin_windup":.7,"coin_decoys":False},
    "no_wall_hit":{"stage":{"wall_hits":0}}, "one_hit":{"stage":{"wall_hits":1}},
    "old_fish":{"stage":{"fish_contention":"reserve"}},
    "surface":{"stage":{"swim_rule":"surface"}}, "no_redive":{"stage":{"redive":False}},
    **{f"hz{h}":{"hz":h} for h in (5,15,20,30,60)}
}


def run(p, spec, *args, **kw):
    spec=dict(spec)
    stage=spec.pop("stage",{})
    hz=spec.pop("hz",10)
    return simulate(dict(p,model={**p.get("model",{}),**spec},stage={**p.get("stage",{}),**stage}),
                    *args,hz=hz,**kw)


def assess(item):
    name,spec=item
    dev=observations(DEV)
    mat={}
    trial={}
    film=[]
    for k,c in dev.items():
        p=load(k)
        r=run(p,spec,180,True,set(c)|{99.7,115,117,150,155})
        frames={x["t"]:x for x in r["frames"]}
        mat[k]=[(t,x,[frames[t][f] for f in ("kills","dp","slots")]) for t,x in c.items()]
        film.append(movie(k,r))
        trial[k]=dict(leak=r["metrics"]["cause"],errors=len(r["errors"]),
                      valid_input=not r["errors"] and (not r["metrics"]["cause"] or
                                r["metrics"]["defense"]>=p["events"][-1]["t"]),
                      ines=INES in frames[99.7]["units"],last_dp=frames[max(c)]["dp"],
                      wall=film[-1]["wall"])
    p=load("D02")
    p["events"]=[a for a in p["events"] if a.get("value")!="ResetCenter" and a["t"]<=117.8]
    q=run(p,spec,117.8,True,[99.7])
    cf=dict(reset=trial["D02"]["ines"],omit=INES in q["frames"][0]["units"],
            e05=trial["E05"]["ines"],extra_fish=[e["t"] for e in q["log"] if e["event"]=="spawn"
            and e["id"]>=57 and e["name"]=="浪裏玄跳"],errors=len(q["errors"]))
    metrics=aggregate(mat)
    return name,dict(spec=spec,all=metrics["all"]["micro"],late=metrics["140"]["micro"],
                     by=metrics["all"]["by"],film=movies(film),trials=trial,center=cf)


def sync(folder):
    samples=observations(DATA/folder)
    rows={}
    videos=[]
    for k,c in samples.items():
        p=read(DATA/folder/(k+".json"))
        r=simulate(p,180,True,set(c)|{99.7,115,117,150,155})
        fs={x["t"]:x for x in r["frames"]}
        rows[k]=[(t,x,[fs[t][f] for f in ("kills","dp","slots")]) for t,x in c.items()]
        m=movie(k,r)
        m["timeline"]=[e for e in m["timeline"] if e["obs"]<=max(c)]
        videos.extend(m["timeline"])
    return dict(metrics=aggregate(rows)["all"],event_mae=avg(abs(e["pred"]-e["obs"]) for e in videos if e["pred"] is not None),
                observed=len(videos),matched=sum(e["pred"] is not None for e in videos))


if __name__=="__main__":
    with ProcessPoolExecutor(4) as pool:
        out=dict(pool.map(assess,SPECS.items()))
    save("study.json",out)
    save("sync.json",{k:sync(k) for k in ("log","sync")})
    for k,v in out.items():
        print(k,v["all"]["kill_mae"],v["late"]["slots"],v["film"]["leak_mae"]["mean"],v["center"]["omit"])

