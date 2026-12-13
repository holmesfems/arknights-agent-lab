"""Use the exact first study and draw algorithms on the revised simulator."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
import battle
import g25_eval as ev
import g25_study as study
import g25_search as search
from concurrent.futures import ProcessPoolExecutor

ev.OUT = HERE/"results"
EXTRA={
    "splash15":dict(nerve_splash=1.5),"splash17":dict(nerve_splash=1.7),
    "splash_contact":dict(nerve_splash=1.6,reach=.3),
    "hp3":dict(contract_cage=False), "old_capture":dict(takeover=False),
    "last_cage":dict(cage_limit=1,cage_first=False),
    "no_vacancy":dict(stage=dict(adjacent_vacancy=False)),
    "seal":dict(stage=dict(cage_seals=True)),
    "write_cell":dict(stage=dict(write_radius=.71)),
    "no_rhodes":dict(rhodes=False), "pot2":dict(trago_potential=2),
    "skip_cancel":dict(retaliate_cancel=False),
    "sum":dict(additive=True), "old_jump":dict(jump_in_area=False,jump_flight=0,jump_priority=0),
    "jump_distance":dict(jump_priority=0),"no_flight":dict(jump_flight=0),
    "no_last":dict(mag_last=False),"no_mag_reset":dict(mag_reset=False),
    "old_splash":dict(nerve_splash=1.3), "enemy_half":dict(windup=.5),
    "ally_short":dict(ally_windup=.3), "block_soldier":dict(block_soldier=True),
    "fly":dict(fly_interval=.4),"scheduler":dict(spawn_interval=.4),
    "coins_short":dict(coin_interval=2,coin_windup=1,coin_projectile=.6),
    "coins_long":dict(coin_interval=0,coin_windup=1.4,coin_projectile=.55),
}

def rng(label):
    name,seed=label
    p=dict(battle.load(name),seed=seed)
    r=study.run(p,{},180,True,[99.7,117,155])
    return dict(seed=seed,first=r["metrics"]["cause"],errors=r["errors"][:1],
                kills=r["metrics"]["kills"],deaths=r["metrics"]["deaths"])

if __name__=="__main__":
    ev.OUT.mkdir(exist_ok=True)
    if sys.argv[1:]==["search"]:
        search.main()
    else:
        with ProcessPoolExecutor(5) as pool:
            out=dict(pool.map(study.assess,(study.SPECS|EXTRA).items()))
            ev.save("study.json",out)
            ev.save("rng.json",{k:list(pool.map(rng,((k,i) for i in range(32)))) for k in study.observations(study.DEV)})
        ev.save("sync.json",{k:study.sync(k) for k in ("log","sync")})
        print(len(out),out["default"]["all"])

