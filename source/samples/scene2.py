import os
import sys,json; sys.path.insert(0,'.')
from bl_common import *; from knitlib import *
cfg=dict(name='s2.png',w=412,h=892,spp=24,border=None,q=.3,key=1.,fst=.10,exp=0.,only=None)
if len(sys.argv)>1: cfg.update(json.loads(sys.argv[1]))
q=cfg['q']; s=reset(); s.cycles.transmission_bounces=14; s.cycles.max_bounces=16; s.cycles.transparent_max_bounces=24
rng=np.random.default_rng(7)
W=.268; PZ=.42           # stitch width in cm, plate surface height
a_,b_=1.50,1.42          # stadium: half straight, radius
# ---------- scarf path (plan) : overlap start on the front, one full turn, then the end peels off to the front-left
def stadium(t,off=0.):
    """t arc length from middle of front face going +x (counter-clockwise seen from above, front = -y)"""
    R=b_+off; per=4*a_+2*np.pi*b_; t=np.mod(t,per); 
    x=np.zeros_like(t);y=np.zeros_like(t)
    c1=t<a_; x=np.where(c1,t,x); y=np.where(c1,-R,y)
    m=(t>=a_)&(t<a_+np.pi*b_); th=(t-a_)/b_-np.pi/2; x=np.where(m,a_+R*np.cos(th),x); y=np.where(m,R*np.sin(th),y)
    m=(t>=a_+np.pi*b_)&(t<3*a_+np.pi*b_); u=t-a_-np.pi*b_; x=np.where(m,a_-u,x); y=np.where(m,R,y)
    m=(t>=3*a_+np.pi*b_)&(t<3*a_+2*np.pi*b_); th=(t-3*a_-np.pi*b_)/b_+np.pi/2; x=np.where(m,-a_+R*np.cos(th),x); y=np.where(m,R*np.sin(th),y)
    m=t>=3*a_+2*np.pi*b_; x=np.where(m,-a_+(t-3*a_-2*np.pi*b_),x); y=np.where(m,-R,y); return np.stack([x,y],-1)
per=4*a_+2*np.pi*b_
t=np.linspace(.55,per+.35,500); prog=np.clip((t-(per-2.2))/1.6,0,1); prog=prog*prog*(3-2*prog)
body=stadium(t,0.)+0; nrm=np.gradient(body,axis=0); nrm/=np.linalg.norm(nrm,axis=1,keepdims=True); out=np.stack([nrm[:,1],-nrm[:,0]],1)
body=body+out*(.40*prog)[:,None]
e=body[-1]; tail=np.array([e+np.array([.55,-.03]),e+np.array([1.15,-.20]),e+np.array([1.85,-.62]),e+np.array([2.55,-1.05]),e+np.array([3.25,-1.22]),e+np.array([3.9,-1.10])])
path=spline(np.vstack([body[::10],e[None],tail]),2400)
sl=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]); LEN=sl[-1]
s_e=sl[np.argmin(np.linalg.norm(path-e,axis=1)+ (np.arange(len(path))<1200)*9)]
T2=np.gradient(path,axis=0); T2/=np.linalg.norm(T2,axis=1,keepdims=True); O2=np.stack([T2[:,1],-T2[:,0]],1)
COLS=12; C=.72; ROWS=int(LEN/(W*C))-1
rib=lambda c: 1 if ((c+1)%4) in (0,1) else -1
K=Knit(COLS,ROWS,lambda j,c:rib(c),lambda j,c:(.93,.885,.80),seed=4,r=.262,A=.205,H=.615,D=.225,C=C,relief=.18,ppst=16 if q<.5 else 24)
def wrap(P):
    """knit coords (W units) -> world cm"""
    hgt=P[:,0]*W; l=np.clip(P[:,1]*W+.17,0,LEN); z=P[:,2]*W
    px=np.interp(l,sl,path[:,0]);py=np.interp(l,sl,path[:,1]); ox=np.interp(l,sl,O2[:,0]);oy=np.interp(l,sl,O2[:,1])
    f=np.clip((l-(s_e-.1))/(LEN-s_e),0,1); f=f*f*(3-2*f); psi=f*math.radians(74)      # end of scarf flops outward onto plate
    # height direction leans outward ; surface normal rotates with it
    hx,hy,hz=np.sin(psi)*ox,np.sin(psi)*oy,np.cos(psi); nx,ny,nz=np.cos(psi)*ox,np.cos(psi)*oy,-np.sin(psi)
    zz=np.where(f>0,-z,z)*1.; zz=z
    lift=.12+.16*f; g=np.stack([px+hx*hgt+nx*zz,py+hy*hgt+ny*zz,PZ+lift+hz*hgt+nz*zz],1)
    sag=f*.10*np.sin(P[:,0]/COLS*np.pi); g[:,2]+=sag
    return g
