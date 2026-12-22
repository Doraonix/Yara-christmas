import bpy, numpy as np, math, time, sys
from mathutils import Vector, Matrix, Euler

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'
    s.render.threads_mode='FIXED'; s.render.threads=4
    s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.02
    s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'
    try:
        s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'; s.cycles.denoising_prefilter='ACCURATE'
    except Exception as e: print(e)
    s.cycles.max_bounces=8; s.cycles.diffuse_bounces=4; s.cycles.glossy_bounces=4; s.cycles.transmission_bounces=6
    s.cycles.transparent_max_bounces=16
    s.cycles.caustics_reflective=False; s.cycles.caustics_refractive=False
    s.cycles.sample_clamp_indirect=6
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    s.render.film_transparent=False
    s.render.use_persistent_data=False
    return s

def link(o,coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o

def add_hair(name, parts, mat):
    """parts: list of (pos(n,m,3), rad(n,m), col(n,m,3)) -> one hair-curves object"""
    sizes=[]; P=[];R=[];C=[]
    for p,r,c in parts:
        n,m=p.shape[:2]; sizes+= [m]*n; P.append(p.reshape(-1,3)); R.append(r.reshape(-1)); C.append(c.reshape(-1,3))
    P=np.concatenate(P).astype(np.float32);R=np.concatenate(R).astype(np.float32);C=np.concatenate(C).astype(np.float32)
    h=bpy.data.hair_curves.new(name); h.add_curves(sizes)
    h.attributes['position'].data.foreach_set('vector',P.ravel())
    a=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',R)
    c=h.attributes.new('ycol','FLOAT_COLOR','POINT'); c.data.foreach_set('color',np.concatenate([C,np.ones((len(C),1),np.float32)],1).ravel())
    h.materials.append(mat); o=bpy.data.objects.new(name,h); link(o)
    print(f'{name}: {len(sizes)} curves, {len(P)/1e6:.2f}M pts'); return o

class NT:
    """tiny node helper"""
    def __init__(s,mat): 
        mat.use_nodes=True; s.m=mat; s.t=mat.node_tree; s.t.nodes.clear(); s.x=0
    def n(s,kind,inputs=None,**kw):
        nd=s.t.nodes.new(kind); s.x+=180; nd.location=(s.x,0)
        for k,v in kw.items(): setattr(nd,k,v)
        for k,v in (inputs or {}).items():
            sock=nd.inputs[k]
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,sock)
            else: sock.default_value=v
        return nd
    def out(s,surf,disp=None,vol=None):
        o=s.n('ShaderNodeOutputMaterial'); 
        if surf is not None: s.t.links.new(surf,o.inputs['Surface'])
        if disp is not None: s.t.links.new(disp,o.inputs['Displacement'])
        if vol is not None: s.t.links.new(vol,o.inputs['Volume'])
    def math(s,op,a,b=0.,c=0.,clamp=False):
        nd=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,nd.inputs[i])
            else: nd.inputs[i].default_value=v
        return nd.outputs[0]
    def ramp(s,fac,stops,interp='LINEAR'):
        nd=s.n('ShaderNodeValToRGB'); s.t.links.new(fac,nd.inputs[0]); r=nd.color_ramp; r.interpolation=interp
        while len(r.elements)>1: r.elements.remove(r.elements[-1])
        r.elements[0].position=stops[0][0]; r.elements[0].color=(*stops[0][1],1)
        for p,c in stops[1:]:
            e=r.elements.new(p); e.color=(*c,1)
        return nd.outputs[0]
    def mixrgb(s,fac,a,b,blend='MIX'):
        nd=s.n('ShaderNodeMix',data_type='RGBA',blend_type=blend)
        for idx,v in ((0,fac),(6,a),(7,b)):
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,nd.inputs[idx])
            else: nd.inputs[idx].default_value=v if idx==0 else (*v,1) if len(v)==3 else v
        return nd.outputs[2]

def mat_wool(name='wool',transl=.35,sheen=.0):
    m=bpy.data.materials.new(name); t=NT(m)
    a=t.n('ShaderNodeAttribute',attribute_name='ycol').outputs['Color']
    d=t.n('ShaderNodeBsdfDiffuse',{'Color':a,'Roughness':.6}).outputs[0]
    tr=t.n('ShaderNodeBsdfTranslucent',{'Color':a}).outputs[0]
    mx=t.n('ShaderNodeMixShader',{0:transl,1:d,2:tr}).outputs[0]
    g=t.n('ShaderNodeBsdfAnisotropic',{'Color':(1,1,1,1),'Roughness':.55}).outputs[0]
    fr=t.n('ShaderNodeFresnel',{'IOR':1.35}).outputs[0]
    f2=t.math('MULTIPLY',fr,.55)
    mx2=t.n('ShaderNodeMixShader',{0:f2,1:mx,2:g}).outputs[0]
    t.out(mx2); return m

