"""把渲染原图调成样图的色调，压成网页用的 webp，并记录每张图在画面坐标里的位置。"""
import re,sys,json,os,glob
import numpy as np
from PIL import Image
OUT='render/out/'; DST='web/assets/'; CX,CY,FW=11.0,6.3,28.4
def shots():
    d={}
    for f in sorted(glob.glob(OUT+'*.log'),key=os.path.getmtime):
        for m in re.finditer(r'SHOT (\S+) px=\((\d+),(\d+),(\d+),(\d+)\) size=\d+x\d+(?: fw=(\d+) fh=(\d+))?',open(f).read()):
            n,l,t,r,b,fw,fh=m.groups(); fw=int(fw or 3240); fh=int(fh or round(fw*2676/1236)); p=fw/FW
            X=lambda x:(int(x)-fw/2)/p+CX; Y=lambda y:CY-(int(y)-fh/2)/p
            d[os.path.splitext(os.path.basename(n))[0]]=[X(l),Y(b),X(r),Y(t)]
    return d
def grade(a):
    """the exact grade of the approved sample"""
    lin=np.clip(a,0,1)**2.2*np.array([1.13,1.085,1.02],np.float32); g=np.clip(lin,0,1)**(1/2.2)
    return np.clip(np.where(g>.80,.80+(1-np.exp(-(g-.80)/.17))*.17,g),0,1)
def load(n):
    im=Image.open(OUT+n+'.png'); al=im.getchannel('A') if im.mode in('RGBA','RGBa') else None
    return np.asarray(im.convert('RGB')).astype(np.float32)/255,(np.asarray(al).astype(np.float32)/255 if al is not None else None)
def save(name,rgb,alpha=None,q=82,aq=88):
    os.makedirs(DST,exist_ok=True); u=(np.clip(rgb,0,1)*255+.5).astype(np.uint8)
    im=Image.fromarray(u) if alpha is None else Image.fromarray(np.dstack([u,(np.clip(alpha,0,1)*255+.5).astype(np.uint8)]),'RGBA')
    im.save(DST+name+'.webp',quality=q,method=6,**({'alpha_quality':aq} if alpha is not None else {})); return os.path.getsize(DST+name+'.webp')
def manifest(upd):
    p=DST+'manifest.json'; m=json.load(open(p)) if os.path.exists(p) else {}
    m.update(upd); json.dump(m,open(p,'w'),indent=0,sort_keys=True)
