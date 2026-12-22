"""把渲染原图调成样图的色调，压成网页用的 webp，并记录每张图在画面坐标里的位置。"""
import re,sys,json,os,glob
import numpy as np
from PIL import Image
OUT='render/out/'; DST='web/assets/'; CX,CY,FW=11.0,6.3,28.4
# 每张图渲染时整个画面的宽度（像素）；没写的都是 3240
WIDTH={'base_day':1440,'tree_day':1440,'night':1440,'parcel':1440,'opened':1440,'parcel_1236':1236,'pull_':1236,'open_':1236}
def width(n): return WIDTH.get(n) or next((v for k,v in WIDTH.items() if k.endswith('_') and n.startswith(k)),3240)
def shots():
    d={}
    for f in sorted(glob.glob(OUT+'*.log'),key=os.path.getmtime):
        for m in re.finditer(r'SHOT (\S+) px=\((-?\d+),(\d+),(\d+),(\d+)\)',open(f).read()):
            n,l,t,r,b=m.groups(); n=os.path.splitext(os.path.basename(n))[0]; fw=width(n); fh=int(round(fw*2676/1236)); p=fw/FW
            X=lambda x:(int(x)-fw/2)/p+CX; Y=lambda y:CY-(int(y)-fh/2)/p
            d[n]=[X(l),Y(b),X(r),Y(t)]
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
# ---------------------------------------------------------------- everything the page needs
from scipy.ndimage import gaussian_filter as gf, binary_dilation as bd, label, sum as ndsum
S=None
def fresh(name,*src):
    """convert again only if a render is newer than the webp"""
    d=DST+name+'.webp'; t=os.path.getmtime(d) if os.path.exists(d) else 0; return all(os.path.exists(OUT+x+'.png') for x in src) and (name not in meta or any(os.path.getmtime(OUT+x+'.png')>t for x in src))
META=DST+'meta.json'; meta=json.load(open(META)) if os.path.exists(META) else {}
def note(name,rect,a=0,m=0): meta[name]={'r':[round(float(v),4) for v in rect],'a':a,'m':m}
def crop(rgb,rect,box):
    """cut a box (picture coordinates) out of a picture; snaps to whole pixels"""
    h,w=rgb.shape[:2]; px=(rect[2]-rect[0])/w; l=max(0,int(round((box[0]-rect[0])/px))); r=min(w,int(round((box[2]-rect[0])/px))); t=max(0,int(round((rect[3]-box[3])/px))); b=min(h,int(round((rect[3]-box[1])/px)))
    return rgb[t:b,l:r],[rect[0]+l*px,rect[3]-b*px,rect[0]+r*px,rect[3]-t*px]
def plain(name,src=None,q=80,box=None,m=0):
    src=src or name
    if src not in S or not fresh(name,src): return
    a,_=load(src); r=S[src]; a=grade(a)
    if box: a,r=crop(a,r,box)
    save(name,a,q=q); note(name,r,0,m)
def sprite(name,q=88):
    if name not in S or not fresh(name,name): return
    a,al=load(name); g=grade(np.where(al[...,None]>0,a,0)); save(name,g,al,q=q); note(name,S[name],1)
def mask(name):
    """which pixels are yarn lying in front of the needle"""
    if name not in S or not fresh(name,name): return
    al=load(name)[1]; save(name,np.repeat(al[...,None],3,2).astype(np.float32),q=62); note(name,S[name])
def shade(name,src,dx=.20,dy=-.26,blur=.085,step=4):
    """soft contact shadow of a needle tip: its outline moved away from the lamp and blurred"""
    if src not in S or not fresh(name,src): return
    al=load(src)[1]; r=S[src]; px=(r[2]-r[0])/al.shape[1]; al=al[:,:]; pad=int(.6/px); al=np.pad(al,((0,pad),(0,pad)),mode='edge' if False else 'constant')
    if al[:,:4].max()>.5: al=np.pad(al,((0,0),(pad,0)),mode='edge'); x0=r[0]-pad*px
    else: x0=r[0]
    if load(src)[1][:,-4:].max()>.5: al[:,-pad:]=al[:,-pad-1][:,None]
    al=gf(al,blur/px)[::step,::step]; h,w=al.shape; p=px*step; save(name,np.zeros((h,w,3),np.float32),al,q=60,aq=80); note(name,[x0+dx,r[3]+dy-h*p,x0+dx+w*p,r[3]+dy],1)
def patch(name,src,clean,q=74,box=None,thr=4.5,grow=3,fade=None):
    """only the part of a picture that differs from the clean plate, with a soft edge"""
    if src not in S or clean not in S or not fresh(name,src,clean): return
    a=grade(load(src)[0]); b,r=plate(clean,S[src],a)
    if box: a,r2=crop(a,r,box); b,_=crop(b,r,box); r=r2
    d=np.abs(a-b).max(2)*255; k=gf(d,1.3)>thr; lb,n=label(k)
    if n: sz=ndsum(k,lb,np.arange(1,n+1)); k=np.isin(lb,np.nonzero(sz>90)[0]+1)
    k=bd(k,iterations=grow); al=np.clip(gf(k.astype(np.float32),1.6)*1.25-.12,0,1)
    if fade: 
        y=np.linspace(r[3],r[1],a.shape[0])[:,None]; al=al*np.clip((y-fade[0])/(fade[1]-fade[0]),0,1)
    ys,xs=np.nonzero(al>0)
    if len(ys)==0: return
    t,bm,l,rt=ys.min(),ys.max()+1,xs.min(),xs.max()+1; px=(r[2]-r[0])/a.shape[1]; a=a[t:bm,l:rt]; al=al[t:bm,l:rt]; r=[r[0]+l*px,r[3]-bm*px,r[0]+rt*px,r[3]-t*px]
    save(name,np.where(al[...,None]>0,a,0),al,q=q,aq=80); note(name,r,1)
