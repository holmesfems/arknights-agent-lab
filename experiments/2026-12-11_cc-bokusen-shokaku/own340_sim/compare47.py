from own340_sim.finish1704 import *
def comp():
 ev=finish(again=True)
 results=[]
 for title,ops in [('参考',[e for e in q['events'] if e['t']>290]),('イネス',ev),('バグパイプ',first('バグパイプ')+ev[3:]),('サイラッハ',first('サイラッハ')+ev[3:]),('碁石',[ethan(290.1),stone(290.4),ret(291.5)]+ev[3:]),('枠を空けたまま',ev[:2]+ev[3:]),('イネス+碁石',[ev[0],stone(290.4)]+ev[1:])]:
  v=dict(q,events=[a for a in q['events'] if a['t']<=290]+ops)
  d=fork34(c,v,450,adjust)
  print(title,d.victory(),d.t,d.kills,d.leaks[:1],d.errors[:1])
  results.append(dict(title=title,t=d.t,kills=d.kills,win=d.victory(),leaks=d.leaks,errors=d.errors,actions=[a for a in d.actions if a['action']['t']>=290],log=[x for x in d.log if x['t']>=290 and x['event'] in ('wait','skip','skill','death','kill','deploy')]))
 (OUT/'compare47.json').write_text(json.dumps(results,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':comp()
