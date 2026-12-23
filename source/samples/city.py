"""Night city seen from a high window, focused on the glass: sharp HDR point-light scene -> aperture convolution."""
import numpy as np, sys, json
from scipy.fft import rfft2, irfft2, next_fast_len
from scipy.ndimage import gaussian_filter as gf, zoom
from PIL import Image
cfg=dict(W=1236,H=2676,seed=12,R=37.,horizon=.36,name='city',S=1)
if len(sys.argv)>1: cfg.update(json.loads(sys.argv[1]))
W,H=cfg['W'],cfg['H']; R=cfg['R']; pad=int(R*3); w,h=W+2*pad,H+2*pad; r=np.random.default_rng(cfg['seed'])
hz=pad+cfg['horizon']*H; f=1.55*W           # focal in px
img=np.zeros((h,w,3),np.float32)
def kelvin(t):
    t=np.asarray(t,float); a=np.interp(t,[1900,2400,3000,4000,5500,7500],[1.,1.,1.,1.,1.,.74]); b=np.interp(t,[1900,2400,3000,4000,5500,7500],[.33,.44,.58,.76,.93,.88]); c=np.interp(t,[1900,2400,3000,4000,5500,7500],[.035,.095,.24,.50,.88,1.]); return np.stack([a,b,c],-1)
# sky: deep blue hour, last warmth on the horizon
yy=(np.arange(h)-hz)/H; sky=np.zeros((h,3))
up=np.clip(-yy/cfg['horizon'],0,1.4)
c0,c1,c2,c3=np.array([.090,.058,.050]),np.array([.034,.040,.062]),np.array([.0105,.0185,.040]),np.array([.0035,.0070,.0185])
for k in range(3): sky[:,k]=np.interp(up,[0,.16,.55,1.2],[c0[k],c1[k],c2[k],c3[k]])
sky[yy>0]=np.array([.010,.0105,.0125]); img+=sky[:,None,:]
def pt(x,y,col,e):
    if 0<=x<w-1 and 0<=y<h-1:
        i,j=int(y),int(x); img[i,j]+=np.asarray(col)*e*cfg.get('gain',30.)
CH=170.                                       # camera height (m)
def ext(Z): return np.exp(-np.asarray(Z)/2300.)*1.25
def proj(X,Y,Z): return w/2+f*X/Z, hz+f*(CH-Y)/Z
# buildings far -> near
B=[]
for k in range(560):
    Z=np.exp(r.uniform(np.log(235),np.log(4600))); X=r.uniform(-.62,.62)*Z*w/f; bw=r.uniform(18,46); bh=np.clip(r.lognormal(3.95,.55),18,290)*np.interp(Z,[235,500,1000],[.28,.5,1.]); B.append((Z,X,bw,bh))
B.sort(reverse=True)
for Z,X,bw,bh in B:
    x0,y0=proj(X-bw/2,bh,Z); x1,y1=proj(X+bw/2,0,Z); a,b,c,d=int(max(0,x0)),int(min(w,x1)),int(max(0,y0)),int(min(h,y1))
    if b<=a or d<=c: continue
    haze=np.clip((Z-600)/5200,0,1); img[c:d,a:b]=np.array([.0065,.0070,.0090])*(1-haze)+np.array([.040,.030,.030])*haze
    kind=r.random(); fl=3.4; bay=r.uniform(3.2,5.5); on=r.uniform(.04,.22); T=r.choice([2700,3000,3400,4300,5200],p=[.30,.28,.20,.14,.08])
    ny,nx=int(bh/fl),max(2,int(bw/bay)); m=r.random((ny,nx))<on
    if kind<.10: m[:]=False; m[:, [0,-1]]=r.random((ny,2))<.8; T=r.choice([2300,2700])       # outlined tower
    if kind>.93: m[-3:]=True; T=2600
    gy,gx=np.nonzero(m); e=3.4e6/Z**2*ext(Z)
    for u,v in zip(gx,gy):
        x,y=proj(X-bw/2+(u+.5)*bay,(v+.6)*fl,Z); pt(x,y,kelvin(T*r.uniform(.92,1.1)),e*r.lognormal(0,.65)*.55)
    if bh>95 and r.random()<.35: x,y=proj(X,bh+4,Z); pt(x,y,(1.,.13,.07),e*2.0)
