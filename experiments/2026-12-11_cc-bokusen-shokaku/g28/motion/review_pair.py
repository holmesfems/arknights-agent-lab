"""Export two switchable models per recording, sharing the same local JPEGs."""
from chain_panel import Path,sys,f,conditional,main,dump,tempfile
from viewer import panel

def export(folder,k):
    panel.OUT=folder.resolve()/"frames"
    panel.OUT.mkdir(parents=True,exist_ok=True)
    path,=[p for p in f.PANELS.values() if k in f.ev.observations(p)]
    p=conditional(f.plan_for(path,k),k,"not_before")
    names={"current":"direct-contact3","earlier":"direct-local-bounce-transition"}
    for tag,mode in names.items():
        dest=folder/f"{k}-{tag}.html"
        if dest.exists():raise FileExistsError(dest)
        with tempfile.TemporaryDirectory() as temp:
            plan=Path(temp)/(k+" "+mode+".json")
            dump(plan,p)
            main(plan,k,174,mode,str(dest))
        page=dest.read_text("utf8").replace((panel.OUT/k).as_uri(),"frames/"+k)
        other="earlier" if tag=="current" else "current"
        alt="従来モデルへ" if tag=="current" else "検証モデルへ"
        page=page.replace('<span id="jumps">',f'<button id="version">{alt}</button><span id="jumps">')
        page=page.replace("if(D.preset)for",f"""
$('version').onclick=()=>location.href='{k}-{other}.html#'+fmt(F[i].t);
for(const [s,t] of [['冒頭',0],['ウァン入場',15.733],['S2終了',58.433],['イネス標的',71.27],['HP比較',81.933],['麻痺',95],['跳躍',106.1],['終盤',136]]){{
 const b=document.createElement('button');b.textContent=s;b.onclick=()=>seek(frame(t));$('jumps').append(b)
}}
if(D.preset)for""").replace("D.preset?173.6:0","D.preset?173.6:81.933")
        page=page.replace("補正は停止中を除く録画フレーム単位。","補正はゲーム内1F単位。操作ログの再同期により数Fずれる場合があります。")
        dest.write_text(page,"utf8")
if __name__=="__main__":export(Path(sys.argv[1]),sys.argv[2])

