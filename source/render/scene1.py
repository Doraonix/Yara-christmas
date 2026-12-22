import sys,json; sys.path.insert(0,'.')
from bl_common import *; from knitlib import *
cfg=dict(name='s1.png',w=412,h=892,spp=16,border=None,q=.45,view='full',stage='tree',keyp=11500,envs=.16,exp=0.,save=None,seed=11)
if len(sys.argv)>1: cfg.update(json.loads(sys.argv[1]))
q=cfg['q']  # geometry quality 0..1
s=reset(); wool=mat_wool(transl=.45)
WHITE=(.93,.89,.82); GREEN=(.030,.092,.062); SAGE=(.175,.265,.150); GOLD=(.66,.40,.115); BARK=(.26,.145,.065)
Y=["##...##","##...##","##...##",".##.##.",".##.##.",".#####.","..###..","..###..","..###..","..###..","..###..","..###.."]
R=["#####..","######.","##..###","##...##","##..###","######.","#####..","##.##..","##.###.","##..##.","##..###","##...##"]
A=["....#....","...###...","...###...","..##o##..","..##o##..","..##o##..",".##ooo##.",".#######.",".#######.","##ooooo##","##ooooo##","##ooooo##"]
STAR=["..*..","..*..","*****",".***.",".*.*."]
COLS,ROWS=22,40; grid={}
def put(L,top,left):
    for i,l in enumerate(L):
        for k,ch in enumerate(l):
            if ch!='.': grid[(top-i,left+k)]=ch
cx=15
put(Y,35,2); put(R,21,2); put(A,35,11); put(A,21,11); put(STAR,40,cx-2)
for c in (cx-1,cx,cx+1):
    grid[(22,c)]='o'; grid[(23,c)]='o'; grid[(9,c)]='t'; grid[(8,c)]='t'
CM={'#':GREEN,'o':SAGE if cfg['stage']=='tree' else WHITE,'t':BARK if cfg['stage']=='tree' else WHITE,'*':GOLD}
def color(j,c):
    if j==6: return GOLD
    return CM.get(grid.get((j,c)),WHITE)
rib=lambda c: 1 if (c%4) in (0,1) else -1
def sign(j,c):
    if j is None: return rib(c)
    return 1 if ((j,c) in grid or (j-1,c) in grid or j in (6,7)) else rib(c)
# --- linen cloth (height field first: yarn and knit rest on it)
from scipy.ndimage import map_coordinates, gaussian_filter
def cloth_height(nx,ny):
    X,Yy=np.meshgrid(np.linspace(-9,31,nx),np.linspace(-40,46,ny),indexing='ij'); h=np.zeros_like(X); r2=np.random.default_rng(cfg.get('cseed',5))
    def wr(p0,p1,bend,amp,w,asym=.35):
        p0,p1=np.array(p0,float),np.array(p1,float); L=np.linalg.norm(p1-p0); t=(p1-p0)/L; n=np.array([-t[1],t[0]])
        al=((X-p0[0])*t[0]+(Yy-p0[1])*t[1])/L; d=(X-p0[0])*n[0]+(Yy-p0[1])*n[1]-bend*4*al*(1-al)-.18*np.sin(al*9+p0[0])
        ww=w*(.7+.9*np.clip(al,0,1)); env=np.clip(np.sin(np.pi*np.clip(al,0,1)),0,1)**.8
        k=np.where(d>0,ww*(1+asym),ww*(1-asym)); return amp*env/np.cosh(d/k)**2
    # soft folds of a cloth that was tied around something: mostly below / around the piece
    for a in [((-8,-6),(17,-24),1.6,.62,.85),((-7,-15),(24,-34),-1.8,.52,1.0),((6,-12),(30,-19),1.2,.44,.75),((30,-2),(14,-13),-1.0,.36,.6),
              ((-9,-22),(9,-38),1.0,.5,.9),((24,-9),(31,-33),1.2,.42,.8),((-9,36),(12,44),-.8,.5,.9),((14,45),(31,34),1.0,.55,.9),((-8,24),(-3.0,-4),.5,.26,.7),((25.6,22),(30,-2),-.6,.34,.8)]: h+=wr(*a)
    for k in range(10):
        a=r2.uniform(0,np.pi); fr=r2.uniform(.05,.22); h+=.10/(1+fr*8)*np.sin((X*np.cos(a)+Yy*np.sin(a))*fr*2+r2.uniform(0,6)+.8*np.sin((X*np.sin(a)-Yy*np.cos(a))*fr*.7))
    # flat where the knit lies
    sm=lambda v: 1/(1+np.exp(-v)); m=sm((X+.5)*1.3)*sm((22.8-X)*1.3)*sm((Yy+1.2)*1.3)*sm((31-Yy)*1.3); h=h*(1-.88*m); return X,Yy,h
