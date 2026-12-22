"""开场：亚麻布包裹。布的每个点都有自己在「完全铺平」时的位置（就是样图那块布），折起来、滚开都只是把它搬过去，
所以最后一帧和后面织毛线时的布完全一致。"""
from gift import *
KX,KY=11.0,5.6                       # centre of the bow
HX,HY0,HY1=11.0,-6.9,18.1            # parcel: x = KX±HX, y = HY0..HY1
SIDE=9.4; TOPL,BOTL=17.2,16.4        # lengths of the flaps
TZ=GZ-.06                            # table level
sst=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def roll(s,c,R):
    """a strip of cloth being turned over: flat up to c, a half circle of radius R, then lying back on top. returns outward position, height, and the normal"""
    ph=np.clip((s-c)/np.maximum(R,1e-6),0,np.pi); over=np.maximum(s-c-np.pi*R,0); fl=np.minimum(s,c)
    x=np.where(s<c,s,c+R*np.sin(ph)-over); z=np.where(s<c,0,R*(1-np.cos(ph))); return x,z,-np.sin(ph),np.cos(ph)*np.where(s<c,1,1)
def noise1(x,seed,k):
    r=np.random.default_rng(seed); return sum(r.normal(0,1)/(i+1)**.7*np.sin(x*k*(i+1)*(1+.2*r.uniform())+r.uniform(0,6.28)) for i in range(5))*.5