# avenues with street lamps and traffic
def road(x0,z0,x1,z1,lamp=36,wid=22,tr=1.):
    L=np.hypot(x1-x0,z1-z0); n=int(L/lamp); d=np.array([(x1-x0)/L,(z1-z0)/L]); nrm=np.array([-d[1],d[0]])
    for i in range(n):
        for sd in (-1,1):
            q=np.array([x0,z0])+d*(i*lamp+r.uniform(-3,3))+nrm*sd*wid/2
            if q[1]<135: continue
            x,y=proj(q[0],9,q[1]); pt(x,y,kelvin(r.uniform(2050,2500)),4.6e6*ext(q[1])/q[1]**2*r.uniform(.6,1.2))
    for i in range(int(L/13*tr)):
        sd=r.choice([-1,1]); q=np.array([x0,z0])+d*r.uniform(0,L)+nrm*sd*r.uniform(2,8)
        if q[1]<135: continue
        x,y=proj(q[0],1,q[1]); away=sd>0
        if away: pt(x,y,(1.,.10,.045),2.6e6*ext(q[1])/q[1]**2*r.uniform(.5,1.2))
        else: pt(x,y,(1.,.90,.74),3.4e6*ext(q[1])/q[1]**2*r.uniform(.4,1.3))
road(-150,165,330,4200,tr=1.1); road(-900,760,1300,980); road(520,240,-700,2600,tr=.9); road(-1600,1500,1900,1750,tr=.9); road(-240,330,460,410,tr=.8); road(-2300,2600,2500,2900)
for k in range(1100):  # scattered low lights
    Z=np.exp(r.uniform(np.log(200),np.log(5000))); X=r.uniform(-.6,.6)*Z*w/f; x,y=proj(X,r.uniform(2,16),Z); pt(x,y,kelvin(r.choice([2300,2700,3200,4200,6000],p=[.35,.3,.18,.10,.07])),2.4e6*ext(Z)/Z**2*r.lognormal(-.5,.85))
img=np.minimum(img,cfg.get('cap',5200.)) 
# aperture kernel: rounded 9-blade, slightly bright rim
def kern(R):
    n=int(R*2+7)|1; o=4; g=(np.arange(n*o)+.5)/o-n/2; X,Y=np.meshgrid(g,g); th=np.arctan2(Y,X)+.2; rr=np.hypot(X,Y); bl=9; seg=2*np.pi/bl; poly=np.cos(np.pi/bl)/np.cos((th%seg)-seg/2); Rb=R*(.45+.55*poly)
    d=np.clip((Rb-rr)/.9+.5,0,1); prof=.80+.20*(rr/R)**4+.18*np.exp(-((rr-R*.955)/(R*.035))**2); k=(d*prof).reshape(n,o,n,o).mean((1,3)); return k/k.sum()
def conv(a,k):
    s=[next_fast_len(a.shape[i]+k.shape[i]) for i in (0,1)]; o=irfft2(rfft2(a,s,workers=2)*rfft2(k,s,workers=2),s,workers=2); i,j=k.shape[0]//2,k.shape[1]//2; return o[i:i+a.shape[0],j:j+a.shape[1]].astype(np.float32)
out=np.stack([conv(img[...,c],kern(R*s_)) for c,s_ in enumerate((1.012,1.0,.985))],-1); out=np.maximum(out,0)
out=out[pad:-pad,pad:-pad]
np.save(f'out/{cfg["name"]}.npy',out.astype(np.float16))
def tm(x): x=x*1.0; return np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)**(1/2.2)
Image.fromarray((tm(out*1.0)*255).astype(np.uint8)).resize((W//3,H//3),Image.LANCZOS).save(f'out/{cfg["name"]}.png'); print('max',out.max(),'mean',out.mean(), np.percentile(out,[50,90,99]))
