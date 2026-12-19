"""Short comparison windows at the third counted kill."""
import sys,base64,tempfile
sys.path.insert(0,"g28/motion")
from archive_g3 import Path,read,dump
from counter_wave import window,cv
from viewer import main

def export(inputs,targets,k,dest):
    case=read(Path(inputs))[k]
    data=read(Path(targets))[k]
    focus=data["third"][0]
    clock=[]
    images={}
    for t,i,_,im in window(k,"stone5",lambda im:cv.resize(im,(960,540))):
        if 37.8<=t<=40.2:
            ok,jpg=cv.imencode(".jpg",im,[cv.IMWRITE_JPEG_QUALITY,88])
            if not ok:raise ValueError(i)
            clock.append([t,i,i/30])
            images[i]="data:image/jpeg;base64,"+base64.b64encode(jpg).decode("ascii")
    with tempfile.TemporaryDirectory() as directory:
        plan=Path(directory)/(k+".json")
        dump(plan,case["plan"])
        for mode in ("direct-tile","direct-local-expose"):
            path=Path(dest)/(k+"-"+mode+".html")
            if path.exists():raise FileExistsError(path)
            marks=[["録画 3体目",focus],["予測 3体目",data[mode]["kill"]["t"]]]
            for name,pair in data["contacts"][0].items():
                marks.append(["録画 発光 "+name,pair[0]])
            main(plan,k,40.3,mode,str(path),window=dict(images=images,clock=clock,marks=marks,focus=focus))
            html=path.read_text("utf8").replace("録画8fps。補正はゲーム内1F単位。HPバーの消失は退場の推定。",
                "録画の再生区間をゲーム時刻に同期。補正はゲーム内1F単位。発光位置は標的の推定。")
            path.write_text(html,"utf8")

if __name__=="__main__":
    export(*sys.argv[1:])