def cloth_state(top=0.,bot=0.,left=0.,right=0.,tie=1.,nu=430,nv=640):
    """0 = folded, 1 = lying open. tie: how tightly the yarn squeezes the parcel"""
    u=np.linspace(KX-HX-SIDE,KX+HX+SIDE,nu); v=np.linspace(HY0-BOTL,HY1+TOPL,nv); U,V=np.meshgrid(u,v,indexing='ij')
    ez=lambda p: p
    # wavy, slightly hand-cut edges
    # --- 1. sides, in the plane across the strip
    over_n=np.clip(np.abs(U-KX)-HX,0,None); ridge=.20+1.06*np.exp(-((V-needle_y(0))/1.05)**2)*sst(.0,.9,over_n)       # the needle shows through the folded sides
    X=U.copy(); Zs=np.zeros_like(U); NXs=np.zeros_like(U)
    for sg,p in ((-1,left),(1,right)):
        s=(U-KX)*sg-HX; m=s>0; 
        lead=1-.16*((V-4.)/28.)**2+.05*noise1(V,3+sg,.22)                               # the hand holds the flap near the middle
        pp=np.clip(p*1.10*lead,0,1); R=np.where(p<=0,ridge*.5,ridge*.5*(1-sst(0,.25,pp))+(.20+3.0*np.sin(np.pi*pp)**.9)*sst(0,.25,pp)*(1-sst(.86,1,pp)*.9))
        c=SIDE*pp; xo,zo,nx,_=roll(s,c,R); X=np.where(m,KX+sg*(HX+xo),X); Zs=np.where(m,zo,Zs)
    # --- 2. top and bottom flaps carry the folded sides with them
    Y=V.copy(); Z=Zs.copy()
    for sg,h,L,p,Rc in ((1,HY1,TOPL,top,.66),(-1,-HY0,BOTL,bot,.55)):
        s=V*sg-h; m=s>0; lead=1-.13*((X-KX)/11.)**2*np.sign(1)+.035*noise1(X,11+sg,.35)
        pp=np.clip(p*1.10*lead,0,1); Rk=Rc; R=Rk*(1-sst(0,.3,pp))+(.25+4.4*np.sin(np.pi*pp)**.85)*sst(0,.3,pp)*(1-sst(.86,1,pp)*.9) if p>0 else np.full_like(X,Rk)
        c=L*pp; yo,zo,ny,nz=roll(s,c,R); Y=np.where(m,sg*(h+yo+Zs*ny),Y); Z=np.where(m,zo+Zs*nz,Z)
    # --- 3. soft body of the closed parcel: a pillow squeezed by the yarn, with gathers running away from it
    clo=(1-sst(.0,.35,max(top,bot)))
    if clo>0:
        cyc=(HY0+HY1)/2; hx,hy=HX,(HY1-HY0)/2; d=Y-KY; ax,ay=np.abs(X-KX),np.abs(Y-cyc); lift=np.clip(Z/1.2,0,1)
        qx,qy=np.maximum(ax-hx+2.4,0)/2.4,np.maximum(ay-hy+2.4,0)/2.4; rr=np.clip((qx**3+qy**3)**(1/3),0,1.15)                  # rounded shoulders
        half=np.where(d>0,(HY1-KY),(KY-HY0)); w=np.clip(np.abs(d)/half,0,1); pillow=np.sin(np.pi*np.clip(w,0,1)**.62)**.8*(1-rr**3).clip(0,1)
        pinch=np.exp(-(np.abs(d)/.95)**1.6)
        # gathers: folds start sharp at the band and fade into the pillow
        def fold(x,f,ph,sh): c=.5+.5*np.sin(x*f+ph); return c**sh
        xs=X-KX+.10*d*np.sin(X*.5+1.); g=.30*fold(xs,1.45,.6+.9*noise1(X,21,.35),2.2)+.17*fold(xs,2.6,2.+1.2*noise1(X,22,.5),1.8)
        side=np.sign(d); fade=np.exp(-np.abs(d)/(2.5+1.0*noise1(X+side*9,24,.6)))*(1-.55*pinch)
        r=np.hypot(X-KX,(Y-KY)*1.15)+1e-3; th=np.arctan2(Y-KY,X-KX); star=(.5+.5*np.sin(th*9+.8*np.sin(r*.35)+1.1))**2.4*np.exp(-r/4.6)*np.clip(r/1.6,0,1)
        ed=np.exp(-(hx-ax).clip(0,None)/2.2)*np.exp(-np.abs(d)/2.6)*(.5+.5*np.sin(d*3.1+side))                              # small creases where the yarn goes over the edge
        big=.16*noise1(X*.42+Y*.22,31,.5)+.13*noise1(Y*.40-X*.20,32,.55)+.07*noise1(X*.8+Y*.6,33,.9)
        dz=.62*pillow-.52*rr**2.6-tie*.50*pinch+tie*(1.15*g*fade+.30*star+.16*ed)*(1-.6*rr**2)+big*(1-.6*pinch)*(1-.5*rr)
        Z=Z+clo*lift*dz
        # the outline gives a little: drawn in by the yarn, wavy elsewhere
        k=clo*np.clip(ax/hx,0,1.1)**4; lay=(1-lift)*.16; X=X-np.sign(X-KX)*k*(lay+tie*.50*np.exp(-(d/1.7)**2)+.13*noise1(Y,41,.33)+.5*np.clip(qy,0,1)**5); k=clo*np.clip(ay/hy,0,1.1)**4; Y=Y-np.sign(Y-cyc)*k*(lay+.13*noise1(X,42,.30)+.5*np.clip(qx,0,1)**5)
    # --- 4. hem all round the edge
    e=np.minimum.reduce([U-u[0],u[-1]-U,V-v[0],v[-1]-V]); hem=sst(.62,.50,e)*.05-.035*np.exp(-((e-.56)/.05)**2)
    # --- 5. where it already lies open it is the cloth of the sample
    hf=hz(U.ravel(),V.ravel()).reshape(U.shape)-GZ; opened=np.ones_like(U); 
    for sg,p in ((-1,left),(1,right)): s=(U-KX)*sg-HX; opened=np.where(s>0,opened*sst(.80,1.0,p),opened)
    for sg,h,L,p in ((1,HY1,TOPL,top),(-1,-HY0,BOTL,bot)): s=V*sg-h; opened=np.where(s>0,opened*sst(.80,1.0,p),opened)
    fin=opened*sst(.55,1.,min(1.,(top+bot+left+right)/4))
    Z=Z+hem*(1-.0*fin)+hf*fin; return U,V,X,Y,np.maximum(Z+GZ,TZ+.02)
def mat_linen_uv():
    m=mat_linen(); t=m.node_tree; tc=[n for n in t.nodes if n.type=='TEX_COORD'][0]; a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='flat'
    for l in list(t.links):
        if l.from_node==tc: t.links.new(a.outputs['Vector'],l.to_socket)
    return m
def add_parcel(mat,prev=None,**st):
    U,V,X,Y,Z=cloth_state(**st); o=mesh_grid('parcel',X,Y,Z,mat); at=o.data.attributes.new('flat','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',np.stack([U,V,U*0],-1).astype(np.float32).ravel()); return o
