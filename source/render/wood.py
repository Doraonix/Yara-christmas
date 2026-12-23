"""胡桃木桌面的贴图：按真实木板的结构来算——年轮被锯开的切面、毛孔、细纤维、板缝。
输出 out/wood_c.png（颜色，除以 0.05 后按 sRGB 存）和 out/wood_h.png（高低）"""
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter1d as g1, map_coordinates
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out/'); X0,X1,Y0,Y1=-6.,28.,-28.,41.; PX=100; SEAMS=(2.9,16.3)
W,H=int((X1-X0)*PX),int((Y1-Y0)*PX); R=np.random.default_rng(1216)
def noise(fx,fy,seed,octaves=1,gain=.5):
    """smooth noise with fx, fy bumps per unit"""
    o=np.zeros((H,W),np.float32); a=1.; s=0.
    for k in range(octaves):
        r=np.random.default_rng(seed*31+k); g=r.normal(0,1,(max(4,int((Y1-Y0)*fy*2**k)+4),max(4,int((X1-X0)*fx*2**k)+4))).astype(np.float32)
        o+=a*np.asarray(Image.fromarray(g).resize((W,H),Image.BICUBIC)); s+=a*a; a*=gain
    return o/np.sqrt(s)/.72
ss=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def make():
    x=(X0+(np.arange(W)+.5)/PX).astype(np.float32)[None,:]; y=(Y1-(np.arange(H)+.5)/PX).astype(np.float32)[:,None]
    # everything flows along the same gentle waves
    wx=.55*noise(.045,.030,1,2)+.10*noise(.22,.09,2,2)
    v=np.zeros((H,W),np.float32); dens=np.zeros((H,W),np.float32); ed=(-99.,)+SEAMS+(99.,)
    #       pith x, depth, tilt, mean ring width, brightness
    boards=[(-17.,6.,.05,.62,.02),(8.4,3.4,.115,.86,.07),(35.,7.,-.04,.66,-.05)]
    for b,(px,d,tilt,rw,br) in enumerate(boards):
        xx=x-wx; dd=d+tilt*(y-6.)+.9*np.sin(y*.055+b*2.1)+.35*np.sin(y*.17+b); rr=np.sqrt((xx-px)**2+dd**2)+.10*noise(.35,.10,10+b,2)
        rg=np.random.default_rng(70+b); ws=np.clip(rg.normal(rw,rw*.38,220),rw*.35,rw*2.1); cum=np.concatenate([[0],np.cumsum(ws)]); i=np.clip(np.searchsorted(cum,rr)-1,0,218); ph=(rr-cum[i])/ws[i]; am=rg.uniform(.35,1.,220)[i]
        late=(ph**2.6)*(1-ss(.93,1.,ph))*am; m=(x>=ed[b])&(x<ed[b+1]); v=np.where(m,br-.40*late,v); dens=np.where(m,1-.75*ph,dens)
    fib=.42*noise(9.,.55,20,2,.6)+.40*noise(27.,1.7,21)+.42*noise(47.,4.2,25); streak=noise(1.1,.07,22,2); patch=noise(.12,.06,23); fig=noise(.35,1.15,24)
    v=.55+v+.085*fib+.075*streak+.05*patch+.028*fig
    # pores: thin dark dashes, denser in the early part of each ring
    def pores(sx,sy,seed,q,k):
        n=np.random.default_rng(seed).normal(0,1,(H,W)).astype(np.float32); n=g1(g1(n,sy,axis=0),sx,axis=1); n/=n.std(); return ss(q,q+.38,n+k*(dens-.6)+.22*patch)
    p=np.maximum.reduce([.75*pores(.55,5.5,30,2.05,.55),.9*pores(.62,12,31,2.10,.55),.85*pores(.85,27,32,2.45,.65)])
    iy,ix=np.mgrid[0:H,0:W].astype(np.float32); p=map_coordinates(p,[iy,np.clip(ix-wx*PX,0,W-1)],order=1,mode='nearest')
    seam=np.zeros((H,W),np.float32)
    for s in SEAMS: seam=np.maximum(seam,1-ss(.018,.040,np.abs(x-s-.012*np.sin(y*.31+s)))); v=v-.10*np.exp(-np.abs(x-s)/.10)
    D,M,L=[np.array(c,np.float32) for c in ((.0056,.0036,.0027),(.0150,.0087,.0054),(.0300,.0170,.0098))]; t=np.clip(v,0,1)[...,None]
    c=np.where(t<.5,D+(M-D)*t*2,M+(L-M)*(t-.5)*2); c=c*(1-.62*p[...,None])*(1-.93*seam[...,None])
    c=np.clip(c/.05,0,1); c=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055); Image.fromarray((c*255+R.random((H,W,1))).clip(0,255).astype(np.uint8)).save(OUT+'wood_c.png',compress_level=1)
    h=.72+.045*fib-.50*p; h=h-.70*seam-.10*np.exp(-np.minimum.reduce([np.abs(x-s)+0*y for s in SEAMS])/.09); Image.fromarray((np.clip(h,0,1)*255+R.random((H,W))*.99).astype(np.uint8)).save(OUT+'wood_h.png',compress_level=1); print('wood',W,H)
if __name__=='__main__': make()
