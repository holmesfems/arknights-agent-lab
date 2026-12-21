from own340_sim.ines_confirm import *
if __name__=='__main__':
 a=OUT/'ines_confirm.json'
 r=json.loads(a.read_text(encoding='utf8'))
 with Pool(6) as pool:
  ids=[i for i in range(13000,13100) if str(i) not in r]
  for i,x in zip(ids,pool.imap(confirm,ids)):
   r[str(i)]=x;save(r,'ines_confirm')
