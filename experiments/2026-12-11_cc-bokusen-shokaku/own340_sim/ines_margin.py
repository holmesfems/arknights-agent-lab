from own340_sim.ines_upper import *
def margin(i):
 s=pre(i)
 return dict(i=i,early=route(s,249.2,255.5,True),later=route(s,249.4,255.8,True))
if __name__=='__main__':
 from multiprocessing import Pool
 ids=[a['i'] for a in json.loads((OUT/'ines249.json').read_text(encoding='utf8')) if 'top' in a]
 with Pool(4) as pool:rows=pool.map(margin,ids,chunksize=2)
 (OUT/'ines_margin.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
