"""针尖、工作线、垂下的线头：带透明通道和真实投影的小图（亚麻布只负责接影子和反光，不出现在图里）。"""
from gift import *
import os
def begin():
    reset(); c=add_cloth(); c.is_shadow_catcher=True; lights(); cam(); return mat_wool(transl=.45),yarn_kw(.8,1.)
def tail_kw(kw): return {**kw,'twist':.40,'fuzz':int(kw['fuzz']*2.0),'fuzz_len':(.2,.7),'loose':1.5}
YM=needle_y(20)
def tip(right):
    f='tip_r.png' if right else 'tip_l.png'
    if os.path.exists(OUT+f): return
    begin(); 
    nd=needle(YM,xl=-9,xr=11.0,flip=not right)
    if not right: nd.location.x=22.0            # mirrored needle: point at x = 11
    shoot(f,(7.6,12.2,YM-1.7,YM+.75) if right else (9.8,14.4,YM-1.7,YM+.75),spp=64,transparent=True)
def strand_h():
    if os.path.exists(OUT+'strand_h.png'): return
    wool,kw=begin(); K=knit(); n=1500; r2=np.random.default_rng(41); x=np.linspace(.5,21.5,n)
    y=YM+1.4+.045*smooth_noise(r2,1,n,9)[0]; z=hz(x,y)+K.r*1.0+.03*np.abs(smooth_noise(r2,1,n,12)[0])
    p=yarnify(np.stack([x,y,z],1),K.r*1.06,r2,color=np.repeat([WHITE],n,0),rad_scale=1+.09*smooth_noise(r2,1,n,17)[0],**tail_kw(kw))
    add_hair('s',p,wool); shoot('strand_h.png',(1.6,20.4,YM+1.4-1.15,YM+1.4+.85),spp=40,transparent=True)
V0=needle_y(0)
def strand_v_curve(n=900):
    r=KP['r']; pts=[(10.02,V0+.30,ZN+RN+r*.55),(10.02,V0-.10,ZN+RN+r*.95),(10.03,V0-.50,ZN+RN+r*.45)]+[(a,b,None) for a,b in ((9.98,-1.15),(9.84,-2.1),(9.96,-3.3),(10.20,-4.5),(10.12,-5.7),(9.93,-6.7),(9.98,-7.55))]
    lift={3:.38,4:.06}
    return spline([(a,b,c if c is not None else float(hz(a,b)[0])+r*1.0+lift.get(i,0.)) for i,(a,b,c) in enumerate(pts)],n)
def strand_v():
    if os.path.exists(OUT+'strand_v.png'): return
    wool,kw=begin(); n=900; r2=np.random.default_rng(43); P=strand_v_curve(n); s=np.linspace(0,1,n)
    fr=np.clip((s-.90)/.10,0,1)                                    # the cut end frays a little
    p=yarnify(P,KP['r']*1.06,r2,color=np.repeat([WHITE],n,0),rad_scale=(1+.09*smooth_noise(r2,1,n,8)[0])*(1+.42*fr**2),**{**tail_kw(kw),'loose':1.6})
    e=P[-60:]; p+=yarnify(e,KP['r']*1.15,r2,color=np.repeat([WHITE],60,0),rad_scale=np.linspace(.9,1.5,60),**{**tail_kw(kw),'fibres':50,'fuzz':900,'fuzz_len':(.25,.6),'loose':2.6})
    add_hair('s',p,wool); shoot('strand_v.png',(8.6,11.6,-8.75,V0+.2),spp=40,transparent=True)
def strip0():
    """bare needle, full width, with the yarn hitched on it"""
    if os.path.exists(OUT+'strip_00.png'): return
    reset(); wool=mat_wool(transl=.45); kw=tail_kw(yarn_kw(.8,1.)); r=KP['r']; r2=np.random.default_rng(44); n=420
    # two turns round the needle, then down the front
    a=np.linspace(-.15,2*np.pi*2.0,n); R=RN+r*.93; x=8.98+1.04*np.clip(a/(2*np.pi*2),0,1); yy=V0+R*np.cos(a); zz=ZN-R*np.sin(a)
    P=np.stack([x,yy,zz],1); v=strand_v_curve(300)[:46]; 
    P=spline(np.concatenate([P[::12],[(10.02,V0+R*.80,ZN+R*.60)],v[::9]]),n+80)
    p=yarnify(P,r*1.02,r2,color=np.repeat([WHITE],len(P),0),**kw)
    add_hair('w',p,wool); needle(V0); add_cloth(); lights(); cam(); shoot('strip_00.png',(CX-FW/2,CX+FW/2,V0-3.0,V0+1.9),spp=40)
def bare():
    """the needle alone"""
    if os.path.exists(OUT+'strip_00b.png'): return
    reset(); needle(V0); add_cloth(); lights(); cam(); shoot('strip_00b.png',(CX-FW/2,CX+FW/2,V0-3.0,V0+1.9),spp=40)
def strand_l():
    """a long straight piece hanging down; the page bends it"""
    if os.path.exists(OUT+'strand_l.png'): return
    wool,kw=begin(); n=2400; r2=np.random.default_rng(47); y=np.linspace(1.4,-27,n); x=10.2+0*y
    z=hz(x,y)+KP['r']*1.0+.03*np.abs(smooth_noise(r2,1,n,16)[0])
    p=yarnify(np.stack([x,y,z],1),KP['r']*1.08,r2,color=np.repeat([WHITE],n,0),rad_scale=1+.09*smooth_noise(r2,1,n,23)[0],**tail_kw(kw)); add_hair('s',p,wool)
    shoot('strand_l.png',(9.0,12.4,-25.2,.6),spp=32,transparent=True)
if __name__=='__main__':
    for k in (sys.argv[1:] or ['tip_r','tip_l','strand_h','strand_v','strip0']):
        {'tip_r':lambda: tip(True),'tip_l':lambda: tip(False),'strand_h':strand_h,'strand_v':strand_v,'strip0':strip0,'bare':bare,'strand_l':strand_l}[k]()
