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
KEEP=.8                                                           # 亮部的细节保留多少：0 和样图的压法完全一样
def grade(a,fw=None):
    """the exact grade of the approved sample. It presses the brightest part together, and with it the fibres of the white wool:
    given the width of the whole frame (fw), the fine detail that was lost there is put back; colour and overall brightness stay as they are"""
    lin=np.clip(a,0,1)**2.2*np.array([1.13,1.085,1.02],np.float32); g=np.clip(lin,0,1)**(1/2.2)
    c=lambda v: np.where(v>.80,.80+(1-np.exp(-(v-.80)/.17))*.17,v); o=np.clip(c(g),0,1)
    if not fw: return o
    L=g.max(2); s=max(1.2,5*fw/3240); m=gf(L,s); v=gf(L*L,s)-m*m; k=v/(v+.0025); base=gf(k,s)*L+gf(m-k*m,s); d=L-base       # base: the light without the fibres (edges kept)
    sl=np.where(base>.80,np.exp(-(base-.80)/.17),1.); w=np.clip((base-.72)/.10,0,1); t=c(L)*(1-w)+w*np.clip(c(base)+d*(sl+(1-sl)*KEEP),0,.985)
    return np.clip(o*(t/np.maximum(c(L),1e-4))[...,None],0,1)
def load(n):
    im=Image.open(OUT+n+'.png'); al=im.getchannel('A') if im.mode in('RGBA','RGBa') else None
    return np.asarray(im.convert('RGB')).astype(np.float32)/255,(np.asarray(al).astype(np.float32)/255 if al is not None else None)
def save(name,rgb,alpha=None,q=82,aq=88):
    os.makedirs(DST,exist_ok=True); u=(np.clip(rgb,0,1)*255+.5).astype(np.uint8)
    im=Image.fromarray(u) if alpha is None else Image.fromarray(np.dstack([u,(np.clip(alpha,0,1)*255+.5).astype(np.uint8)]),'RGBA')
    im.save(DST+name+'.webp',quality=q,method=6,**({'alpha_quality':aq} if alpha is not None else {})); return os.path.getsize(DST+name+'.webp')
# ---------------------------------------------------------------- everything the page needs
from scipy.ndimage import gaussian_filter as gf, binary_dilation as bd, label, sum as ndsum, shift as nshift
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
def onto(a,ra,r,shape):
    """a picture (rect ra) laid onto the pixels of another one (rect r); both have the same scale"""
    H,W=shape; px=(r[2]-r[0])/W; l=int(round((ra[0]-r[0])/px)); t=int(round((r[3]-ra[3])/px)); h,w=a.shape[:2]; o=np.zeros((H,W)+a.shape[2:],np.float32); y0,x0,y1,x1=max(0,t),max(0,l),min(H,t+h),min(W,l+w); o[y0:y1,x0:x1]=a[y0-t:y1-t,x0-l:x1-l]; return o
def needle_clean(a,name,j):
    """the dark specks in the grain of the needle look like pores from close by. dash_XX says where they are and how deep; they are evened out
    where the needle shows between the stitches (mask_XX = yarn in front). How much a speck darkens depends on how bright the place is: measured from the picture itself"""
    if f'dash_{j:02d}' not in S or f'mask_{j:02d}' not in S: return a
    r=S[name]; im=np.asarray(Image.open(OUT+f'dash_{j:02d}.png').convert('RGBA')).astype(np.float32)/255; D=onto(im,S[f'dash_{j:02d}'],r,a.shape[:2]); M=onto(load(f'mask_{j:02d}')[1],S[f'mask_{j:02d}'],r,a.shape[:2]); rm=S[f'mask_{j:02d}']; X=np.linspace(r[0],r[2],a.shape[1]); inside=((X>rm[0]+.05)&(X<rm[2]-.05)).astype(np.float32)[None]
    on=D[...,3]; vis=((on>.98)&(M<.02)&(inside>0)).astype(np.float32); k=gf(vis,5)+1e-6; ok=(vis>0)&(k>.6); flat=lambda v: v-gf(v*vis,5)/k; q=np.log(1-.75*np.clip(1-D[...,:3],0,1)); y=np.log(np.clip(a,2e-3,1)); hy=np.stack([flat(y[...,c]) for c in range(3)],2)
    def at(dy,dx): h=np.stack([flat(nshift(q[...,c],(dy,dx),order=1,mode='nearest')) for c in range(3)],2); return float(np.corrcoef(h[ok].ravel(),hy[ok].ravel())[0,1]),h
    _,dy,dx=max((at(dy,dx)[0],dy,dx) for dy in np.arange(-1.25,1.3,.25) for dx in (-.25,0,.25)); h=at(dy,dx)[1]; B=np.linspace(.06,.94,8); o=a.copy()
    for c in range(3):
        b=gf(a[...,c]*vis,5)/k; e=[(h[...,c][u]*hy[...,c][u]).sum()/((h[...,c][u]**2).sum()+.02) if (u:=ok&(np.abs(b-x)<.10)).sum()>150 else np.nan for x in B]; g=np.isfinite(e); e=np.interp(B,B[g],np.clip(np.array(e)[g],0,1.2)); e=np.convolve(np.r_[e[0],e,e[-1]],[.25,.5,.25],'valid')
        o[...,c]=a[...,c]*np.exp(-np.interp(b,B,e)*h[...,c]*np.clip(on*2-1,0,1)*(1-np.clip(M,0,1))*inside)
    return o