kw=dict(plies=3,fibres=int(18+42*q),twist=.55/W,fuzz=int((40+120*q)/W),ply_fill=.62,fuzz_len=(.25*W,.80*W),fibre_r=.0072*W*(1+(1-q)*1.2))
parts=[]; r=K.r*W
for j in range(1,ROWS+1):
    P,c,i,f=K.row_curve(j); parts+=yarnify(wrap(P),r,rng,color=c,**kw)
    if j<ROWS:
        ee=-1 if j%2 else 0; side=1 if j%2 else -1; A0=P[ee]; B0=K.row_curve(j+1)[0][ee]
        arc=spline([A0-np.array([side*.12,0,0]),A0+np.array([side*.06,.10,.02]),(A0+B0)/2+np.array([side*.12,0,.05]),B0+np.array([side*.06,-.10,.02]),B0-np.array([side*.12,0,0])],18)
        parts+=yarnify(wrap(arc),r*.97,rng,color=np.repeat(c[:1],18,0),**kw)
# bound-off chain at the visible end
u=np.linspace(-.2,COLS+.2,COLS*16); yb=(ROWS-1)*C+K.H+.10
P=np.stack([u,yb+.17*np.cos(2*np.pi*u),.21*np.sin(2*np.pi*u)],1); parts+=yarnify(wrap(P),r*.95,rng,color=np.repeat([[.93,.885,.80]],len(u),0),**kw)
if cfg['only']!='nowool': add_hair('scarf',parts,mat_wool(transl=.45))
# ---------- ikura: position based packing inside the band
N=66; R=rng.uniform(.335,.375,N); floor=PZ+2.32; rim=PZ+.12+COLS*W
p=np.stack([rng.uniform(-2.2,2.2,N),rng.uniform(-.75,.75,N),floor+.4+np.arange(N)*.035],1)
ai,bi=a_,b_-.36
for it in range(900):
    p[:,2]-=.012; p[:,:2]*=.9992
    for _ in range(3):
        d=p[:,None]-p[None]; L=np.linalg.norm(d,axis=2)+np.eye(N)*9; ov=np.clip((R[:,None]+R[None])*.965-L,0,None); p+=(d/L[...,None]*ov[...,None]*.5).sum(1)*.62
        p[:,2]=np.maximum(p[:,2],floor+R*.96)
        cx=np.clip(p[:,0],-ai,ai); dx=p[:,0]-cx; dy=p[:,1]; rr=np.hypot(dx,dy)+1e-9; lim=bi-R*.93+np.clip(p[:,2]-rim,0,1)*.55; k=np.where(rr>lim,lim/rr,1); p[:,0]=cx+dx*k; p[:,1]=dy*k
print('ikura top',p[:,2].max()-rim, 'rim',rim)
def ikura_mat():
    m=bpy.data.materials.new('ikura'); t=NT(m); oi=t.n('ShaderNodeObjectInfo').outputs['Random']
    body=t.ramp(oi,[(0,(.95,.235,.030)),(.5,(.98,.300,.045)),(1,(1.,.365,.070))])
    gl=t.n('ShaderNodeBsdfGlass',{'Color':(1.,.86,.62,1),'Roughness':.03,'IOR':1.20}).outputs[0]
    ss=t.n('ShaderNodeSubsurfaceScattering',{'Color':body,'Scale':.22,'Radius':(1.,.42,.12)}).outputs[0]
    tl=t.n('ShaderNodeBsdfTranslucent',{'Color':body}).outputs[0]
    gel=t.n('ShaderNodeMixShader',{0:.45,1:ss,2:tl}).outputs[0]
    lw=t.n('ShaderNodeLayerWeight',{'Blend':.35}).outputs['Facing']
    k=t.math('ADD',.26,t.math('MULTIPLY',lw,.42)); inner=t.n('ShaderNodeMixShader',{0:k,1:gl,2:gel}).outputs[0]
    sp=t.n('ShaderNodeBsdfAnisotropic',{'Color':(1,1,1,1),'Roughness':.045}).outputs[0]; fr=t.n('ShaderNodeFresnel',{'IOR':1.40}).outputs[0]
    wet=t.n('ShaderNodeMixShader',{0:fr,1:inner,2:sp}).outputs[0]
    lp=t.n('ShaderNodeLightPath').outputs['Is Shadow Ray']; tr=t.n('ShaderNodeBsdfTransparent',{'Color':(1.,.66,.30,1)}).outputs[0]
    mx=t.n('ShaderNodeMixShader',{0:lp,1:wet,2:tr}).outputs[0]
    va=t.n('ShaderNodeVolumeAbsorption',{'Color':(1.,.42,.055,1),'Density':1.25}).outputs[0]
    t.out(mx,vol=va); return m
