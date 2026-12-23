"""开场的渲染队列（已有的文件跳过，可以随时中断再继续）
  parcel*.png      包好的包裹，没有线
  pull_###.png     抽线：只渲染线和影子所在的一块
  open_###.png     布打开
  opened.png       完全打开的一帧，高清"""
from intro import *
import os
D=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'sim','untie.npz')); F,G,NA,SP,DD=D['F'],D['G'],int(D['na']),D['split'],D['D']
FW1=1236; FWO=1236; FWS=1440      # 画面宽（像素）：抽线、布打开、静止的大图。布打开时大半块布是不动的，窄了会看出发软
KW={**yarn_kw(.8,.25),**LOOSE,'fuzz':190,'fuzz_len':(.2,.75)}
_end=lay(chain(F,G,NA,SP,len(F)+len(G)-1)); YEND=float(_end[0,1]); LCON=float(np.linalg.norm(np.diff(_end,axis=0),axis=1).sum())+HID*.22; NPT=int((len(_end)+HID)*1.6)
KWS={**yarn_kw(.8,.25),**LOOSE,'fuzz':270,'fuzz_len':(.2,.65)}
# frames of the pull: dense where the finger leads, then 60 a second while the yarn flies off (30 looked choppy)
def pull_list():
    n=len(F); d=DD[:n]; want=[]; x=0.
    while x<d[-1]: want.append(x); x+=np.interp(x,[0,1.4,4,19],[.12,.12,.36,.46])
    a=[float(np.interp(w,d,np.arange(n))) for w in want]; b=[float(k) for k in range(n,n+len(G))]; return a+b
def chain_at(k):
    i=int(np.floor(k)); f=k-i; A=chain(F,G,NA,SP,i); return A if f<1e-6 else A*(1-f)+chain(F,G,NA,SP,i+1)*f
def base(th=4,seed=0):
    reset(); s=bpy.context.scene; s.render.threads=th; s.cycles.seed=seed; add_table(); lights(); cam()
def parcel(name,fw,spp,th=4):
    base(th); add_parcel(mat_linen_uv(),tie=1.); shoot(name,(CX-FW/2,CX+FW/2,CY-FH/2,CY+FH/2),fw=fw,spp=spp)
def pull(i,k,name,fw=FW1,spp=None,th=4,fast=False):
    spp=spp or (16 if fast else 28)
    base(th); P=chain_at(k); fr=k>=146; o=add_hair('bow',yarn_from_sim(P,KW,front=fr),mat_wool(transl=.45)); add_parcel(mat_linen_uv(),tie=1.)      # from 146 on the yarn has left the back of the parcel
    if fast:
        a=np.concatenate([p.reshape(-1,3) for p,_,_ in yarn_from_sim(chain_at(max(0,k-.5)),KW,front=fr)]); b=np.concatenate([p.reshape(-1,3) for p,_,_ in yarn_from_sim(chain_at(k+.5),KW,front=fr)]); velocity(o,(b-a)*2); blur_on(.40)      # k counts 60ths; the shutter counts 30ths
    q=lay(P,front=fr); vis=(q[:,2]>TZ)&(q[:,1]>CY-FH/2-1)&~((np.abs(q[:,0]-KX)<HX-1)&(q[:,1]>HY0+1)&(q[:,1]<HY1-1)&(q[:,2]<GZ+.6)); q=q[vis]; m=.5+(.8 if fast else 0)
    box=(max(CX-FW/2,q[:,0].min()-.7-m*.4),min(CX+FW/2,q[:,0].max()+1.9+m*.4),max(CY-FH/2,q[:,1].min()-1.9),min(CY+FH/2,q[:,1].max()+.8)); shoot(name,box,fw=fw,spp=spp)
def opening(t,name,fw=FWO,spp=12,th=4,blur=True):
    base(th); st=open_state(t); A=cloth_state(**st); wool=mat_wool(transl=.45); mat=mat_linen_uv(); U,V=A[0],A[1]
    o=mesh_grid('parcel',A[2],A[3],A[4],mat); at=o.data.attributes.new('flat','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',np.stack([U,V,U*0],-1).astype(np.float32).ravel())
    line=lambda st,A: yarnify_fixed(strand_over(st,A,YEND,LCON,NPT),RY,0,(len(_end)+HID)*.21,KW)
    s=add_hair('strand',keep_under(line(st,A),A),wool); add_hair('hitch',hitch_parts(KWS),wool); needle(needle_y(0),xl=.6,xr=21.4)
    if blur and 0<t<OPEN_T:
        h=1/120.; s0,s1=open_state(t-h),open_state(t+h); a,b=cloth_state(**s0),cloth_state(**s1); velocity(o,(np.stack(b[2:],-1)-np.stack(a[2:],-1))*2); blur_on(.5)
        dv=(np.concatenate([p.reshape(-1,3) for p,_,_ in line(s1,b)])-np.concatenate([p.reshape(-1,3) for p,_,_ in line(s0,a)]))*2; m=np.linalg.norm(dv,axis=1); velocity(s,np.where(m[:,None]<4,dv,0))      # (points that jump round the edge do not smear)
    shoot(name,(CX-FW/2,CX+FW/2,CY-FH/2,CY+FH/2),fw=fw,spp=spp)
OPEN_FPS=30
# 要渲的帧。44、45 和 68 以后布几乎不动，每三帧留一张，网页在中间平滑过渡；86 起已经完全静止，直接用 opened
OPEN_LIST=[*range(1,44),46,*range(47,68),70,73,76,79,82,85]
# 布动得快的时候（一张之间移动十个像素以上），两张之间再补一张，合起来一秒 60 张。名字带 h：open_012h 在 012 和 013 正中间
HALF_LIST=[*range(6,39),*range(49,67)]
def jobs():
    L=[('parcel_1236.png',lambda: parcel('parcel_1236.png',1236,32)),('parcel.png',lambda: parcel('parcel.png',FWS,44)),('opened.png',lambda: opening(OPEN_T,'opened.png',FWS,40,blur=False))]
    for i in OPEN_LIST: L.append((f'open_{i:03d}.png',(lambda i=i: opening(i/OPEN_FPS,f'open_{i:03d}.png'))))
    for i in HALF_LIST: L.append((f'open_{i:03d}h.png',(lambda i=i: opening((i+.5)/OPEN_FPS,f'open_{i:03d}h.png'))))
    for i,k in enumerate(pull_list()): L.append((f'pull_{i:03d}.png',(lambda i=i,k=k: pull(i,k,f'pull_{i:03d}.png',fast=k>=len(F)))))
    return L
if __name__=='__main__':
    a=sys.argv[1:]
    if a and a[0]=='test':
        c=json.loads(a[1])
        if 'k' in c: pull(0,c['k'],c['name'],fw=c.get('fw',620),spp=c.get('spp',8),th=c.get('th',2),fast=c.get('fast',False))
        else: opening(c['t'],c['name'],fw=c.get('fw',340),spp=c.get('spp',8),th=c.get('th',2),blur=c.get('blur',True))
        sys.exit()
    J=jobs(); print('jobs',len(J),flush=True)
    for n,f in J:
        if os.path.exists(OUT+n): continue
        try: f()
        except Exception as e: import traceback; print('FAILED',n,e); traceback.print_exc()
