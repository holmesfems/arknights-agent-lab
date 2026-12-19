"""Make a local, paused recording inspector without embedding any media."""
from pathlib import Path
import csv,json,sys
from combat import CE
from audit import compare
from event_audit import samples
from intercept import run

def build(path,phase_csv=None,repeat=None):
    _,old=compare(dict(horn_cycle=False))
    _,new=compare({})
    rows=[[*a,*b[3:]] for a,b in zip(old,new)]
    tables={'撃破':rows,'ホルン発射':[],'ホルン着弾':[],'リィン発射':[],'清平HP消失':[],'終盤の被弾':[]}
    labels=dict(horn_launch='ホルン発射',horn_impact='ホルン着弾',ling_launch='リィン発射',summon_hp_empty='清平HP消失',ally_damage='終盤の被弾')
    for a,b in zip(samples(horn_cycle=False),samples(),strict=True):
        key=labels[b[0]]
        f=b[3]
        tables[key].append([int(2*f+480),f,len(tables[key])+1,a[4],a[4]-f if a[4] is not None else None,b[4],b[4]-f])
    page=PAGE
    if repeat:
        tables={'撃破':[]}
        with Path(repeat).open(encoding='utf-8-sig') as fp:
            prior={}
            for row in csv.DictReader(fp):
                n=int(row['kills'])
                if row['model']=='v5':prior[n]=int(row['prediction'])
                elif row['model']=='v6':
                    f=int(row['game2'])
                    pred=int(row['prediction'])
                    tables['撃破'].append([int(row['video2']),f,n,prior[n],prior[n]-f,pred,pred-f])
        page=page.replace('16-54-52','18-15-59').replace('f*2+480','f+891').replace('Math.max(26,t)','Math.max(0,t)').replace('録画を選択','2倍速録画を選択')
    from summon_audit import samples as flashes
    from staff_audit import samples as staff
    for a,b in zip(staff(bool(repeat),False),staff(bool(repeat),True),strict=True):
        f=b[3]
        label='リィン杖・通常' if b[0]=='normal_staff' else 'リィン杖・S1（演出）'
        tables.setdefault(label,[]).append([int(f+891 if repeat else 2*f+480),f,b[1],a[4],a[4]-f,b[4],b[4]-f])
    from horn_audit import samples as horn
    pairs=[horn(bool(repeat),horn_cycle=b) for b in (False,True)]
    shot_labels=dict(launch='ホルン発射',impact='ホルン着弾',ammo='ホルンS2残弾変化')
    for k in shot_labels.values():tables[k]=[]
    durations={}
    for a,b in zip(*pairs,strict=True):
        k,i,mode,f,pred=b[:5]
        if k in shot_labels:
            tables[shot_labels[k]].append([int(f+891 if repeat else 2*f+480),f,i,a[4],a[4]-f,pred,pred-f])
        elif k=='flight':
            durations[i]=[mode,f,a[4],pred]
        elif k=='after_ammo':durations[i].append(f)
    page=page.replace('DURATIONS',json.dumps(durations))
    flash_sets=[flashes(CE(horn_cycle=b).run_frames()['log'],bool(repeat)) for b in (False,True)]
    for a,b in zip(*flash_sets,strict=True):
        key='清平の発光 '+b[2].split('@')[1]
        table=tables.setdefault(key,[])
        f=b[3]
        table.append([int(f+891 if repeat else 2*f+480),f,len(table)+1,a[4],a[4]-f,b[4],b[4]-f])
    events=[]
    names=dict(ling='リィン',horn='ホルン',soul1='清平',baslin='ベースライン')
    def unit(x):
        if isinstance(x,int):return '敵#'+str(x)
        return names.get(x.split('@')[0],x.split('@')[0])+x[len(x.split('@')[0]):]
    for e in CE().run_frames()['log']:
        k=e['event']
        who=unit(e.get('name',e.get('source','')))
        target=unit(e.get('target',e.get('id','')))
        if k=='attack':
            events.append([e['start'],who+' 攻撃開始 → '+', '.join(map(unit,e['targets']))])
        elif k=='block':events.append([e['frame'],who+' ブロック → '+target])
        elif k in ['launch','impact','ground_impact','kill','death','withdraw','launch_failed','damage','miss','skill','stop']:
            tag=dict(launch='攻撃発生',impact='命中',ground_impact='標的消失後の着弾',kill='撃破',death='死亡',withdraw='撤退',
                     launch_failed='発射失敗',damage='被ダメージ',miss='失中',skill='発動',stop='停止')[k]
            if k=='damage':text=target+' '+tag+'  HP '+str(round(e['hp'],1))+'  ← '+who
            elif k=='launch_failed' and 'scheduled' in e:
                text=who+' 標的消失 → '+', '.join(map(unit,e['targets']))+'（発射予定 '+str(e['scheduled'])+'F）'
            else:text=who+' '+tag+' '+target
            if e.get('full'):text+=' ×'+str(e['rounds'])
            events.append([e['frame'],text])
    sensitivity=[[run(d,s,w) for d in range(-8,9)] for w in (0,1) for s in range(-4,5)]
    if phase_csv:
        with Path(phase_csv).open('w',encoding='utf-8-sig',newline='') as fp:
            writer=csv.DictWriter(fp,fieldnames=sensitivity[0][0])
            writer.writeheader()
            for row in sensitivity:writer.writerows(row)
    path.write_text(page.replace('ROWS',json.dumps(tables,ensure_ascii=False)).replace('EVENTS',json.dumps(sorted(events),ensure_ascii=False)).replace('WINDOWS',json.dumps(sensitivity)),'utf8')

