"""成品「四十行」用的场景。所有画面都来自同一台固定相机（和方案样图完全相同），
近景只是同一画面里更高分辨率的一块，所以各张图拼在一起时能对齐到像素。
画面坐标：X 向右，Y 向上，1 = 一针宽；整个画面 28.4 × 61.49，中心 (11, 6.3)。"""
import sys,json,math,time; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from bl_common import *; from knitlib import *
from scipy.ndimage import map_coordinates
WHITE=(.93,.89,.82); GREEN=(.030,.092,.062); SAGE=(.175,.265,.150); GOLD=(.66,.40,.115); BARK=(.26,.145,.065)
COLS,ROWS=22,40; CX,CY=11.0,6.3; FW=28.4; FH=FW*2676/1236
HI=3240                                   # virtual frame width of the close-up resolution (114.08 px per stitch)
# ------------------------------------------------------------------ pattern
Y_=["##...##","##...##","##...##",".##.##.",".##.##.",".#####.","..###..","..###..","..###..","..###..","..###..","..###.."]
R_=["#####..","######.","##..###","##...##","##..###","######.","#####..","##.##..","##.###.","##..##.","##..###","##...##"]
A_=["....#....","...###...","...###...","..##o##..","..##o##..","..##o##..",".##ooo##.",".#######.",".#######.","##ooooo##","##ooooo##","##ooooo##"]
STAR=["..*..","..*..","*****",".***.",".*.*."]
grid={}
def put(L,top,left):
    for i,l in enumerate(L):
        for k,ch in enumerate(l):
            if ch!='.': grid[(top-i,left+k)]=ch
cx=15
put(Y_,35,2); put(R_,21,2); put(A_,35,11); put(A_,21,11); put(STAR,40,cx-2)
for c in (cx-1,cx,cx+1):
    grid[(22,c)]='o'; grid[(23,c)]='o'; grid[(9,c)]='t'; grid[(8,c)]='t'
def color_fn(tree):
    CM={'#':GREEN,'o':SAGE if tree else WHITE,'t':BARK if tree else WHITE,'*':GOLD}
    return lambda j,c: GOLD if j==6 else CM.get(grid.get((j,c)),WHITE)
rib=lambda c: 1 if (c%4) in (0,1) else -1
def sign(j,c):
    if j is None: return rib(c)
    return 1 if ((j,c) in grid or (j-1,c) in grid or j in (6,7)) else rib(c)
KP=dict(seed=11,r=.258,A=.205,H=.615,D=.225,C=.72,relief=.17)
C_=KP['C']; ZN=.20; RN=.40
def needle_y(j): return (j-1)*C_+KP['H']+.62       # needle height while row j is on it
# ------------------------------------------------------------------ yarn recipe
def yarn_kw(q=.8,fine=0.):
    """fine=0: the sample's recipe. fine>0: more and thinner fibres for the close-up resolution"""
    k=1+1.6*fine
    return dict(plies=3,fibres=int((20+44*q)*k),fibre_r=.0072*(1+(1-q)*1.2)/k**.62,twist=.55,fuzz=int((40+120*q)*(1+.9*fine)),ply_fill=.62,fuzz_len=(.25,.85))
# the loose yarn (bow, strand over the needle, long tail): three plies, clearly twisted, few loose fibres
LOOSE=dict(twist=.72,loose=.85,ply_fill=.55)
def rows_parts(K,rows,live,kw,parts=None):
    parts=[] if parts is None else parts
    for j in rows:
        rng=np.random.default_rng(1000+j)                      # own seed per row: identical fibres in every picture
        P,c,i,f=K.row_curve(j,top_needle=(needle_y(j),ZN,RN+K.r*.88) if j==live else None)
        parts+=yarnify(P,K.r,rng,color=c,**kw)
        if j+1 in rows or (live is not None and j<live):       # selvedge turn to the next row
            e=-1 if j%2 else 0; side=1 if j%2 else -1
            a=P[e]; b=K.row_curve(j+1,top_needle=(needle_y(j+1),ZN,RN+K.r*.88) if j+1==live else None)[0][e]
            arc=spline([a-np.array([side*.12,0,0]),a+np.array([side*.06,.10,.02]),(a+b)/2+np.array([side*.12,0,.05]),b+np.array([side*.06,-.10,.02]),b-np.array([side*.12,0,0])],22)
            parts+=yarnify(arc,K.r*.97,rng,color=np.repeat(c[e][None],22,0),**kw)
        if j==live: K.live_curve=P
    return parts
def cast_on(K,kw,parts):
    u=np.linspace(-.25,COLS+.25,COLS*16); dx,dy,dz=K.warp(u,u*0-K.H)
    P=np.stack([u+dx,-K.H-.10+.17*np.cos(2*np.pi*u)+dy,.21*np.sin(2*np.pi*u)+dz],1)
    parts+=yarnify(P,K.r*.95,np.random.default_rng(999),color=np.repeat([WHITE],len(u),0),**kw)
