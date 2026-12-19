"""Fresh seeds, three stone retry intervals. No simulated input delay on other actions."""
from wait_stone import simulate, HERE, json, ProcessPoolExecutor
from collections import Counter
from itertools import repeat


if __name__=='__main__':
    result={}
    with ProcessPoolExecutor(8) as pool:
        for frames in (1,9,30):
            rows=list(pool.map(simulate,range(104,136),repeat(frames)))
            result[frames]=rows
            print(frames,Counter(x['outcome'] for x in rows),sum(x['end']>=200 for x in rows),
                  sum(len(x['times'])==2 for x in rows),max(x['end'] for x in rows),flush=True)
    (HERE/'latency.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
