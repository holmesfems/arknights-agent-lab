import cv2 as cv,numpy as np
from pathlib import Path
def edges(path):
    v=cv.VideoCapture(str(path))
    try:
        if (v.get(3),v.get(4),v.get(5))!=(1920,1080,60):raise ValueError(path)
        last=None
        for i in range(10100):
            ok,m=v.read()
            if not ok:raise EOFError(i)
            b,g,r=m[549:552,652:777].mean(0).T
            ammo=int(np.count_nonzero((r>140)&(r>g*1.2)&(r>b*2)))
            def count(t,b,l,r):
                return cv.countNonZero(cv.compare(cv.cvtColor(m[t:b,l:r],cv.COLOR_BGR2GRAY),241,cv.CMP_GE))
            light=count(275,485,740,870)
            cur=(light,light,count(215,725,930,1570),count(575,725,930,1570),ammo)
            if last is not None:
                for kind,x,y,n in zip(('light','strong','blast','lower','ammo'),last,cur,(500,5000,9000,9000,12)):
                    if (abs(x-y)>n if kind=='ammo' else x<n<=y):yield i,kind,x,y
            last=cur
    finally:v.release()

if __name__=='__main__':
    import csv,sys
    with Path(sys.argv[2]).open('w',newline='') as f:
        csv.writer(f).writerows([['image','kind','before','after'],*edges(sys.argv[1])])