def plain(name,src=None,q=80,box=None,m=0,row=None):
    src=src or name
    if src not in S or not fresh(name,src): return
    a,_=load(src); r=S[src]; a=grade(needle_clean(a,src,row) if row else a,width(src))
    if box: a,r=crop(a,r,box)
    save(name,a,q=q); note(name,r,0,m)
def sprite(name,q=88):
    if name not in S or not fresh(name,name): return
    a,al=load(name); g=grade(np.where(al[...,None]>0,a,0),width(name)); save(name,g,al,q=q); note(name,S[name],1)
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
    a=grade(load(src)[0],width(src)); b,r=plate(clean,S[src],a)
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
def tiled(name,clean,q=74,thr=4.5,grow=3,T=64,ap=2,cols=16):
    """like patch, but kept as small tiles: the yarn fills only a small part of its bounding box, so a phone has far less to decode and to hand to the
    graphics chip. In meta: g = which tiles of the frame (64 px, counted row by row), in the order in which they lie on the sheet; s = size of the sheet"""
    if name not in S or clean not in S or not fresh(name,name,clean): return
    a=grade(load(name)[0],width(name)); b,r=plate(clean,S[name],a); R=S[clean]; H,W=_pl[clean].shape[:2]; px=(R[2]-R[0])/W
    d=np.abs(a-b).max(2)*255; k=gf(d,1.3)>thr; lb,n=label(k)
    if n: sz=ndsum(k,lb,np.arange(1,n+1)); k=np.isin(lb,np.nonzero(sz>90)[0]+1)
    k=bd(k,iterations=grow); al=np.clip(gf(k.astype(np.float32),1.6)*1.25-.12,0,1); al[al<1/255]=0
    A=onto(a,r,R,(H,W)); L=onto(al,r,R,(H,W)); gw,gh=-(-W//T),-(-H//T); P=lambda v: np.pad(v,((ap,gh*T-H+ap),(ap,gw*T-W+ap))+((0,0),)*(v.ndim-2),mode='edge'); A,L=P(A),P(L)
    g=[j*gw+i for j in range(gh) for i in range(gw) if L[j*T:(j+1)*T+2*ap,i*T:(i+1)*T+2*ap].max()>0]; c=T+2*ap; w=min(cols,len(g)); h=-(-len(g)//cols); s=np.zeros((h*c,w*c,3),np.float32); sa=np.zeros((h*c,w*c),np.float32)
    for n,t in enumerate(g): y,x=n//cols*c,n%cols*c; j,i=t//gw*T,t%gw*T; s[y:y+c,x:x+c]=A[j:j+c,i:i+c]; sa[y:y+c,x:x+c]=L[j:j+c,i:i+c]
    save(name,s,sa,q=q,aq=40); note(name,R,1); meta[name].update(g=g,s=[w*c,h*c])                  # aq: the soft edge lies where yarn and plate are alike, ten steps are plenty
def cover(m,W,H,T,ap,part=1500):
    """rectangles (tiles x0,x1,y0,y1) over the marked tiles; two are joined as long as that makes the whole sheet smaller"""
    R=[]
    for j,row in enumerate(m):
        i=0
        while i<len(row):
            if not row[i]: i+=1; continue
            k=i
            while k<len(row) and row[k]: k+=1
            R.append((i,k,j,j+1)); i=k
    c=lambda r:(min(W,r[1]*T)-r[0]*T+2*ap)*(min(H,r[3]*T)-r[2]*T+2*ap)+part; inside=lambda r,u:r[0]>=u[0] and r[1]<=u[1] and r[2]>=u[2] and r[3]<=u[3]
    while True:
        best=None
        for x in range(len(R)):
            for y in range(x+1,len(R)):
                a,b=R[x],R[y]; u=(min(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),max(a[3],b[3])); g=sum(c(r) for r in R if inside(r,u))-c(u)
                if g>0 and (best is None or g>best[0]): best=(g,u)
        if not best: return R
        R=[r for r in R if not inside(r,best[1])]+[best[1]]
def skyline(sz,w):
    """pack boxes into a strip w wide, each at the lowest place it fits"""
    sky=[(0,0,w)]; pos=[]
    for bw,bh in sz:
        best=None
        for i,(x,_,_) in enumerate(sky):
            if x+bw>w: break
            y=max(b for a,b,c in sky[i:] if a<x+bw)
            if best is None or (y+bh,x)<best: best=(y+bh,x)
        y,x=best[0]-bh,best[1]; pos.append((x,y)); new=[(x,y+bh,bw)]
        for a,b,c in sky:
            if a<x: new.append((a,b,min(c,x-a)))
            if a+c>x+bw: q=max(a,x+bw); new.append((q,b,a+c-q))
        sky=sorted(new)
    return pos,max(b for _,b,_ in sky)
def sheet(a,m,T,ap=8):
    """put the changed parts on one sheet as tightly as possible, each with a margin of its real surroundings, so that nothing shows at the joins"""
    H,W=a.shape[:2]; R0=cover(m,W,H,T,ap); best=None; up=lambda v:-(-v//16)*16
    for mw in (99,10,5):
        for mh in (99,16,8,5):                                                                 # large parts are cut up where that packs better
            R=[]
            for x0,x1,y0,y1 in R0:
                nx,ny=-(-(x1-x0)//mw),-(-(y1-y0)//mh); xs=[x0+round((x1-x0)*i/nx) for i in range(nx+1)]; ys=[y0+round((y1-y0)*i/ny) for i in range(ny+1)]
                R+=[(xs[i]*T,min(W,xs[i+1]*T),ys[j]*T,min(H,ys[j+1]*T)) for j in range(ny) for i in range(nx)]
            sz=[(up(r[1]-r[0]+2*ap),up(r[3]-r[2]+2*ap)) for r in R]
            for key in (lambda s:(-s[1],-s[0]),lambda s:(-s[0],-s[1]),lambda s:-s[0]*s[1]):
                o=sorted(range(len(R)),key=lambda i:key(sz[i])); lo=max(s[0] for s in sz)
                for w in range(lo,max(lo,2048)+1,16):
                    p,h=skyline([sz[i] for i in o],w)
                    if h<=2688 and (best is None or w*h+2500*len(R)<best[0]): best=(w*h+2500*len(R),w,h,[(R[i],sz[i],p[n]) for n,i in enumerate(o)])
    _,w,h,L=best; s=np.full((h,w,3),a.mean((0,1)),np.float32); parts=[]
    for (x0,x1,y0,y1),(bw,bh),(px,py) in L:
        X,Y=max(0,x0-ap),max(0,y0-ap); p=a[Y:y1+ap,X:x1+ap]; l,t=ap-(x0-X),ap-(y0-Y); s[py:py+bh,px:px+bw]=np.pad(p,((t,bh-t-p.shape[0]),(l,bw-l-p.shape[1]),(0,0)),mode='edge'); parts.append([px+ap,py+ap,x0,y0,x1-x0,y1-y0])
    return s,parts
def cweb(path,rgb,q,opt='-m 6'):
    import subprocess; tmp=OUT+'_tmp.png'; Image.fromarray((np.clip(rgb,0,1)*255+.5).astype(np.uint8)).save(tmp,compress_level=1); subprocess.run(['cwebp','-quiet',*opt.split(),'-q',str(q),tmp,'-o',path],check=True); os.remove(tmp)
def deltas(prefix,q=85,q0=90,tol=1.6,T=64,qh=70):
    """a run of whole frames, kept as what changes. The page holds one large picture and pastes into it, so cloth that lies still stays exactly
    as it is (compressing every frame on its own makes it shimmer), and a phone has less than half to decode. In meta: b = parts
    [place in the sheet x,y, place in the picture x,y, size w,h], s = size of the sheet. 
    A name with h at the end is a picture halfway between two others: what changes against the one before it. The page only lays it over for one
    sixtieth of a second and can do without, so nothing builds on it and it is pressed a little harder (qh)"""
    from scipy.ndimage import uniform_filter
    names=sorted(n for n in S if n.startswith(prefix) and os.path.exists(OUT+n+'.png') and os.path.getsize(OUT+n+'.png'))
    if not any(fresh(n,n) for n in names): return
    src=None; redo=False                                       # the pictures build on one another: from the first new one on, all are done again
    for n in names:
        a=grade(load(n)[0],width(n)); H,W=a.shape[:2]; half=n.endswith('h')
        if src is None:
            src=a.copy()
            if fresh(n,n): redo=True; cweb(DST+n+'.webp',a,q0); note(n,S[n]); meta[n]['s']=[W,H]
            continue
        if redo or fresh(n,n) or 'b' not in meta[n]:
            d=uniform_filter(np.abs(a-src).max(2)*255,9); ny,nx=-(-H//T),-(-W//T); m=np.pad(d,((0,ny*T-H),(0,nx*T-W))).reshape(ny,T,nx,T).max((1,3))>tol
            if not m.any(): m[0,0]=True
            s,parts=sheet(a,m,T); cweb(DST+n+'.webp',s,qh if half else q); note(n,S[n]); meta[n].update(b=parts,s=[s.shape[1],s.shape[0]]); redo=redo or not half
        else: parts=meta[n]['b']
        for _,_,x,y,w,h in ([] if half else parts): src[y:y+h,x:x+w]=a[y:y+h,x:x+w]
_pl={}
def plate(clean,r,a):
    """the matching part of the clean plate. The renderer may round a crop by one pixel, so find the exact place by comparing the background"""
    if clean not in _pl: _pl[clean]=grade(load(clean)[0],width(clean))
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
        n=f'strip_{j:02d}'; yb=(j-1)*.72; plain(n,q=79,box=(4.4,yb-1.15 if j>2 else yb-2.6,15.6,yb+2.6),row=j)
    for j in range(1,41): mask(f'mask_{j:02d}')
    plain('strip_00b',q=80,box=(4.4,-1.6,15.6,2.42))
    for i in range(6): plain(f'full_{i}',q=78,m=1,row=40 if i==5 else None)
    if all(f'full_{i}' in S for i in (4,5)) and fresh('strip_40','full_4','full_5'):
        a=grade(load('full_4')[0],3240); b=grade(needle_clean(load('full_5')[0],'full_5',40),3240); ra,rb=S['full_4'],S['full_5']; px=(ra[2]-ra[0])/a.shape[1]; k=int(round((rb[1]-ra[3])/px)); assert k<=0; j=np.concatenate([b[:b.shape[0]+k],a]); yb=39*.72; c,r=crop(j,[ra[0],ra[1],ra[2],rb[3]],(4.4,yb-1.15,15.6,yb+2.6)); save('strip_40',c,q=79); note('strip_40',r)
    if 'linen_hi' in S and fresh('linen_a','linen_hi'):
        g=grade(load('linen_hi')[0],3240); r=S['linen_hi']; h=g.shape[0]; m=h//2; ym=r[3]-(r[3]-r[1])*m/h; save('linen_a',g[:m],q=76); note('linen_a',[r[0],ym,r[2],r[3]],m=1); save('linen_b',g[m:],q=76); note('linen_b',[r[0],r[1],r[2],ym],m=1)      # m: shown much smaller while the camera moves in and out; without smaller copies the weave shimmers
    for n in ('tip_r','tip_l','strand_h','strand_l'): sprite(n)
    shade('shade_r','tip_r'); shade('shade_l','tip_l')
    patch('hitch','strip_00','strip_00b',q=88,box=(7.6,-.42,12.2,2.0),thr=3.5,fade=(-.40,-.12))
    # opening
    plain('parcel',q=92,m=1); plain('opened',q=90,m=1)      # 停留最久的几张压得轻一些
    for f in sorted(glob.glob(OUT+'pull_*.png')): tiled(os.path.splitext(os.path.basename(f))[0],'parcel_1236')
    deltas('open_')
    # reveal and ending
    patch('tree','tree_day','base_day',q=92,thr=7,grow=2); plain('base_day',q=92,m=1); plain('night',q=92,m=1)
    json.dump(meta,open(META,'w'),indent=0,sort_keys=True)
    sz={}
    for f in glob.glob(DST+'*.webp'): k=re.sub(r'_?\d+b?$','',os.path.splitext(os.path.basename(f))[0]); sz[k]=sz.get(k,0)+os.path.getsize(f)
    print({k:round(v/1e6,2) for k,v in sorted(sz.items())},'MB, all',round(sum(sz.values())/1e6,1))
if __name__=='__main__': main()