# ------------------------------------------------------------------ cloth
def cloth_height(nx=840,ny=1800,cseed=5):
    X,Yy=np.meshgrid(np.linspace(-9,31,nx),np.linspace(-40,46,ny),indexing='ij'); h=np.zeros_like(X); r2=np.random.default_rng(cseed)
    def wr(p0,p1,bend,amp,w,asym=.35):
        p0,p1=np.array(p0,float),np.array(p1,float); L=np.linalg.norm(p1-p0); t=(p1-p0)/L; n=np.array([-t[1],t[0]])
        al=((X-p0[0])*t[0]+(Yy-p0[1])*t[1])/L; d=(X-p0[0])*n[0]+(Yy-p0[1])*n[1]-bend*4*al*(1-al)-.18*np.sin(al*9+p0[0])
        ww=w*(.7+.9*np.clip(al,0,1)); env=np.clip(np.sin(np.pi*np.clip(al,0,1)),0,1)**.8
        k=np.where(d>0,ww*(1+asym),ww*(1-asym)); return amp*env/np.cosh(d/k)**2
    for a in [((-8,-6),(17,-24),1.6,.62,.85),((-7,-15),(24,-34),-1.8,.52,1.0),((6,-12),(30,-19),1.2,.44,.75),((30,-2),(14,-13),-1.0,.36,.6),
              ((-9,-22),(9,-38),1.0,.5,.9),((24,-9),(31,-33),1.2,.42,.8),((-9,36),(12,44),-.8,.5,.9),((14,45),(31,34),1.0,.55,.9),((-8,24),(-3.0,-4),.5,.26,.7),((25.6,22),(30,-2),-.6,.34,.8)]: h+=wr(*a)
    for k in range(10):
        a=r2.uniform(0,np.pi); fr=r2.uniform(.05,.22); h+=.10/(1+fr*8)*np.sin((X*np.cos(a)+Yy*np.sin(a))*fr*2+r2.uniform(0,6)+.8*np.sin((X*np.sin(a)-Yy*np.cos(a))*fr*.7))
    sm=lambda v: 1/(1+np.exp(-v)); m=sm((X+.5)*1.3)*sm((22.8-X)*1.3)*sm((Yy+1.2)*1.3)*sm((31-Yy)*1.3); h=h*(1-.88*m); return X,Yy,h
GZ=-.50; _cl=None
def cloth():
    global _cl
    if _cl is None: _cl=cloth_height()
    return _cl
def hz(x,y):
    H=cloth()[2]; x,y=np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(y,float))
    return GZ+map_coordinates(H,[(x+9)/40*(H.shape[0]-1),(y+40)/86*(H.shape[1]-1)],order=1,mode='nearest')
def mat_linen():
    m=bpy.data.materials.new('linen'); t=NT(m); tc=t.n('ShaderNodeTexCoord').outputs['Object']
    mp=t.n('ShaderNodeMapping',{'Vector':tc,'Rotation':(0,0,math.radians(2.2)),'Scale':(1/23.,)*3}).outputs[0]
    def img(f):
        nd=t.n('ShaderNodeTexImage',{'Vector':mp}); nd.image=bpy.data.images.load(OUT+f,check_existing=True); nd.image.colorspace_settings.name='Non-Color'; nd.interpolation='Cubic'; return nd.outputs[0]
    al=img('linen_a.png'); hh=img('linen_h.png')
    n2=t.n('ShaderNodeTexNoise',{'Vector':tc,'Scale':.25,'Detail':4.}).outputs[0]
    dk=t.ramp(n2,[(.3,(.0065,.0175,.0140)),(.7,(.0090,.0225,.0180))]); lt=t.ramp(n2,[(.3,(.030,.056,.044)),(.7,(.037,.066,.051))])
    c=t.mixrgb(al,dk,lt)
    b=t.n('ShaderNodeBump',{'Height':hh,'Strength':.85,'Distance':.05}).outputs[0]
    d=t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.78,'Normal':b,'Specular IOR Level':.25,'Sheen Weight':.18,'Sheen Roughness':.4}).outputs[0]
    t.out(d); return m
def add_cloth(): X,Y,H=cloth(); return mesh_grid('cloth',X,Y,H+GZ,mat_linen())
# ------------------------------------------------------------------ needle
PORES=.12                                 # how deep the dark specks of the grain are; the rows of knitting were rendered with .75 and are evened out afterwards (render_dash.py)
def mat_bamboo(pores=None):
    m=bpy.data.materials.new('bamboo'); t=NT(m); tc=t.n('ShaderNodeTexCoord').outputs['Object']
    mp=t.n('ShaderNodeMapping',{'Vector':tc,'Scale':(.55,9.,9.)}).outputs[0]
    n1=t.n('ShaderNodeTexNoise',{'Vector':mp,'Scale':2.2,'Detail':6.,'Roughness':.62}).outputs[0]
    mp2=t.n('ShaderNodeMapping',{'Vector':tc,'Scale':(1.3,34.,34.)}).outputs[0]
    n2=t.n('ShaderNodeTexNoise',{'Vector':mp2,'Scale':1.6,'Detail':3.}).outputs[0]
    base=t.ramp(n1,[(.30,(.40,.215,.085)),(.52,(.56,.335,.145)),(.72,(.66,.43,.21))])
    dash=t.ramp(n2,[(.36,(.34,.19,.09)),(.45,(1,1,1))])
    pores=PORES if pores is None else pores; c=t.mixrgb(pores,base,dash,'MULTIPLY')
    if pores<.7: c=t.mixrgb(1.,c,(.941,.927,.918,1),'MULTIPLY')       # same overall tone as with the deep specks
    b=t.n('ShaderNodeBump',{'Height':n2,'Strength':.10 if pores>.7 else .03,'Distance':.02}).outputs[0]
    p=t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.34,'Normal':b,'Coat Weight':.35,'Coat Roughness':.16}).outputs[0]
    t.out(p); return m
