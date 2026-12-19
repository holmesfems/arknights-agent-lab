"""Re-evaluate Q (shoal) with the human ruling of 2026-12-13: an enemy whose attack is cancelled by
paralysis stays still (total ~4.0 s incl. windup). Q already gives Tragodia talent-2 nerve on
cancelled attacks (battle.json retaliate_cancel=true). Run inside an isolated copy:
  python q_parastop.py WC_ROOT OUTDIR VARIANT   VARIANT = Q (rerun) | S (para stop, all enemies) | SW (writer only)
Simulator untouched: Battle.hostile is wrapped in-process."""
import os, sys, json
from pathlib import Path
WC, OUT, V = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
POST = float(os.environ.get('PARA_POST', '3.7'))
OUT.mkdir(parents=True, exist_ok=True)
os.chdir(WC/'g275'/'eval'); sys.path[:0] = [str(WC/'g275'/'eval'), str(WC/'g275'), str(WC)]
import plus
from plus import ev
import shoal, battle
assert Path(battle.__file__).resolve().parent == WC/'g275'
sys.path.insert(0, str(Path(__file__).resolve().parent))
import parastop_patch
if V in ('S', 'SW'):
    print('patched classes', parastop_patch.patch(POST, 'all' if V == 'S' else 'writer'))
plus.inscription = shoal
def store(name, r):
    r['para_stops']=parastop_patch.HITS['n']
    r.update(engine='Q'+('' if V == 'Q' else '+'+V), para_post=POST if V != 'Q' else 0)
    (OUT/(V+'_'+name[5:])).write_text(json.dumps(r, ensure_ascii=False), encoding='utf8')
ev.save = store
plus.assess()
