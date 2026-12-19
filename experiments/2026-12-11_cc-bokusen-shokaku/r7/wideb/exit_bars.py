"""Track the frontmost orange bars on the top row, in recording coordinates."""
from live_fall import FILM,cv2,np,csv,json

def track(k,start,end):
    f=FILM/f'G3A{k}'
    with (f/'battle.frames.csv').open(encoding='utf-8-sig') as file:
        ts=np.array([float(r['elapsed_sec']) for r in csv.DictReader(file)])
    v=cv2.VideoCapture(str(f/'battle.mp4'))
    lo,hi=np.searchsorted(ts,[start,end])
    v.set(1,int(lo))
    rows=[]
    for i in range(lo,hi):
        ok,img=v.read()
        if not ok:break
        b,g,r=cv2.split(img[135:270,530:950].astype('int16'))
        mask=((r>130)&(r>g*1.55)&(g>b*1.3)&(g>55)).astype('uint8')
        mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((3,10),np.uint8))
        stats=cv2.connectedComponentsWithStats(mask)[2][1:]
        bars=sorted([[int(y+135),int(x+530),int(w),int(h)] for x,y,w,h,n in stats
                     if 3<=h<=12 and w>=14 and n>=.64*w*h])
        rows.append([round(float(ts[i]),3),bars])
    v.release()
    (f/'topbars.json').write_text(json.dumps(rows))
    return rows

if __name__=='__main__':
    import sys
    for arg in sys.argv[1:]:
        k,a,b=arg.split(',')
        for t,bars in track(k,float(a),float(b))[::12]:
            print(k,t,bars[:3])
