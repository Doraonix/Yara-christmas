from intro import *
SC='/tmp/claude-0/s/871220695623/scratchpad/'
cfg=json.loads(sys.argv[1]) if len(sys.argv)>1 else {}
reset(); bpy.context.scene.render.threads=cfg.get('th',4)
D=np.load(SC+'untie.npz'); F,G,na,sp=D['F'],D['G'],int(D['na']),D['split']; k=cfg.get('k',0)
kw={**yarn_kw(.8,.25),'twist':.45,'fuzz':190,'fuzz_len':(.2,.75),'loose':1.3}
t0=time.time()
if k is not None: add_hair('bow',yarn_from_sim(chain(F,G,na,sp,k),kw),mat_wool(transl=.45))
if cfg.get('inner'):
    import render_sprites as rs; r2=np.random.default_rng(43); n=900; Pv=rs.strand_v_curve(n); kv={**kw,'fibres':60}
    add_hair('sv',yarnify(Pv,KP['r']*1.06,r2,color=np.repeat([WHITE],n,0),**kv),mat_wool(transl=.45))
    a=np.linspace(-.15,2*np.pi*2.0,420); R=RN+KP['r']*.93; V0=needle_y(0); W=np.stack([8.98+1.04*np.clip(a/(2*np.pi*2),0,1),V0+R*np.cos(a),ZN-R*np.sin(a)],1)
    add_hair('hitch',yarnify(W,KP['r']*1.02,r2,color=np.repeat([WHITE],len(W),0),**kv),mat_wool(transl=.45))
add_parcel(mat_linen_uv(),**cfg.get('st',{})); add_table(); needle(needle_y(0),xl=.6,xr=21.4); lights(); cam(); print('build',time.time()-t0)
shoot(cfg.get('name','i0.png'),cfg.get('box',(-3.2,25.2,-24.4,37.0)),fw=cfg.get('fw',618),spp=cfg.get('spp',12))