CXs,CYs,Hc=cloth_height(420,900) if q<.6 else cloth_height(840,1800)
GZ=-.50
def hz(x,y):
    x,y=np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(y,float)); return GZ+map_coordinates(Hc,[(x+9)/40*(Hc.shape[0]-1),(y+40)/86*(Hc.shape[1]-1)],order=1,mode='nearest')
K=Knit(COLS,ROWS,sign,color,seed=cfg['seed'],r=.258,A=.205,H=.615,D=.225,C=.72,relief=.17,ppst=20 if q<.6 else 26)
rng=np.random.default_rng(5); parts=[]
kw=dict(plies=3,fibres=int(20+44*q),fibre_r=.0072*(1+(1-q)*1.2),twist=.55,fuzz=int(40+120*q),ply_fill=.62,fuzz_len=(.25,.85))
yn=(ROWS-1)*K.C+K.H+.62; zn=.20; RN=.40
rows=range(1,ROWS+1) if cfg['view']!='top' else range(30,ROWS+1)
for j in rows:
    P,c,i,f=K.row_curve(j,top_needle=(yn,zn,RN+K.r*.88) if j==ROWS else None)
    if j==ROWS: PL=P
    parts+=yarnify(P,K.r,rng,color=c,**kw)
    if j<ROWS:   # selvedge turns
        e=-1 if j%2 else 0; side=1 if j%2 else -1
        a=P[e]; b=K.row_curve(j+1)[0][e]
        arc=spline([a-np.array([side*.12,0,0]),a+np.array([side*.06,.10,.02]),(a+b)/2+np.array([side*.12,0,.05]),b+np.array([side*.06,-.10,.02]),b-np.array([side*.12,0,0])],22)
        parts+=yarnify(arc,K.r*.97,rng,color=np.repeat(c[e][None],22,0),**kw)
# cast-on rope
u=np.linspace(-.25,COLS+.25,COLS*16); dx,dy,dz=K.warp(u,u*0-K.H)
P=np.stack([u+dx,-K.H-.10+.17*np.cos(2*np.pi*u)+dy,.21*np.sin(2*np.pi*u)+dz],1)
parts+=yarnify(P,K.r*.95,rng,color=np.repeat([WHITE],len(u),0),**kw)
# working yarn: leaves last stitch (left edge), drifts down and out of frame
x0,y0,z0=PL[0]
t2=[(x0-.95,y0-1.5),(x0-1.45,y0-4.8),(x0-1.05,y0-9.5),(x0-1.65,y0-15.5),(x0-1.15,y0-21.5),(x0-1.55,y0-27.5),(x0+.6,y0-32.6),(x0+5.4,y0-34.3),(x0+11.5,y0-33.2),(x0+17.5,y0-34.3),(x0+22.6,y0-36.8),(x0+25.3,y0-41.5),(x0+25.9,y0-52)]
nt=1700 if q>.6 else 900
tail=spline([(x0+.10,y0,z0),(x0-.38,y0-.12,z0-.02)]+[(a,b,float(hz(a,b)[0])+K.r*.98) for a,b in t2],nt)
kk=np.clip((np.arange(nt)/nt-.045)/.03,0,1); tail[:,2]=tail[:,2]*(1-kk)+(hz(tail[:,0],tail[:,1])+K.r*.96)*kk
if cfg['view']!='top': parts+=yarnify(tail,K.r*1.06,rng,color=np.repeat([WHITE],len(tail),0),rad_scale=1+.10*smooth_noise(rng,1,len(tail),14)[0],**{**kw,'twist':.40,'fuzz':int(kw['fuzz']*2.2),'fuzz_len':(.2,.7),'loose':1.5})
add_hair('knit',parts,wool)
# --- needle (bamboo)
def mat_bamboo():
    m=bpy.data.materials.new('bamboo'); t=NT(m); tc=t.n('ShaderNodeTexCoord').outputs['Object']
    mp=t.n('ShaderNodeMapping',{'Vector':tc,'Scale':(.55,9.,9.)}).outputs[0]
    n1=t.n('ShaderNodeTexNoise',{'Vector':mp,'Scale':2.2,'Detail':6.,'Roughness':.62}).outputs[0]
    mp2=t.n('ShaderNodeMapping',{'Vector':tc,'Scale':(1.3,34.,34.)}).outputs[0]
    n2=t.n('ShaderNodeTexNoise',{'Vector':mp2,'Scale':1.6,'Detail':3.}).outputs[0]
    base=t.ramp(n1,[(.30,(.40,.215,.085)),(.52,(.56,.335,.145)),(.72,(.66,.43,.21))])
    dash=t.ramp(n2,[(.36,(.34,.19,.09)),(.45,(1,1,1))])
    c=t.mixrgb(.75,base,dash,'MULTIPLY')
    b=t.n('ShaderNodeBump',{'Height':n2,'Strength':.10,'Distance':.02}).outputs[0]
    p=t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.34,'Normal':b,'Coat Weight':.35,'Coat Roughness':.16}).outputs[0]
    t.out(p); return m