def area(name,loc,target,size,power,color=(1,1,1),size_y=None,spread=180):
    l=bpy.data.lights.new(name,'AREA'); l.energy=power; l.color=color; l.size=size
    if size_y: l.shape='RECTANGLE'; l.size_y=size_y
    l.spread=math.radians(spread)
    o=bpy.data.objects.new(name,l); link(o); o.location=loc
    d=(Vector(target)-Vector(loc)); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); return o

def world(color=(.05,.06,.07),strength=1.):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True
    b=w.node_tree.nodes['Background'] if 'Background' in w.node_tree.nodes else w.node_tree.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value=(*color,1); b.inputs[1].default_value=strength
    if not any(n.type=='OUTPUT_WORLD' for n in w.node_tree.nodes):
        o=w.node_tree.nodes.new('ShaderNodeOutputWorld'); w.node_tree.links.new(b.outputs[0],o.inputs[0])
    return w

def camera(loc,target,lens=85,ortho=None,up='Y'):
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); link(o); o.location=loc
    d=(Vector(target)-Vector(loc)); o.rotation_euler=d.to_track_quat('-Z',up).to_euler(); c.lens=lens
    if ortho: c.type='ORTHO'; c.ortho_scale=ortho
    c.clip_end=500; c.clip_start=.05
    bpy.context.scene.camera=o; return o

import os
OUT=os.environ.get('YARA_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'out','')
os.makedirs(OUT,exist_ok=True)
def render(path,w,h,samples=64,border=None,pct=100,exr=False):
    s=bpy.context.scene; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=pct
    s.cycles.samples=samples
    if border: s.render.use_border=True; s.render.use_crop_to_border=True; s.render.border_min_x,s.render.border_min_y,s.render.border_max_x,s.render.border_max_y=border
    else: s.render.use_border=False
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='16'
    s.render.filepath=path if path.startswith('/') else OUT+path; t=time.time(); bpy.ops.render.render(write_still=True); print(f'RENDER {path} {time.time()-t:.1f}s',flush=True)

def mesh_grid(name,X,Y,Z,mat,smooth=True,wrap_u=False):
    """structured grid mesh from arrays (nu,nv)"""
    nu,nv=X.shape; V=np.stack([X,Y,Z],-1).reshape(-1,3)
    iu=np.arange(nu if wrap_u else nu-1); iv=np.arange(nv-1); a,b=np.meshgrid(iu,iv,indexing='ij')
    i0=a*nv+b; i1=((a+1)%nu)*nv+b; F=np.stack([i0,i1,i1+1,i0+1],-1).reshape(-1,4)
    me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32))
    me.update(); me.validate()
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    if mat: me.materials.append(mat)
    o=bpy.data.objects.new(name,me); link(o); return o
def lathe(name,profile,mat,seg=192,axis='Z',jitter=None):
    """profile (n,2) radius,height"""
    p=np.asarray(profile,float); th=np.linspace(0,2*np.pi,seg,endpoint=False)
    R=p[None,:,0]*np.ones((seg,1)); Z=p[None,:,1]*np.ones((seg,1))
    if jitter is not None: dR,dZ=jitter(th[:,None],p[None,:,0],p[None,:,1]); R=R+dR; Z=Z+dZ
    return mesh_grid(name,R*np.cos(th)[:,None],R*np.sin(th)[:,None],Z,mat,wrap_u=True)
def spline(pts,n):
    """Catmull-Rom through pts -> n samples (uniform arc length)"""
    p=np.asarray(pts,float); p=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); out=[]
    for i in range(1,len(p)-2):
        t=np.linspace(0,1,60,endpoint=False)[:,None]
        out.append(.5*((2*p[i])+(-p[i-1]+p[i+1])*t+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t**2+(-p[i-1]+3*p[i]-3*p[i+1]+p[i+2])*t**3))
    q=np.vstack(out+[p[-2][None]]); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))])
    u=np.linspace(0,s[-1],n); return np.stack([np.interp(u,s,q[:,k]) for k in range(q.shape[1])],1)