def nucleus_mat():
    m=bpy.data.materials.new('nuc'); t=NT(m); t.out(t.n('ShaderNodeBsdfPrincipled',{'Base Color':(.62,.045,.008,1),'Roughness':.6,'Subsurface Weight':.8,'Subsurface Radius':(.12,.03,.01),'Subsurface Scale':1.}).outputs[0]); return m
im,nm=ikura_mat(),nucleus_mat()
bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=1); base=bpy.context.object; bpy.ops.object.shade_smooth(); me=base.data; me.materials.append(im); bpy.data.objects.remove(base)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=1); b2=bpy.context.object; bpy.ops.object.shade_smooth(); mn=b2.data; mn.materials.append(nm); bpy.data.objects.remove(b2)
for k in range(N):
    o=bpy.data.objects.new(f'ik{k}',me); link(o); o.location=p[k]; o.scale=R[k]*np.array([1+rng.uniform(-.03,.03),1+rng.uniform(-.03,.03),.965]); o.rotation_euler=rng.uniform(0,6,3)
    o2=bpy.data.objects.new(f'nu{k}',mn); link(o2); dr=rng.normal(0,1,3); dr[2]=abs(dr[2])+.4; dr/=np.linalg.norm(dr); o2.location=p[k]+dr*R[k]*.42; sc=R[k]*rng.uniform(.24,.34); o2.scale=(sc,sc,sc*.8)
# ---------- rice under the roe
def rice_mat():
    m=bpy.data.materials.new('rice'); t=NT(m); t.out(t.n('ShaderNodeBsdfPrincipled',{'Base Color':(.88,.85,.78,1),'Roughness':.28,'Subsurface Weight':.7,'Subsurface Radius':(.10,.08,.06),'Subsurface Scale':1.}).outputs[0]); return m
rm=rice_mat(); bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=1); br=bpy.context.object; bpy.ops.object.shade_smooth(); mr=br.data; mr.materials.append(rm); bpy.data.objects.remove(br)
for k in range(420):
    x,y=rng.uniform(-2.8,2.8),rng.uniform(-1.3,1.3); cx=np.clip(x,-ai,ai)
    if np.hypot(x-cx,y)>bi-.02: continue
    o=bpy.data.objects.new(f'ri{k}',mr); link(o); o.location=(x,y,floor-rng.uniform(.0,.42)); o.scale=(.31,.125,.115); o.rotation_euler=(rng.normal(0,.35),rng.normal(0,.35),rng.uniform(0,6.3))