bam=mat_bamboo()
xl,xr=-2.05,COLS+2.55
prof=[(0,xl-.02),(.20,xl),(.33,xl+.06),(RN-.01,xl+.18),(RN,xl+.30)]+[(RN,x) for x in np.linspace(xl+.5,xr-1.9,40)]+[(RN*k,xr-1.9+t) for t,k in ((.35,.97),(.75,.88),(1.15,.72),(1.5,.52),(1.72,.35),(1.84,.20),(1.90,.08),(1.91,0))]
nd=lathe('needle',prof,bam,seg=96); nd.rotation_euler=(0,math.pi/2,0); nd.location=(0,yn,zn)
nd.data.transform(Matrix.Identity(4))
def mat_linen():
    m=bpy.data.materials.new('linen'); t=NT(m); tc=t.n('ShaderNodeTexCoord').outputs['Object']
    mp=t.n('ShaderNodeMapping',{'Vector':tc,'Rotation':(0,0,math.radians(2.2)),'Scale':(1/23.,)*3}).outputs[0]
    def img(f):
        nd=t.n('ShaderNodeTexImage',{'Vector':mp}); nd.image=bpy.data.images.load(OUT+f); nd.image.colorspace_settings.name='Non-Color'; nd.interpolation='Cubic'; return nd.outputs[0]
    al=img('linen_a.png'); hh=img('linen_h.png')
    n2=t.n('ShaderNodeTexNoise',{'Vector':tc,'Scale':.25,'Detail':4.}).outputs[0]
    dk=t.ramp(n2,[(.3,(.0065,.0175,.0140)),(.7,(.0090,.0225,.0180))]); lt=t.ramp(n2,[(.3,(.030,.056,.044)),(.7,(.037,.066,.051))])
    c=t.mixrgb(al,dk,lt)
    b=t.n('ShaderNodeBump',{'Height':hh,'Strength':.85,'Distance':.05}).outputs[0]
    d=t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.78,'Normal':b,'Specular IOR Level':.25,'Sheen Weight':.18,'Sheen Roughness':.4}).outputs[0]
    t.out(d); return m
mesh_grid('cloth',CXs,CYs,Hc+GZ,mat_linen())
CX,CY=11.0,6.3
area('key',(CX-22,CY+27,22),(CX-1,CY+5,0),7.5,cfg['keyp']*2.75,(1,.870,.71),spread=130)
area('fill',(CX+30,CY-14,30),(CX,CY,0),26,1100,(.70,.83,1.))
world((.52,.64,.80),cfg['envs'])
cam=camera((CX,CY-6,118),(CX,CY,0),lens=100); cam.data.sensor_fit='HORIZONTAL'; cam.data.sensor_width=36
cam.data.lens=36*118/28.4
s.view_settings.exposure=cfg['exp']
if cfg['save']: bpy.ops.wm.save_as_mainfile(filepath=cfg['save'])
render(cfg['name'],cfg['w'],cfg['h'],samples=cfg['spp'],border=cfg['border'])
