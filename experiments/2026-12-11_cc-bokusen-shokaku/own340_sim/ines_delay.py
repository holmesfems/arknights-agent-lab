from own340_sim.ines_upper import *
def scan_delay(i):
 return dict(i=i,delay=route(pre(i),249.4,255.5,True))
if __name__=='__main__':
 from multiprocessing import Pool
 ids=[a['i'] for a in json.loads((OUT/'ines249.json').read_text(encoding='utf8')) if 'top' in a]
 with Pool(3) as pool:rows=pool.map(scan_delay,ids,chunksize=2)
 (OUT/'ines_delay.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
