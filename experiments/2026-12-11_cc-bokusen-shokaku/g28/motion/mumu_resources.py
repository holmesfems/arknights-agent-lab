"""Read-only reader for the MuMu 15 VDI layout. Use only while stopped."""
import json
from baked_events import Baked
import struct as s,os
from pathlib import Path
def raw(off,n):
 r=bytearray()
 while n:
    b,j=divmod(off,B)
    p=blocks[b]
    count=min(n,B-j)
    if p>=0xfffffffe:r.extend(bytes(count))
    else:
        assert p<used
        f.seek(base+p*B+j)
        data=f.read(count)
        if len(data)!=count:raise ValueError("short")
        r.extend(data)
    off+=count;n-=count
 return bytes(r)
def u(x,o=0):return s.unpack_from('<I',x,o)[0]
def w(x,o=0):return s.unpack_from('<H',x,o)[0]
def read(o,n):return raw(o+off,n)
def open_image(path):
 global f,base,size,B,blocks,used,off,sb,bs
 f=Path(path).open('rb')
 h=f.read(512)
 if h[64:68]!=b"\x7f\x10\xda\xbe":raise ValueError("not VDI")
 start,base=s.unpack_from("<II",h,340)
 size,B,extra,n,used=s.unpack_from('<QIIII',h,368)
 if extra or not B or n>4000000:raise ValueError("unexpected VDI layout")
 f.seek(start)
 blocks=s.unpack('<%dI'%n,f.read(n*4))
 off=u(raw(446+32,16),8)*512
 sb=read(1024,1024)
 if w(sb,56)!=0xef53 or u(sb,24)!=2:raise ValueError("expected ext4, 4 KiB")
 bs=4096
def inode(i):
 g,k=divmod(i-1,u(sb,40))
 desc=max(32,w(sb,254))
 gd=read(bs+g*desc,desc)
 tab=u(gd,8)+((u(gd,40)<<32) if desc>=64 else 0)
 return read(tab*bs+k*w(sb,88),w(sb,88))
def ext(a):
 assert w(a)==0xf30a
 for j in range(12,12+w(a,2)*12,12):
    if w(a,6):yield from ext(read((u(a,j+4)+(w(a,j+8)<<32))*bs,bs))
    else:yield u(a,j),w(a,j+4),u(a,j+8)+(w(a,j+6)<<32)
def content(i,limit=32<<20):
 ino=inode(i)
 assert not u(ino,32)&0x800
 size=u(ino,4)+(u(ino,108)<<32)
 if size>limit:raise ValueError(size)
 out=bytearray(size)
 for j,n,p in ext(ino[40:100]):
    if n>32768:continue
    length=min(size-j*bs,n*bs)
    if length>0:out[j*bs:j*bs+length]=read(p*bs,length)
 return bytes(out)
def ls(i):
 a=content(i)
 j=0;d={}
 while j<len(a):
    n=w(a,j+4)
    if n<8:raise ValueError("bad directory")
    if u(a,j):d[a[j+8:j+8+a[j+6]].decode('utf8','replace')]=u(a,j)
    j+=n
 return d
def lookup(path):
 if not path.startswith(tuple("media/0/Android/data/"+pkg+"/files/Bundles/" for pkg in ("com.hypergryph.arknights","com.YoStarJP.Arknights"))) or ".." in path:raise ValueError("not a game bundle")
 i=2
 for n in path.strip('/').split('/'):i=ls(i)[n]
 return i

class Index(Baked):
 def __init__(self,pkg='com.hypergryph.arknights'):
    self.root='media/0/Android/data/'+pkg+'/files/Bundles/'
    self.man=json.loads(content(lookup(self.root+'hot_update_list.json')))
    self.d=next(content(i,128<<20) for n,i in ls(lookup(self.root)).items() if n.endswith('.idx'))
    self.top=self.ptr(128)
 def cols(self,t):
    v=t-self.num(t);return [t+w(self.d,j) if w(self.d,j) else None for j in range(v+4,v+w(self.d,v),2)]

def locate(b,keys):
    names=[b.string(b.field(b.ptr(x),0)) for x in b.vector(b.field(b.top,1))]
    for x in b.vector(b.field(b.top,2)):
        t=b.ptr(x)
        key=b.string(b.field(t,0))
        if not any(s in key for s in keys):continue
        c=b.cols(t)
        idx=b.num(c[1]) if len(c)>1 and c[1] else 0
        ab=names[idx]
        try:i=lookup(b.root+ab)
        except KeyError:i=None
        yield key,ab,i