PAGE="""<!doctype html><html lang="ja"><meta charset="utf-8">
<title>CE-6　録画と撃破予測</title>
<style>
body{margin:2% auto;width:95%;background:#101b29;color:#f1f5fa;font:15px system-ui}
main{display:grid;grid-template-columns:minmax(390px,2fr) minmax(390px,1fr);gap:18px}
video{background:#060d15;width:100%;aspect-ratio:16/9}button,input{font:inherit;padding:6px}
button{background:#6ce3d4;color:#062732;border:0;border-radius:5px;cursor:pointer}
table{width:100%;text-align:right;border-collapse:collapse}td,th{padding:5px 9px}
tr:hover,.selected{background:#22516a}tbody tr{cursor:pointer}th{background:#19314b;position:sticky;top:0}
aside{max-height:82vh;overflow:auto}b{color:#6ce3d4}.large{color:#ffbe80}
pre{font:14px/1.6 system-ui;white-space:pre-wrap}small{color:#c3d5e8}
@media(max-width:850px){main{display:block}}
</style><h2>CE-6　ホルン S2 × リィン S1　<b>41撃破・漏れ0</b></h2>
<main><section>録画を選択 <input type=file accept="video/*" id=pick><br>
<small>2026-12-16 16-54-52.mp4 を指定し、表の行をクリックすると実測時刻に移動します。動画は端末内で参照します。</small>
<video muted id=movie preload=metadata></video>
<button onclick="go(f-1)">−1F</button> <button onclick="go(f+1)">＋1F</button>
<button onclick="go(rows[idx][1])">実測</button> <button onclick="go(rows[idx][5])">新予測</button>
<b id=clock></b>
<details style="margin-top:14px;background:#19314b;padding:12px" open>
<summary>ベースライン配置とホルンS2停止の感度分析</summary>
<small>録画とイベント欄は元の自動指揮。以下の変更は試算のみです。</small><br>
<button onclick="go(windows[4][8].deploy)">元の配置へ</button>
<button onclick="go(windows[4][8].impact)">元の着弾へ</button><br>配置
<label>−8F <input style="width:40%;vertical-align:middle" id=delta type=range min=-8 max=8 step=1 value=0> +8F</label>
<br>停止 <label>−4F <input id=phase type=range min=-4 max=4 value=0> +4F</label>
<label><input id=lag type=checkbox> 手動の仮説（弾の移動開始＋1F）</label>
<button onclick="el('phase').value=el('delta').value=0;el('lag').checked=false;showDelta()">戻す</button>
<div id=status style="line-height:1.8"></div>
<small>余裕はマス単位。負の数なら範囲外。境界は仮説を含みます。</small></details>
<p>予測イベント　前後10F</p><pre id=log></pre></section>
<aside><select id=group style="font-size:17px;padding:6px"></select> <b id=stat></b><p>誤差は予測 − 実測（F）</p>
<small>リィンの杖は演出の観測です。2倍速のS1では杖が光る前に弾が見えるため、発射時刻の判定には使えません。</small>
<table><thead><tr><th>番号</th><th>実測</th><th>旧誤差</th><th>新誤差</th><th>新予測</th></tr></thead><tbody id=list></tbody></table>
<p>旧は第5版、新は第6版。橙は1F超。ホルンは一斉射撃を1回として通し番号で照合。発光開始と残弾変化を別々に記録。2倍速の一斉射撃は強い発光を使用。録画60fps、戦闘30fps換算。動画のシークには表示誤差があります。</p></aside></main>
<script>
const tables=ROWS,events=EVENTS,el=id=>document.getElementById(id),v=el('movie');
let rows,idx=0,f=0;
const windows=WINDOWS,durations=DURATIONS;
function showFlight(){
 const shot=rows[idx][2],d=durations[shot];
 if(!d||!el('group').value?.startsWith('ホルン'))return;
 const mode={S2:'S2',normal:'通常',revived:'復活後',volley:'一斉射撃'}[d[0]];
 el('log').textContent='ホルン #'+shot+' '+mode+'　発光から着弾 '+d[1]+'F'+
 (d.length===5?'　残弾変化から '+d[4]+'F':'')+'　飛行予測 '+d[2]+' → '+d[3]+'F\\n'+el('log').textContent;
}
function showDelta(){
 const d=+el('delta').value,s=+el('phase').value,r=windows[4+s+(el('lag').checked?9:0)][d+8],a=r.range_margin,b=r.blast_margin;
 const tag=!r.rounds?'一斉射撃なし':r.impact===null?'未着弾':r.impact+'F着弾　'+r.inside+'体に命中';
 el('status').textContent='配置 '+r.deploy+'F（'+d+'F）　S2停止 '+r.stop+'F（'+s+'F）　停止位置 x='+r.x.toFixed(3)+'　'+tag+
 '　射程の余裕 '+a.toFixed(4)+'　爆発の余裕 '+(b===null?'—':b.toFixed(4))+'　最終 '+r.kills+'撃破 / '+r.leaks+'漏れ';
 el('status').className=r.inside!==3?'large':'';
}
el('phase').oninput=el('lag').oninput=el('delta').oninput=showDelta;showDelta();
function go(t){
 f=Math.max(26,t);
 const i=Math.round(f*2+480);
 if(v.readyState>=1)v.currentTime=(i+.5)/60;
 el('clock').textContent=f+' F　録画 #'+i;
 el('log').textContent=events.filter(e=>Math.abs(e[0]-f)<=10).map(e=>e[0]+' F　'+e[1]).join('\\n');
 showFlight();
}
el('pick').onchange=e=>{if(e.target.files.length){if(v.src)URL.revokeObjectURL(v.src);v.src=URL.createObjectURL(e.target.files[0])}};
v.onloadedmetadata=()=>go(f);
function selectTable(key){
rows=tables[key];el('list').replaceChildren();idx=0;
el('stat').textContent='1F以内 '+rows.filter(r=>Math.abs(r[6])<=1).length+' / '+rows.length;
rows.forEach((r,i)=>{
 const tr=el('list').insertRow();
 for(const j of [2,1,4,6,5]){
 const td=tr.insertCell();td.textContent=r[j]??'—';
 if([4,6].includes(j)&&Math.abs(r[j])>1)td.className='large'
 }
 tr.onclick=()=>{el('list').rows[idx].className='';idx=i;tr.className='selected';go(r[1])}
});
el('list').rows[0].click()
}
for(const key of Object.keys(tables))el('group').add(new Option(key,key));
el('group').onchange=e=>selectTable(e.target.value);
selectTable('撃破')
</script></html>"""
if __name__=='__main__':build(Path(sys.argv[1]),*sys.argv[2:])

