from g25_study import *
p=read(ROOT/'review_goal2_out/audit_batch_top_plans.json')[0]
for spec in [{},{'effect_touch':False},{'lock_target':False},{'precise_impacts':True},{'cage_first':True},{'cage_on_burst':True},{'cage_entry':True},{'windup':.7},{'ally_windup':.5},{'hz':30}]:
 v=assess(('x',spec))[1]
 r=run(p,spec,200)
 s=run(load("battle_results/reduced.json"),dict(spec,cage_limit=1),175)
 print(spec,[round(u["n"]*u["kill_mae"]) for u in v['by'].values()],v['late']['slots'],v['film']['leak_mae'],r['metrics'] and r['metrics']['defense'],s["valid"],s['frames'][-1]["t"])
