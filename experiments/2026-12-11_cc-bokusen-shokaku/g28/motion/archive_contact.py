"""Secondary visual audit on the same preselected films as archive_g3."""
import sys
sys.path.insert(0,"g28/motion")
from archive_g3 import read,ROOT,dump,Path,MODES
from archive_scores import distribution
from counter_wave import window,cv
from measure_s3 import trial

def signals(im):
    small=cv.resize(im,(960,540))
    jpg=cv.imencode(".jpg",small,[cv.IMWRITE_JPEG_QUALITY,88])[1]
    img=cv.imdecode(jpg,1)
    def signal(roi):
        b,g,r=roi.astype(int).transpose(2,0,1)
        return int(((b>222)&(g>148)&(r>165)&(b>g+12)).sum())
    return signal(img[125:162,428:462]),signal(img[65:128,483:654])

def cues(rows):
    marks=[]
    for t,i,_,(a,b) in rows:
        if not 38.9<t<43.5:continue
        if a>=300 and (not marks or t-marks[-1]["cast"]>.65):
            marks.append(dict(cast=t,frame=i))
        if marks and b>=200 and .05<t-marks[-1]["cast"]<.5 and "contact" not in marks[-1]:
            marks[-1].update(contact=t,end=i)
    return marks

def measure(k,p):
    marks=cues(window(k,"stone5",signals)+window(k,"stone6",signals))
    row=dict(observed=marks)
    for mode in MODES:
        shots=trial(p,mode)
        for x,y in zip(shots,marks):
            x["cast_error"]=round((x["start"]-y["cast"])*30,3)
            if "contact" in y and "impact" in x:
                x["impact_error"]=round((x["impact"]-y["contact"])*30,3)
                x["upper"]=abs(x["position"][1])<.5
        row[mode]=shots
    return row

if __name__=="__main__":
    data=read(Path(sys.argv[1]))
    out={}
    for key in read(Path(sys.argv[2]))["visual"]:
        if "plan" not in data[key] or data[key]["end"]<44:continue
        out[key]=measure(key,data[key]["plan"])
        print(key,len(out[key]["observed"]),flush=True)
    for m in MODES:
        xs=[x for row in out.values() for x in row[m] if "impact_error"in x]
        print(m,len(xs),sum(x["upper"] for x in xs),distribution([x["impact_error"] for x in xs]))
    dump(Path(sys.argv[3]),out)


