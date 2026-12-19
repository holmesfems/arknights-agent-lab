"""Try other legal second cage starts before #19 enters the lane."""
import wide_fish_phase as fp
from horizontal import *
TIMES=[103.1,103.25,103.5,103.75,104,104.25,104.5,104.75,105,105.25,105.5,105.75,106,106.25,106.5,106.75,107,107.25,107.5,107.7]
def batch(s):
    return fp.batch(s,[(94.5,t) for t in TIMES])
if __name__=='__main__':
    seeds=[459,463,465,468,474,456,458,460,464,467]
    with ProcessPoolExecutor(8) as pool:
        rows=list(pool.map(batch,seeds))
    (HERE/'early_cage.json').write_text(json.dumps(rows),'utf8')
    for t,rs in zip(TIMES,zip(*rows)):
        print(t,Counter(x[2] for x in rs),sum(x[3]>260 for x in rs))
