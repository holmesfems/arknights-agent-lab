const el=id=>document.getElementById(id), slider=el('time'), mode=el('lab')
const names={G2:'Goal 2',A:'A　Goal 2.5',B:'B　人間判定',C:'C　開封前',plus:'C+　旧解釈・書字対応',P:'P　PRTS照合',Q:'Q　最新・財を迂回',F:'F　棄却済・財浮上'}
for(const id of ['left','right']){
 el(id).innerHTML=Object.entries(names).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('')
 el(id).value=id==='left'?'A':'Q'
 el(id).onchange=draw
}
const X=x=>45+55*x,Y=y=>40+55*(1+y)
function board(run,n){
 const [t,k,dp,slots,enemies,allies,glyphs]=run.frames[n]
 let svg='<svg viewBox="0 0 600 413" xmlns="http://www.w3.org/2000/svg" font-family="system-ui" font-size="14" text-anchor="middle">'
 function label(x,y,v,color){svg+='<text x="'+X(x)+'" y="'+(Y(y)+5)+'" fill="'+color+'">'+v+'</text>'}
 for(let x=0;x<10;x++)for(let y=-1;y<6;y++){
  const g=glyphs.find(a=>a[0]===x&&a[1]===y),base=(x===4&&y===-1)||(x===3&&y===5)
  svg+='<rect x="'+(X(x)-26)+'" y="'+(Y(y)-26)+'" width="52" height="52" rx="3" fill="'+(base?'#325999':g?'#383533':'#1e3042')+'"/>'
  if(x===0)label(-.64,y,y,'#95aabd')
  if(y===-1)label(x,-1.56,x,'#95aabd')
  if(g)label(x,y,({Empty:'×',Fish:'魚',Fortune:'財',Highland:'山',Camp:'兵'})[g[2]]||'', '#ae926c')
  if(base)label(x,y,'防衛','#bccfeb')
 }
 for(const [name,x,y] of allies)label(x,y+.31,name.startsWith('彷徨')?'檻':name.slice(0,3),'#b4d8ff')
 let list=[]
 for(const [i,name,x,y,hidden,block,hp,nerve,para] of enemies){
  const fish=name==='浪裏玄跳',color=fish?'#6de4d5':'#e48872'
  if(fish){
   const trail=run.frames.slice(Math.max(0,n-60),n+1).map(f=>f[4].find(e=>e[0]===i)).filter(Boolean)
   svg+='<polyline fill="none" stroke="#75d7c6" stroke-width="2" opacity=".65" points="'+trail.map(e=>X(e[2])+','+Y(e[3])).join(' ')+'"/>'
   list.push('#'+i+'　('+x+', '+y+')　'+(hidden?'潜行':block||'移動可')+'　HP '+hp+'　神経 '+(nerve??'—')+'　麻痺 '+(para??'—'))
  }
  if(x>9.55||y>5.5||x<-.5)continue
  svg+='<circle cx="'+X(x)+'" cy="'+Y(y)+'" r="'+(fish?13:6)+'" fill="'+(hidden?'#14202d':color)+'" stroke="'+(block?'#ffd36e':color)+'" stroke-width="2"/>'
  if(fish)label(x,y,i,hidden?color:'#10212e')
 }
 const err=run.error,leak=run.leak
 return '<div class="bar"><b>'+k+'/57　DP '+dp+'　残枠 '+slots+'</b><span>初侵入 '+(leak?leak.t+'秒 #'+leak.id:'なし')+'</span></div><div class="warn">'+(err&&err.t<=t?'不成立　'+err.t+'秒　'+err.reason:'')+(leak&&leak.t<=t?'　侵入後':'')+'</div>'+svg+'</svg><div class="strip">'+list.join('<br>')+'</div><hr><aside>'+run.stamps.filter(e=>e.t<=t).slice(-4).map(e=>e.t.toFixed(2)+'　#'+(e.id??'操作')+' '+e.op+' '+(e.pos||'')).join('<br>')+'</aside>'
}
function draw(){
 const lab=mode.value,d=archive[lab],t=Number(slider.value),n=Math.round(5*t)
 const [f,s]=d.clock.reduce((a,b)=>Math.abs(b[1]-t)<=Math.abs(a[1]-t)?b:a)
 el('clock').textContent=t.toFixed(1)+' s'
 el('frame').src='sync/'+lab+'-'+f+'.jpg'
 el('stamp').textContent=lab+'　f'+f+'　約'+s.toFixed(2)+'秒　差 '+(s-t).toFixed(2)+'秒'
 el('story').textContent=t<46?'初期の飛行3体に5投目が届くか。書字と盗字の開始時刻にも注目。':t<110?'挟潮・来が書いた「兵」を、後続の雲中墨賊・蝕が盗めるか。':t<133?(lab==='D02'?'119.7秒の撤退先は右。直前には魚を含む5体が捕捉されたとの判定。':'122秒付近、右の檻に魚。水影がコピー操作まで残るか。'):t<152?'上隣が占有されたとき、灯籠の上から左へ浮上。左に出た魚と侵入魚の同一性は未確定。':(lab==='D02'?'154秒頃に上段へ出た魚が169.37秒に侵入。後続の魚とは別。':'侵入はf2044。153秒付近の時計飛びに注意。')
 el('a').innerHTML=board(d[el('left').value],n)
 el('b').innerHTML=board(d[el('right').value],n)
}
function jump(t){slider.value=Math.max(0,Math.min(180,t));draw()}
let timer
el('play').onclick=()=>{if(timer){clearInterval(timer);timer=null;el('play').textContent='再生'}else{timer=setInterval(()=>{jump(+slider.value+.2);if(+slider.value>=180)el('play').onclick()},200);el('play').textContent='停止'}}
el('prev').onclick=()=>jump(+slider.value-.2)
el('next').onclick=()=>jump(+slider.value+.2)
el('jumps').innerHTML=[.2,38.4,113.6,119.6,122,135.8,145.2,145.8,154,156.8,169.4].map(x=>'<button onclick="jump('+x+')">'+x+'</button>').join(' ')
slider.oninput=mode.onchange=draw
draw()


