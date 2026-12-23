"""Tileable plain-weave linen maps (height + albedo factor), numpy."""
import numpy as np
from PIL import Image
def linen(n=256,px=10,seed=4):
    r=np.random.default_rng(seed); N=n*px
    def per_noise(k,amp):   # periodic smooth noise along N samples, n threads
        v=r.normal(0,1,(n,k)); f=np.fft.rfft(v,axis=1); out=np.fft.irfft(np.pad(f,((0,0),(0,N//2+1-f.shape[1]))),n=N,axis=1)*N/k; return amp*out
    c=(np.arange(N)+.5)/px; idx=np.floor(c).astype(int); fr=c-idx-.5     # thread index & offset
    def threads():
        w=.50*(1+.13*r.normal(0,1,n))[:,None]+per_noise(24,.035)+np.maximum(0,per_noise(10,.05)-.07)*1.6     # half width along length
        off=per_noise(16,.05); b=(1+.10*r.normal(0,1,n))[:,None]+per_noise(40,.05); return w,off,b
    Ww,Wo,Wb=threads(); Fw,Fo,Fb=threads()
    # warp thread i runs along y ; arrays indexed [thread, along]
    par=(np.add.outer(np.arange(n),np.arange(n))%2)
    y=np.arange(N); x=np.arange(N)
    X,Y=idx[None,:].repeat(N,0),idx[:,None].repeat(N,1); fx,fy=fr[None,:],fr[:,None]
    ww=Ww[X,y[:,None]]; dxw=(fx-Wo[X,y[:,None]])/ww; ew=np.sqrt(np.clip(1-dxw**2,0,1))
    fw=Fw[Y,x[None,:]]; dyf=(fy-Fo[Y,x[None,:]])/fw; ef=np.sqrt(np.clip(1-dyf**2,0,1))
    s=np.where(par[X,Y]==0,1.,-1.)
    und=np.cos(np.pi*fy)*s; unf=-np.cos(np.pi*fx)*s
    hw=np.where(ew>0,.55*ew+.42*und,-1.); hf=np.where(ef>0,.55*ef+.42*unf,-1.)
    top=hw>=hf; h=np.maximum(np.maximum(hw,hf),-.55)
    # fibre streaks along the thread
    st=r.normal(0,1,(N,N)).astype(np.float32); from scipy.ndimage import gaussian_filter as gf
    sw=gf(st,(px*.9,.55),mode='wrap'); sf=gf(st[::-1],(.55,px*.9),mode='wrap'); sw/=sw.std(); sf/=sf.std()
    h=h+np.where(top,sw,sf)*.055
    alb=np.where(top,Wb[X,y[:,None]],Fb[Y,x[None,:]])*(1+.07*np.where(top,sw,sf)); alb*=np.clip(.62+.38*(h+.6)/1.3,.35,1.1)
    h=(h-h.min())/(h.max()-h.min()); alb=np.clip(alb/1.45,0,1)
    return h,alb
if __name__=='__main__':
    import os; os.makedirs('out',exist_ok=True); h,a=linen(); 
    Image.fromarray((h*65535).astype(np.uint16)).save('out/linen_h.png'); Image.fromarray((a*255).astype(np.uint8)).save('out/linen_a.png'); print(h.shape,h.mean(),a.mean())