XL,XR=-2.05,COLS+2.55
def needle(yn,xl=XL,xr=XR,zn=ZN,name='needle',flip=False):
    prof=[(0,xl-.02),(.20,xl),(.33,xl+.06),(RN-.01,xl+.18),(RN,xl+.30)]+[(RN,x) for x in np.linspace(xl+.5,xr-1.9,40)]+[(RN*k,xr-1.9+t) for t,k in ((.35,.97),(.75,.88),(1.15,.72),(1.5,.52),(1.72,.35),(1.84,.20),(1.90,.08),(1.91,0))]
    nd=lathe(name,prof,mat_bamboo(),seg=96); nd.rotation_euler=(0,math.pi/2,math.pi if flip else 0); nd.location=(0,yn,zn); return nd
# ------------------------------------------------------------------ light and camera (identical to the sample)
def lights(key=1.,env=1.,fill=1.):
    area('key',(CX-22,CY+27,22),(CX-1,CY+5,0),7.5,11500*2.75*key,(1,.870,.71),spread=130)
    area('fill',(CX+30,CY-14,30),(CX,CY,0),26,1100*fill,(.70,.83,1.))
    world((.52,.64,.80),.16*env)
def cam():
    c=camera((CX,CY-6,118),(CX,CY,0),lens=100); c.data.sensor_fit='HORIZONTAL'; c.data.sensor_width=36; c.data.lens=36*118/FW; return c
def shoot(name,box,fw=HI,spp=48,transparent=False,noise=.02):
    """box=(X0,X1,Y0,Y1) in picture coordinates; fw = virtual frame width in px. returns the integer pixel box (left,top,right,bottom)"""
    s=bpy.context.scene; fh=int(round(fw*2676/1236)); ppu=fw/FW
    l=int(round((box[0]-CX)*ppu+fw/2)); r=int(round((box[1]-CX)*ppu+fw/2)); t=int(round((CY-box[3])*ppu+fh/2)); b=int(round((CY-box[2])*ppu+fh/2))
    l,r,t,b=max(l,0),min(r,fw),max(t,0),min(b,fh)
    s.render.film_transparent=transparent; s.cycles.adaptive_threshold=noise
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=fw,fh,100; s.cycles.samples=spp
    s.render.use_border=True; s.render.use_crop_to_border=True
    s.render.border_min_x,s.render.border_max_x=l/fw,r/fw; s.render.border_min_y,s.render.border_max_y=1-b/fh,1-t/fh
    im=s.render.image_settings; im.file_format='PNG'; im.color_mode='RGBA' if transparent else 'RGB'; im.color_depth='16'
    s.render.filepath=name if name.startswith('/') else OUT+name; t0=time.time(); bpy.ops.render.render(write_still=True)
    print(f'SHOT {name} px=({l},{t},{r},{b}) size={r-l}x{b-t} {time.time()-t0:.1f}s',flush=True); return l,t,r,b
def knit(tree=False,ppst=26): return Knit(COLS,ROWS,sign,color_fn(tree),ppst=ppst,**KP)
def tail_parts(K,kw,parts,n=1700):
    """working yarn: leaves the last stitch at the left edge, drifts down the cloth and out of the picture"""
    x0,y0,z0=K.live_curve[0]; rng=np.random.default_rng(998)
    t2=[(x0-.95,y0-1.5),(x0-1.45,y0-4.8),(x0-1.05,y0-9.5),(x0-1.65,y0-15.5),(x0-1.15,y0-21.5),(x0-1.55,y0-27.5),(x0+.6,y0-32.6),(x0+5.4,y0-34.3),(x0+11.5,y0-33.2),(x0+17.5,y0-34.3),(x0+22.6,y0-36.8),(x0+25.3,y0-41.5),(x0+25.9,y0-52)]
    tail=spline([(x0+.10,y0,z0),(x0-.38,y0-.12,z0-.02)]+[(a,b,float(hz(a,b)[0])+K.r*.98) for a,b in t2],n)
    kk=np.clip((np.arange(n)/n-.045)/.03,0,1); tail[:,2]=tail[:,2]*(1-kk)+(hz(tail[:,0],tail[:,1])+K.r*.96)*kk
    parts+=yarnify(tail,K.r*1.06,rng,color=np.repeat([WHITE],n,0),rad_scale=1+.10*smooth_noise(rng,1,n,14)[0],**{**kw,**LOOSE,'fuzz':int(kw['fuzz']*1.7),'fuzz_len':(.2,.65)})