# ---------- plate
def plate_mat():
    m=bpy.data.materials.new('glaze'); t=NT(m); tc=t.n('ShaderNodeTexCoord').outputs['Object']; sep=t.n('ShaderNodeSeparateXYZ',{0:tc})
    rad=t.n('ShaderNodeVectorMath',{0:tc},operation='LENGTH').outputs['Value']
    n1=t.n('ShaderNodeTexNoise',{'Vector':tc,'Scale':1.1,'Detail':7.,'Roughness':.62}).outputs[0]
    n2=t.n('ShaderNodeTexNoise',{'Vector':tc,'Scale':16.,'Detail':4.,'Roughness':.7}).outputs[0]
    v=t.n('ShaderNodeTexVoronoi',{'Vector':tc,'Scale':7.5}).outputs['Distance']
    c=t.ramp(n1,[(.32,(.010,.011,.013)),(.62,(.022,.020,.020)),(.80,(.045,.032,.024))])
    rr=t.math('ADD',rad,t.math('MULTIPLY',n1,.55)); rust=t.ramp(rr,[(0,(0,0,0)),(1,(0,0,0))]) if 0 else None
    e=t.math('SUBTRACT',rr,6.30); e=t.math('MULTIPLY',e,4.0,clamp=True); c=t.mixrgb(t.math('MULTIPLY',e,.85),c,(.12,.052,.024))
    sp=t.ramp(v,[(.05,(1,1,1)),(.11,(0,0,0))]); c=t.mixrgb(t.math('MULTIPLY',sp,.35),c,(.16,.11,.075))
    ro=t.math('ADD',t.math('MULTIPLY',n2,.22),t.math('ADD',.17,t.math('MULTIPLY',e,.25)))
    h=t.math('ADD',t.math('MULTIPLY',n2,.25),t.math('MULTIPLY',n1,1.)); b=t.n('ShaderNodeBump',{'Height':h,'Strength':.22,'Distance':.06}).outputs[0]
    t.out(t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':ro,'Normal':b,'Specular IOR Level':.6}).outputs[0]); return m
pr=[(0,PZ),(2,PZ+.004),(4,PZ+.03),(5.0,PZ+.09),(5.7,PZ+.22),(6.12,PZ+.40),(6.27,PZ+.46),(6.36,PZ+.45),(6.38,PZ+.38),(6.2,PZ+.16),(5.6,PZ-.10),(4.4,PZ-.24),(3.7,PZ-.28),(3.65,PZ-.40),(3.4,PZ-.42),(3.3,PZ-.28),(0,PZ-.26)]
pr=spline(pr,150); lf=rng.uniform(0,6.28,6)
def jit(th,r_,z_):
    k=np.clip(r_/6.3,0,1)**2; return k*(.085*np.sin(2*th+lf[0])+.05*np.sin(3*th+lf[1])+.022*np.sin(7*th+lf[2])),k*(.045*np.sin(2*th+lf[3])+.03*np.sin(5*th+lf[4]))+.0045*np.sin(r_*6.6-th+lf[5])*np.clip(r_,0,1)*np.clip(6.2-r_,0,1)
plate=lathe('plate',pr,plate_mat(),seg=256,jitter=jit)
# ---------- counter
def wood():
    m=bpy.data.materials.new('wood'); t=NT(m); tc=t.n('ShaderNodeTexCoord').outputs['Object']
    mp=t.n('ShaderNodeMapping',{'Vector':tc,'Scale':(.035,.42,.42)}).outputs[0]
    n=t.n('ShaderNodeTexNoise',{'Vector':mp,'Scale':1.,'Detail':3.,'Distortion':.4}).outputs[0]
    ring=t.math('FRACT',t.math('MULTIPLY',n,13.)); ring=t.ramp(ring,[(0,(.15,.15,.15)),(.62,(.55,.55,.55)),(.93,(1,1,1)),(1,(.15,.15,.15))])
    mp2=t.n('ShaderNodeMapping',{'Vector':tc,'Scale':(.55,17.,17.)}).outputs[0]; f=t.n('ShaderNodeTexNoise',{'Vector':mp2,'Scale':1.,'Detail':5.,'Roughness':.65}).outputs[0]
    k=t.math('ADD',t.math('MULTIPLY',ring,.55),t.math('MULTIPLY',f,.60))
    c=t.ramp(k,[(.25,(.235,.125,.058)),(.55,(.155,.075,.033)),(.85,(.085,.038,.017))])
    b=t.n('ShaderNodeBump',{'Height':k,'Strength':.16,'Distance':.02}).outputs[0]
    t.out(t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',.36,t.math('MULTIPLY',f,.16)),'Normal':b,'Specular IOR Level':.45}).outputs[0]); return m
X,Y=np.meshgrid(np.linspace(-90,90,3),np.linspace(-60,140,3),indexing='ij'); mesh_grid('counter',X,Y,X*0,wood(),smooth=False)
# ---------- place card
from PIL import Image,ImageDraw,ImageFont
im_=Image.new('RGB',(1680,1080),(232,224,208)); d=ImageDraw.Draw(im_)
F=os.environ.get('YARA_FONTS','fonts/')
fy=ImageFont.truetype(F+'npm/corm.ttf',430); fz=ImageFont.truetype(F+'deb/x_fonts-noto-cjk-extra/usr/share/fonts/opentype/noto/NotoSerifCJK-Medium.ttc',104,index=2)
fy=ImageFont.truetype(F+'npm/corm.ttf',600); d.text((840,520),'Yara',font=fy,fill=(34,26,22),anchor='mm'); im_.save(OUT+'card.png')
def cardmat():
    m=bpy.data.materials.new('card'); t=NT(m); uv=t.n('ShaderNodeUVMap').outputs[0]; nd=t.n('ShaderNodeTexImage',{'Vector':uv}); nd.image=bpy.data.images.load(OUT+'card.png'); nd.extension='EXTEND'
    tc=t.n('ShaderNodeTexCoord').outputs['Object']; n=t.n('ShaderNodeTexNoise',{'Vector':tc,'Scale':14.,'Detail':6.}).outputs[0]; b=t.n('ShaderNodeBump',{'Height':n,'Strength':.25,'Distance':.03}).outputs[0]
    t.out(t.n('ShaderNodeBsdfPrincipled',{'Base Color':nd.outputs[0],'Roughness':.8,'Normal':b,'Subsurface Weight':.15,'Subsurface Radius':(.05,.04,.03)}).outputs[0]); return m
cw,ch=5.0,3.2; nu,nv=30,20; U,V=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij')
bend=.05*np.sin(np.pi*U); th=math.radians(17)
card=mesh_grid('card',(U-.5)*cw,V*ch*math.sin(th)-bend,V*ch*math.cos(th)+.01,cardmat())
uvl=card.data.uv_layers.new(name='UVMap'); vi=np.zeros(len(card.data.loops),np.int32); card.data.loops.foreach_get('vertex_index',vi); uvs=np.stack([U.ravel(),V.ravel()],1)[vi]; uvl.data.foreach_set('uv',uvs.astype(np.float32).ravel())
so=card.modifiers.new('t','SOLIDIFY'); so.thickness=.045; so.offset=1
back=mesh_grid('cardb',(U-.5)*cw,2*ch*math.sin(th)-V*ch*math.sin(th)+.05,V*ch*math.cos(th)+.01,cardmat())
for o in (card,back): o.location=(-2.55,9.4,0); o.rotation_euler=(0,0,math.radians(10))
# sushi orientation
piv=bpy.data.objects.new('piv',None); link(piv)
for o in list(s.objects):
    if o.name.startswith(('ik','nu','ri','scarf')): o.parent=piv
piv.rotation_euler=(0,0,math.radians(-24)); piv.location=(-.25,.35,0)
# ---------- light: one pendant over the counter, slightly behind; faint bounce from the front
K_=cfg['key']
def spot(n,loc,tgt,e,col,ang,blend,soft):
    l=bpy.data.lights.new(n,'SPOT'); l.energy=e*K_; l.color=col; l.spot_size=math.radians(ang); l.spot_blend=blend; l.shadow_soft_size=soft; o=bpy.data.objects.new(n,l); link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-o.location).to_track_quat('-Z','Y').to_euler(); return o
spot('pend',(-13.5,-3.5,24),(.2,.8,1),58000,(1,.81,.59),40,.95,1.5)
spot('rim',(8.5,17,15),(.2,.4,3.1),15000,(1,.76,.50),17,1.,1.3)
area('front',(12,-24,15),(0,0,2),14,1150*K_,(1,.86,.72)); world((.30,.36,.48),.07)
TG=(.35,2.15,1.9); cam=camera((.35,-40,29.0),TG,lens=100,up='Y'); D=(Vector(TG)-cam.location).length
cam.data.sensor_fit='HORIZONTAL'; cam.data.lens=36*D/11.6; cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=cfg['fst']*cam.data.lens/100; cam.data.dof.aperture_blades=9
fo=bpy.data.objects.new('foc',None); link(fo); fo.location=(-.2,-.9,PZ+3.0); cam.data.dof.focus_object=fo
s.view_settings.exposure=cfg['exp']
render(cfg['name'],cfg['w'],cfg['h'],samples=cfg['spp'],border=cfg['border'])
