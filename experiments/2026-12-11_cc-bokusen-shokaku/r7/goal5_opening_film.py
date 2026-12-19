"""Run50 JP 60 fps. Review HUD and combat crops from the supplied original."""
from align import OUT,cv,read_fill
import numpy as np
import json,sys
DEST=OUT/'goal5'
SLOTS=[1293,1294,1377,1378]
COST=[2334,2359,2361,2374,2847,2848,2905,2959,3238,3295,3458,3514,3569,3625]
GROUND=[3650,3800,4020,4060,4120,4200,4230,4260,4305,4312,4313,4360]
AIR=[4250,4330,4450,4750,4800,4900,4955,4956,4971,4983,4992,5020]
def main(path):
    cap=cv.VideoCapture(path)
    assert cap.get(5)==60 and cap.get(3)==1920
    results=[]
    for label,indices in [('slot',SLOTS),('cost',COST),('ground',GROUND),('air',AIR)]:
        tiles=[]
        for j in indices:
            cap.set(1,j)
            ok,f=cap.read()
            if not ok:raise ValueError(j)
            cycle=0 if j<4050 else 1
            g=float(read_fill(cv.resize(f,(1600,900))[:,:,::-1],cycle))
            if 4050<=j<4180 or not np.isfinite(g):g=None
            else:g=round(g,3)
            entry=dict(frame=j,group=label,gauge=g)
            if label=='slot':tile=f[738:878,1540:1910]
            if label=='cost':tile=np.hstack((f[348:538,1190:1450],f[660:850,1740:1920]))
            if label=='ground':
                tile=cv.resize(f[330:736,880:1430],(385,284))
                b,green,r=f[595:604,920:1330].astype(int).transpose(2,0,1)
                mask=((r-b>70)&(r>125)&(green<155)&(green>50)).sum(0)>=3
                entry['orange_segments']=[int(z-a) for a,z in np.where(np.diff(np.r_[0,mask,0]))[0].reshape(-1,2) if z-a>=5]
            if label=='air':
                tile=cv.resize(f[270:880,1220:1780],(350,381))
                b,green,r=f[502:508,1564:1678].astype(int).transpose(2,0,1)
                entry['orange_px']=float(np.median(((r>b+70)&(green<155)&(r>125)).sum(1)))
            tile=cv.copyMakeBorder(tile,36,0,0,0,cv.BORDER_CONSTANT)
            tile[:36,:88]=cv.resize(f[18:73,805:934],(88,36))
            cv.putText(tile,f'f{j}  '+(f'~{g:.2f}s' if g is not None else 'stamp'),(97,24),0,.6,(0,255,255))
            tiles.append(tile);results.append(entry)
        cols=2 if label in ('slot','cost') else 4
        sheet=np.vstack([np.hstack(tiles[i:i+cols]) for i in range(0,len(tiles),cols)])
        assert cv.imwrite(str(DEST/f'opening_{label}.jpg'),sheet)
    (DEST/'opening_film.json').write_text(json.dumps(results,indent=2),'utf8')
    cap.release()
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else 'F:/home/videos/2026-12-11 19-09-12.mp4')