def mat_table():
    m=bpy.data.materials.new('table'); t=NT(m); tc=t.n('ShaderNodeTexCoord').outputs['Object']
    mp=t.n('ShaderNodeMapping',{'Vector':tc,'Rotation':(0,0,math.radians(91.)),'Scale':(.020,.30,.3)}).outputs[0]
    w=t.n('ShaderNodeTexNoise',{'Vector':mp,'Scale':2.4,'Detail':8.,'Roughness':.62,'Distortion':.9}).outputs[0]
    mp2=t.n('ShaderNodeMapping',{'Vector':tc,'Rotation':(0,0,math.radians(91.)),'Scale':(.10,3.2,3.2)}).outputs[0]
    f=t.n('ShaderNodeTexNoise',{'Vector':mp2,'Scale':3.,'Detail':5.,'Roughness':.7}).outputs[0]
    c=t.ramp(w,[(.28,(.0072,.0045,.0031)),(.50,(.0140,.0086,.0056)),(.72,(.0225,.0138,.0086))]); c=t.mixrgb(.6,c,t.ramp(f,[(.35,(.35,.35,.35)),(.55,(1,1,1))]),'MULTIPLY')
    b=t.n('ShaderNodeBump',{'Height':f,'Strength':.22,'Distance':.05}).outputs[0]
    t.out(t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.82,'Normal':b,'Specular IOR Level':.10}).outputs[0]); return m
def add_table():
    X,Y=np.meshgrid(np.linspace(-60,80,3),np.linspace(-80,90,3),indexing='ij'); return mesh_grid('table',X,Y,X*0+TZ,mat_table(),smooth=False)
_top=None
def parcel_top(tie=1.):
    """height of the closed parcel seen from above, on a grid: the yarn is laid onto it"""
    U,V,X,Y,Z=cloth_state(tie=tie); g=.12; gx=np.arange(KX-HX-1,KX+HX+1,g); gy=np.arange(HY0-1,HY1+1,g); H=np.full((len(gx),len(gy)),-9.)
    np.maximum.at(H,(np.clip(((X-gx[0])/g).round().astype(int),0,len(gx)-1).ravel(),np.clip(((Y-gy[0])/g).round().astype(int),0,len(gy)-1).ravel()),Z.ravel())
    from scipy.ndimage import gaussian_filter as gf, maximum_filter as mf, binary_erosion as be
    ins=H>-8; ins=mf(ins.astype(float),3)>0; F=np.where(H<-8,mf(H,5),H); F=np.where(F<-8,TZ,F); return gx,gy,gf(F,1.6),gf(ins.astype(float),1.2)
def yarn_from_sim(P,na,kw,r=.285,tie=1.):
    """P: particles of one time step in bow coordinates (top of the parcel at z=0). Fixed counts and seeds: the same fibres in every frame"""
    global _top
    if _top is None or _top[0]!=tie: _top=(tie,parcel_top(tie))
    gx,gy,H,ins=_top[1]; out=[]; from scipy.interpolate import CubicSpline; from scipy.ndimage import gaussian_filter1d as g1
    for k,(a,b) in enumerate(((0,na),(na,len(P)))):
        q=P[a:b]+np.array([KX,KY,0.]); ij=[(q[:,0]-gx[0])/(gx[1]-gx[0]),(q[:,1]-gy[0])/(gy[1]-gy[0])]
        h=map_coordinates(H,ij,order=1,mode='nearest'); on=map_coordinates(ins,ij,order=1,mode='constant',cval=0.)
        xe=HX-.86; inside=np.abs(q[:,0]-KX)<xe; first=int(np.argmax(inside)); 
        up=sst(-.55,.15,q[:,2])*on; z=(h+q[:,2])*up+(TZ+q[:,2]+1.40)*(1-up); z=np.maximum(z,np.where(on>.5,h+r*.80,TZ+r*.9)); q[:,2]=np.maximum(g1(z,1.6),TZ+r*.85)
        if first>0:
            sg=-1 if k==0 else 1; e=(first-np.arange(first))*.21; Rr=.50; ph=np.minimum(e/Rr,np.pi); x1=q[first,0]; z1=q[first,2]; q[:first,0]=x1+sg*Rr*np.sin(ph)-sg*np.maximum(e-np.pi*Rr,0); q[:first,2]=z1-Rr*(1-np.cos(ph)); q[:first,1]=q[first,1]+(q[:first,1]-q[first,1])*.3
        n=len(q); t=np.linspace(0,n-1,int(n*1.6)); q=CubicSpline(np.arange(n),q)(t); out+=yarnify_fixed(q,r,k,n*.21,kw)
    return out
def yarnify_fixed(q,r,seed,L0,kw):
    """yarnify with every random draw independent of the current length, so that nothing flickers between frames"""
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; sc=L0/s[-1]
    p=yarnify(q*sc,r*sc,np.random.default_rng(700+seed),color=np.repeat([WHITE],len(q),0),rad_scale=1+.08*smooth_noise(np.random.default_rng(710+seed),1,len(q),int(L0/2.5))[0],**kw)
    return [(a/sc,b/sc,c) for a,b,c in p]