def steady(prefix,q=76,tol=2.0):
    """a run of whole frames. Whatever has not really changed since the frame before is taken over from it, and the whole picture is
    compressed evenly, so that cloth at rest does not shimmer. All frames are done again when one of them is new"""
    import subprocess,shutil; names=sorted(n for n in S if n.startswith(prefix) and os.path.exists(OUT+n+'.png') and os.path.getsize(OUT+n+'.png'))
    if not any(fresh(n,n) for n in names): return
    prev=None; tmp=OUT+'_steady.png'
    for n in names:
        a=grade(load(n)[0]); a=a if prev is None else np.where((np.abs(a-prev).max(2)*255<tol)[...,None],prev,a); prev=a; im=Image.fromarray((a*255+.5).astype(np.uint8))
        if shutil.which('cwebp'): im.save(tmp,compress_level=1); subprocess.run(['cwebp','-quiet','-m','6','-q',str(q),'-segments','1','-sns','0',tmp,'-o',DST+n+'.webp'],check=True)
        else: im.save(DST+n+'.webp',quality=q,method=6)
        note(n,S[n])
    if os.path.exists(tmp): os.remove(tmp)
_pl={}
def plate(clean,r,a):
    """the matching part of the clean plate. The renderer may round a crop by one pixel, so find the exact place by comparing the background"""
    if clean not in _pl: _pl[clean]=grade(load(clean)[0])
    P=_pl[clean]; R=S[clean]; H,W=P.shape[:2]; h,w=a.shape[:2]; px=(R[2]-R[0])/W; l0,t0=int(round((r[0]-R[0])/px)),int(round((R[3]-r[3])/px)); best=None
    for dx in (0,-1,1):
        for dy in (0,-1,1):
            l,t=l0+dx,t0+dy
            if l<0 or t<0 or l+w>W or t+h>H: continue
            q=float(np.percentile(np.abs(a-P[t:t+h,l:l+w]).max(2),35))
            if best is None or q<best[0]-1e-6: best=(q,l,t)
    q,l,t=best; return P[t:t+h,l:l+w],[R[0]+l*px,R[3]-(t+h)*px,R[0]+(l+w)*px,R[3]-t*px]
def main():
    global S; S=shots(); os.makedirs(DST,exist_ok=True)
    # close-up: rows, finished rows, bare linen, needles, yarn
    for j in range(1,40):
        n=f'strip_{j:02d}'; yb=(j-1)*.72; plain(n,q=79,box=(4.4,yb-1.15 if j>2 else yb-2.6,15.6,yb+2.6))
    for j in range(1,41): mask(f'mask_{j:02d}')
    plain('strip_00',q=80,box=(4.4,-1.6,15.6,2.42)); plain('strip_00b',q=80,box=(4.4,-1.6,15.6,2.42))
    for i in range(6): plain(f'full_{i}',q=78,m=1)
    if all(f'full_{i}' in S for i in (4,5)) and fresh('strip_40','full_4','full_5'):
        a=grade(load('full_4')[0]); b=grade(load('full_5')[0]); ra,rb=S['full_4'],S['full_5']; px=(ra[2]-ra[0])/a.shape[1]; k=int(round((rb[1]-ra[3])/px)); assert k<=0; j=np.concatenate([b[:b.shape[0]+k],a]); yb=39*.72; c,r=crop(j,[ra[0],ra[1],ra[2],rb[3]],(4.4,yb-1.15,15.6,yb+2.6)); save('strip_40',c,q=79); note('strip_40',r)
    if 'linen_hi' in S and fresh('linen_a','linen_hi'):
        g=grade(load('linen_hi')[0]); r=S['linen_hi']; h=g.shape[0]; m=h//2; ym=r[3]-(r[3]-r[1])*m/h; save('linen_a',g[:m],q=76); note('linen_a',[r[0],ym,r[2],r[3]]); save('linen_b',g[m:],q=76); note('linen_b',[r[0],r[1],r[2],ym])
    for n in ('tip_r','tip_l','strand_h','strand_l'): sprite(n)
    shade('shade_r','tip_r'); shade('shade_l','tip_l')
    patch('hitch','strip_00','strip_00b',q=88,box=(7.6,-.42,12.2,2.0),thr=3.5,fade=(-.40,-.12))
    # opening
    plain('parcel',q=92,m=1); plain('opened',q=90,m=1)      # 停留最久的几张压得轻一些
    for f in sorted(glob.glob(OUT+'pull_*.png')): n=os.path.splitext(os.path.basename(f))[0]; patch(n,n,'parcel_1236',q=72)
    steady('open_')
    # reveal and ending
    patch('tree','tree_day','base_day',q=92,thr=7,grow=2); plain('base_day',q=92,m=1); plain('night',q=92,m=1)
    json.dump(meta,open(META,'w'),indent=0,sort_keys=True)
    sz={}
    for f in glob.glob(DST+'*.webp'): k=re.sub(r'_?\d+b?$','',os.path.splitext(os.path.basename(f))[0]); sz[k]=sz.get(k,0)+os.path.getsize(f)
    print({k:round(v/1e6,2) for k,v in sorted(sz.items())},'MB, all',round(sum(sz.values())/1e6,1))
if __name__=='__main__': main()
