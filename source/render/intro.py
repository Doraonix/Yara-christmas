"""开场：亚麻布包裹。布的每个点都有自己在「完全铺平」时的位置（就是样图那块布），折起来、滚开都只是把它搬过去，
所以最后一帧和后面织毛线时的布完全一致。"""
from gift import *
import os
KX,KY=11.0,5.6                       # centre of the bow
HX,HY0,HY1=11.0,-6.9,18.1            # parcel: x = KX±HX, y = HY0..HY1
SIDE=9.4; TOPL,BOTL=19.6,18.3        # lengths of the flaps
SIDE_R=11.82                         # the right side flap is longer: only a slit is left for the yarn, and the needle stays hidden until the flaps open
TZ=GZ-.06                            # table level
sst=lambda a,b,x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def roll(s,c,R):
    """a strip of cloth being turned over: flat up to c, a half circle of radius R, then lying back on top. returns outward position, height, and the normal"""
    ph=np.clip((s-c)/np.maximum(R,1e-6),0,np.pi); over=np.maximum(s-c-np.pi*R,0); fl=np.minimum(s,c)
    x=np.where(s<c,s,c+R*np.sin(ph)-over); z=np.where(s<c,0,R*(1-np.cos(ph))); return x,z,-np.sin(ph),np.cos(ph)*np.where(s<c,1,1)
def noise1(x,seed,k):
    r=np.random.default_rng(seed); return sum(r.normal(0,1)/(i+1)**.7*np.sin(x*k*(i+1)*(1+.2*r.uniform())+r.uniform(0,6.28)) for i in range(5))*.5
def cloth_state(top=0.,bot=0.,left=0.,right=0.,tie=1.,nu=455,nv=640):
    """0 = folded, 1 = lying open. tie: how tightly the yarn squeezes the parcel"""
    u=np.linspace(KX-HX-SIDE,KX+HX+SIDE_R,nu); v=np.linspace(HY0-BOTL,HY1+TOPL,nv); U,V=np.meshgrid(u,v,indexing='ij')
    ez=lambda p: p
    # wavy, slightly hand-cut edges
    # --- 1. sides, in the plane across the strip
    # laid: how far each point of a flap has been put down behind the turning edge (0 = still up or on top, 1 = lying flat)
    laid=lambda sd,c,p: np.where(sd>0,sst(-1.,4.,c+5*float(sst(.5,.95,p))-sd),1.); side_laid=np.ones_like(U); end_laid=np.ones_like(U)
    ridge=.20; over_n=np.clip(np.abs(U-KX)-HX,0,None); lift_n=1.02*np.exp(-((V-needle_y(0))/1.05)**2)*sst(-.15,.50,over_n)       # the needle shows through the folded sides
    X=U.copy(); Zs=np.zeros_like(U); NXs=np.zeros_like(U)
    for sg,p in ((-1,left),(1,right)):
        s=(U-KX)*sg-HX; m=s>0; 
        lead=1-.16*((V-4.)/28.)**2+.05*noise1(V,3+sg,.22)                               # the hand holds the flap near the middle
        lead=lead+(1-lead)*sst(.72,1.,p); pp=np.clip(p*1.10*lead,0,1); R=np.where(p<=0,ridge*.5+0*pp,ridge*.5*(1-sst(0,.25,pp))+(.20+3.0*np.sin(np.pi*pp)**.9)*sst(0,.25,pp)*(1-sst(.86,1,pp)*.9))
        c=(SIDE if sg<0 else SIDE_R)*pp; side_laid=side_laid*laid(s,c,p); xo,zo,nx,_=roll(s,c,R); X=np.where(m,KX+sg*(HX+xo),X); Zs=np.where(m,zo+lift_n*(1-sst(.05,.45,pp)),Zs)
    bend=.17*sst(.46,.0,np.where(U>KX+HX,u[-1]-U,9.))                                    # the hem of the right flap bends down and catches the light, so that it reads as lying on top
    # --- 2. top and bottom flaps carry the folded sides with them
    Y=V.copy(); Z=Zs-bend; rest_=np.zeros_like(U)
    for sg,h,L,p,Rc in ((1,HY1,TOPL,top,.66),(-1,-HY0,BOTL,bot,.55)):
        s=V*sg-h; m=s>0; lead=1-.13*((X-KX)/11.)**2*np.sign(1)+.035*noise1(X,11+sg,.35)
        lead=lead+(1-lead)*sst(.72,1.,p); pp=np.clip(p*1.10*lead,0,1); Rk=Rc; R=Rk*(1-sst(0,.3,pp))+(.25+4.4*np.sin(np.pi*pp)**.85)*sst(0,.3,pp)*(1-sst(.86,1,pp)*.9) if p>0 else np.full_like(X,Rk)
        c=L*pp; end_laid=end_laid*laid(s,c,p); yo,zo,ny,nz=roll(s,c,R); Zb=Zs-bend*np.clip(nz,0,1); Y=np.where(m,sg*(h+yo+Zb*ny),Y); Z=np.where(m,zo+Zb*nz,Z); rest_=np.where(m,sst(0,1.6,s-c-np.pi*R),rest_)
    ax_=np.abs(X-KX); Z=Z+rest_*(.50*np.exp(-((Y-needle_y(0))/1.25)**2)*sst(HX+.2,HX-1.2,ax_)+.42*np.exp(-((X-9.5)/1.0)**2-((Y-needle_y(0))/1.0)**2))         # they lie on something long and straight
    # --- 3. soft body of the closed parcel: a pillow squeezed by the yarn, with gathers running away from it
    clo=(1-sst(.0,.35,max(top,bot)))
    if clo>0:
        cyc=(HY0+HY1)/2; hx,hy=HX,(HY1-HY0)/2; d=Y-KY; ax,ay=np.abs(X-KX),np.abs(Y-cyc); flap=((V>HY1)|(V<HY0)).astype(float); lift=np.clip(Z/1.0,0,1)*flap
        qx,qy=np.maximum(ax-hx+2.4,0)/2.4,np.maximum(ay-hy+2.4,0)/2.4; rr=np.clip((qx**3+qy**3)**(1/3),0,1.15)                  # rounded shoulders
        half=np.where(d>0,(HY1-KY),(KY-HY0)); w=np.clip(np.abs(d)/half,0,1); pillow=np.sin(np.pi*np.clip(w,0,1)**.62)**.8*(1-rr**3).clip(0,1)
        pinch=np.exp(-(np.abs(d)/.95)**1.6)
        # gathers: folds start sharp at the band and fade into the pillow
        def fold(x,f,ph,sh): c=.5+.5*np.sin(x*f+ph); return c**sh
        xs=X-KX+.10*d*np.sin(X*.5+1.); g=.30*fold(xs,1.45,.6+.9*noise1(X,21,.35),2.2)+.17*fold(xs,2.6,2.+1.2*noise1(X,22,.5),1.8)
        side=np.sign(d); fade=np.exp(-np.abs(d)/(2.5+1.0*noise1(X+side*9,24,.6)))*(1-.55*pinch)
        r=np.hypot(X-KX,(Y-KY)*1.15)+1e-3; th=np.arctan2(Y-KY,X-KX); star=(.5+.5*np.sin(th*9+.8*np.sin(r*.35)+1.1))**2.0*np.exp(-r/4.6)*sst(.5,2.6,r)
        ed=np.exp(-(hx-ax).clip(0,None)/2.2)*np.exp(-np.abs(d)/2.6)*(.5+.5*np.sin(d*3.1+side))                              # small creases where the yarn goes over the edge
        big=.16*noise1(X*.42+Y*.22,31,.5)+.13*noise1(Y*.40-X*.20,32,.55)+.07*noise1(X*.8+Y*.6,33,.9)
        dz=.62*pillow-.52*rr**2.6-tie*.50*pinch+tie*(1.15*g*fade+.24*star+.16*ed)*(1-.6*rr**2)+big*(1-.6*pinch)*(1-.5*rr)
        dz=dz+np.where(V>HY1,.60,0.)*np.exp(-((X-10.06)/.68)**2)*sst(2.6,.7,Y)                                              # the yarn leads in under this edge
        Z=Z+clo*lift*dz
        # the outline gives a little: drawn in by the yarn, wavy elsewhere
        k=clo*np.clip(ax/hx,0,1.1)**4; lay=(1-lift)*.16; X=X-np.sign(X-KX)*k*(lay+tie*.50*np.exp(-(d/1.7)**2)+.13*noise1(Y,41,.33)+.5*np.clip(qy,0,1)**5); k=clo*np.clip(ay/hy,0,1.1)**4; Y=Y-np.sign(Y-cyc)*k*(lay+.13*noise1(X,42,.30)+.5*np.clip(qx,0,1)**5)
    # --- 4. hem all round the edge
    e=np.minimum.reduce([U-u[0],u[-1]-U,V-v[0],v[-1]-V]); hem=sst(.62,.50,e)*.05-.035*np.exp(-((e-.56)/.05)**2)
    # --- 5. where it already lies open it is the cloth of the sample
    # Its folds are there from the start, underneath, and in each flap as soon as it has been put down; opening only uncovers them (they used to
    # swell up at the very end). A side that still lies on top follows what is under it
    hf=hz(U.ravel(),V.ravel()).reshape(U.shape)-GZ; begun=float(sst(0,.25,max(top,bot))); fin=side_laid*end_laid*begun
    if begun>0: Z=Z+(hz(X.ravel(),Y.ravel()).reshape(U.shape)-GZ)*sst(HX+1.,HX+.1,np.abs(X-KX))*(np.abs(U-KX)>HX)*(1-side_laid)*end_laid*begun
    on_top=(np.abs(U-KX)>HX)*(1-side_laid); Z=np.maximum(Z+hem+hf*fin+GZ,TZ+.02+.035*on_top)                                  # (two layers pressed flat on the table must not coincide: that shows as a black slit)
    # --- 6. the folded sides are pressed down by the flaps lying on them; otherwise the hump over the ends of the needle shows through near the edge
    ny=needle_y(0); low=(V>HY0+.3)&(V<HY1-.3)&(np.abs(U-KX)>HX)&(np.abs(X-KX)>HX-3)&(np.abs(Y-ny)<7)
    for f in (V<HY0,V>HY1):
        F=flap_top(X,Y,Z,f&(np.abs(X-KX)>HX-3.5)&(np.abs(Y-ny)<7.5))
        if F is not None: q=F(X[low],Y[low]); Z[low]=np.where(np.isfinite(q),np.maximum(np.minimum(Z[low],q-.06),TZ+.10),Z[low])
    return U,V,X,Y,Z
def flap_top(X,Y,Z,m):
    """height of the part m of a flap, where it is turned over and lies on the parcel, as a function of x,y (nan outside)"""
    from scipy.interpolate import LinearNDInterpolator
    m=m&(np.gradient(Y,axis=1)<0); return LinearNDInterpolator(np.stack([X[m],Y[m]],-1),Z[m]) if m.sum()>50 else None
def keep_under(parts,A):
    """stray fibres of the yarn that start underneath the top flap stay underneath"""
    U,V,X,Y,Z=A; F=flap_top(X,Y,Z,(V>HY1)&(np.abs(X-10)<4)&(np.abs(Y-needle_y(0))<9))
    if F is None: return parts
    for p,_,_ in parts:
        if p.shape[1]>60: continue
        near=(np.abs(p[...,0]-10)<3.5).all(1)&(p[...,2]>TZ).any(1); i=np.where(near)[0]
        if not len(i): continue
        q=p[i]; z=F(q[...,0],q[...,1]); under=np.isfinite(z)&(q[...,2]<z+.03); m=under[:,0]|under[:,-1]
        if m.any(): r=q[m]; zz=z[m]; r[:,:,2]=np.where(np.isfinite(zz),np.minimum(r[:,:,2],zz-.12),r[:,:,2]); p[i[m]]=r
    return parts
def mat_linen_uv():
    m=mat_linen(); t=m.node_tree; matt_edge(t); tc=[n for n in t.nodes if n.type=='TEX_COORD'][0]; a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='flat'
    for l in list(t.links):
        if l.from_node==tc: t.links.new(a.outputs['Vector'],l.to_socket)
    return m
def matt_edge(t):
    """no sheen and no gloss where the cloth turns away from the camera: it drew a dotted white line round the parcel"""
    p=[n for n in t.nodes if n.type=='BSDF_PRINCIPLED'][0]; w=t.nodes.new('ShaderNodeLayerWeight'); w.inputs['Blend'].default_value=.5
    m=t.nodes.new('ShaderNodeMapRange'); m.interpolation_type='SMOOTHSTEP'; m.inputs['From Min'].default_value=.55; m.inputs['From Max'].default_value=.85; m.inputs['To Min'].default_value=1.; m.inputs['To Max'].default_value=0.; t.links.new(w.outputs['Facing'],m.inputs['Value'])
    for s in ('Specular IOR Level','Sheen Weight'):
        k=t.nodes.new('ShaderNodeMath'); k.operation='MULTIPLY'; k.inputs[0].default_value=p.inputs[s].default_value; t.links.new(m.outputs[0],k.inputs[1]); t.links.new(k.outputs[0],p.inputs[s])
def add_parcel(mat,prev=None,**st):
    U,V,X,Y,Z=cloth_state(**st); o=mesh_grid('parcel',X,Y,Z,mat); at=o.data.attributes.new('flat','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',np.stack([U,V,U*0],-1).astype(np.float32).ravel()); return o
def mat_table():
    import wood
    if not os.path.exists(OUT+'wood_c.png'): wood.make()
    m=bpy.data.materials.new('table'); t=NT(m); tc=t.n('ShaderNodeTexCoord').outputs['Object']; w,h=wood.X1-wood.X0,wood.Y1-wood.Y0
    mp=t.n('ShaderNodeMapping',{'Vector':tc,'Location':(-wood.X0/w,-wood.Y0/h,0),'Scale':(1/w,1/h,1)}).outputs[0]
    def img(f,cs): nd=t.n('ShaderNodeTexImage',{'Vector':mp}); nd.image=bpy.data.images.load(OUT+f,check_existing=True); nd.image.colorspace_settings.name=cs; nd.interpolation='Cubic'; nd.extension='EXTEND'; return nd.outputs[0]
    c=t.mixrgb(1.,img('wood_c.png','sRGB'),(.05,.05,.05,1),'MULTIPLY'); hi=img('wood_h.png','Non-Color')
    b=t.n('ShaderNodeBump',{'Height':hi,'Strength':.34,'Distance':.026}).outputs[0]
    t.out(t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.60,'Normal':b,'Specular IOR Level':.11}).outputs[0]); return m
def add_table():
    X,Y=np.meshgrid(np.linspace(-60,80,3),np.linspace(-80,90,3),indexing='ij'); return mesh_grid('table',X,Y,X*0+TZ,mat_table(),smooth=False)
_top=None
def parcel_top(tie=1.):
    """height of the closed parcel seen from above, on a grid: the yarn is laid onto it"""
    U,V,X,Y,Z=cloth_state(tie=tie); g=.12; gx=np.arange(KX-HX-1,KX+HX+1,g); gy=np.arange(HY0-1,HY1+1,g); H=np.full((len(gx),len(gy)),-9.)
    np.maximum.at(H,(np.clip(((X-gx[0])/g).round().astype(int),0,len(gx)-1).ravel(),np.clip(((Y-gy[0])/g).round().astype(int),0,len(gy)-1).ravel()),Z.ravel())
    from scipy.ndimage import gaussian_filter as gf, maximum_filter as mf, binary_erosion as be
    ins=H>-8; ins=mf(ins.astype(float),3)>0; F=np.where(H<-8,mf(H,5),H); F=np.where(F<-8,TZ,F); return gx,gy,gf(F,1.6),gf(ins.astype(float),1.2)
def chain(F,G,na,split,k):
    """the whole yarn as one line, from the end in her hand to the end that leads into the parcel. k counts 60ths of a second"""
    if k<len(F):
        x=F[k]; u=G[0][split[0]:split[0]+split[1]]; return np.vstack([x[:na][::-1],u,x[na:]])
    return G[min(k-len(F),len(G)-1)]
def lay(P,r=.285,tie=1.,front=False):
    """from the simulation (a box with a flat top) onto the soft parcel and the table.
    front: nothing is wrapped round the back any more, so every point over the parcel lies on top of it"""
    global _top
    if _top is None or _top[0]!=tie: _top=(tie,parcel_top(tie))
    gx,gy,H,ins=_top[1]; from scipy.ndimage import gaussian_filter1d as g1
    q=P+np.array([KX,KY,0.]); zs=P[:,2]; ax=np.abs(P[:,0]); q[:,0]-=np.sign(P[:,0])*sst(8,11.2,ax)*(.18+.42*np.exp(-(P[:,1]/1.7)**2))*sst(-13.2,-11.5,P[:,1])
    ij=[(q[:,0]-gx[0])/(gx[1]-gx[0]),(q[:,1]-gy[0])/(gy[1]-gy[0])]; h=map_coordinates(H,ij,order=1,mode='nearest'); on=map_coordinates(ins,ij,order=1,mode='constant',cval=0.)
    w=sst(-1.05,.05,zs)*sst(0,.35,on); fl=TZ+r*.9; z=fl+(h+np.maximum(zs,0)-fl)*w; z=np.where((on>.5)&(front|(zs>-.35)),np.maximum(z,h+r*.80),z)
    # the end that goes in under the flap
    n=len(q); k=n-1-np.arange(n); ed=HY1-(TOPL-np.pi*.66); inn=(k<14)*sst(ed-.10,ed+.45,q[:,1]); z=z-inn*(r*3.9)
    z=np.maximum(g1(z,1.6),fl-.03); q[:,2]=z; return q
HID=150
def yarn_from_sim(P,kw,r=.285,tie=1.,V=None,front=False):
    """P: chain() of one moment. Fixed counts and seeds: the same fibres in every frame"""
    from scipy.interpolate import CubicSpline
    q=lay(P,r,tie,front); q=np.concatenate([q,q[-1]+np.arange(1,HID+1)[:,None]*np.array([0,0,-.22])]); n=len(q); t=np.linspace(0,n-1,int(n*1.6)); parts=yarnify_fixed(CubicSpline(np.arange(n),q)(t),r,0,n*.21,kw)
    # stray fibres that start underneath the flap stay underneath
    gx,gy,H,_=_top[1]; ed=HY1-(TOPL-np.pi*.66)
    def top_at(a): return map_coordinates(H,[(a[...,0]-gx[0])/(gx[1]-gx[0]),(a[...,1]-gy[0])/(gy[1]-gy[0])],order=1,mode='nearest')
    for p,_,_ in parts:
        if p.shape[1]>60: continue
        m=np.zeros(len(p),bool)
        for a in (p[:,0],p[:,-1]): m|=(a[:,1]>ed-.02)&(a[:,1]<ed+3)&(np.abs(a[:,0]-10.06)<1.9)&(a[:,2]<top_at(a)+.05)
        if m.any(): q_=p[m]; q_[:,:,2]=np.minimum(q_[:,:,2],top_at(q_)-.12); p[m]=q_
    return parts
def yarnify_fixed(q,r,seed,L0,kw):
    """yarnify with every random draw independent of the current length, so that nothing flickers between frames"""
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; sc=L0/s[-1]
    fr=np.clip(1-np.linspace(0,L0,len(q))/1.5,0,1)**2                       # the cut end frays a little
    p=yarnify(q*sc,r*sc,np.random.default_rng(700+seed),color=np.repeat([WHITE],len(q),0),rad_scale=(1+.08*smooth_noise(np.random.default_rng(710+seed),1,len(q),int(L0/2.5))[0])*(1+.38*fr),**kw)
    return [(a/sc,b/sc,c) for a,b,c in p]

# ------------------------------------------------------------------ opening the cloth
import sim_path as _sp
hang_x=_sp.hang_x
ez=lambda x: (lambda t: t*t*t*(t*(6*t-15)+10))(np.clip(x,0,1))
def open_state(t):
    """t in seconds: first the top and bottom flap, then the two sides, like curtains"""
    e=lambda a,b: float(ez((t-a)/(b-a))**.92)
    return dict(top=e(.10,1.45),bot=e(.42,1.80),left=e(1.50,2.85),right=e(1.78,3.10),tie=float(1-sst(0,.45,t)))
OPEN_T=3.10
def height_from_above(X,Y,Z,g=.12):
    gx=np.arange(-12,34,g); gy=np.arange(-36,46,g); H=np.full((len(gx),len(gy)),TZ)
    up=2; 
    from scipy.ndimage import zoom
    Xs,Ys,Zs=(zoom(a,up,order=1) for a in (X,Y,Z)); i=((Xs-gx[0])/g).round().astype(int).clip(0,len(gx)-1); j=((Ys-gy[0])/g).round().astype(int).clip(0,len(gy)-1); np.maximum.at(H,(i.ravel(),j.ravel()),Zs.ravel()); return gx,gy,H
RY=.285
def strand_over(state,XYZ,yend,Lc,n,r=RY):
    """the yarn from the needle to her hand, lying on whatever cloth is uppermost at this moment. The line starts at the hand
    and always has the same length (the rest disappears downwards), so that its fibres stay where they are"""
    from scipy.ndimage import gaussian_filter1d as g1
    U,V,X,Y,Z=XYZ; nv=X.shape[1]; low=V[0]<=HY1; gx,gy,H=height_from_above(X[:,low],Y[:,low],Z[:,low]); y0=needle_y(0)
    iu=int(np.argmin(np.abs(U[:,0]-10.1))); ey,ez_=float(Y[iu,0]),float(Z[iu,0]); yt=float(Y[iu,-1])            # edge of the bottom flap, edge of the top flap
    onneedle=ey<=y0-.9; under=(not onneedle) and yt+1.15<ey
    ys=np.arange(y0-.9 if onneedle else min(ey+.05,yt+1.15),-37,-.06); xs=hang_x(ys); nn=len(ys)
    h=map_coordinates(H,[(xs-gx[0])/.12,(ys-gy[0])/.12],order=1,mode='nearest'); hh=np.pad(h,40,mode='edge'); env=np.max(np.stack([hh[40+k:40+k+nn]-1.1*abs(k*.06) for k in range(-40,41)]),0); z=np.maximum(g1(env,5),h)+r*.95
    if onneedle: head=[(10.02,y0+.30,ZN+RN+r*.55),(10.02,y0-.10,ZN+RN+r*.95),(10.03,y0-.50,ZN+RN+r*.45)]; k=4
    elif under: z=z-sst(yt-.10,yt+.45,ys)*r*1.6; head=[]; k=0
    else: head=[(xs[0]+.02,ey-.9,ez_-.45),(xs[0]+.02,ey-.3,ez_-.30),(xs[0]+.01,ey+.16,ez_+.02)]; k=6                 # comes round the edge from underneath
    P=np.stack([xs,ys,z],1)[k::7]; P=np.concatenate([np.array(head),P]) if head else P
    Q=spline(P,1400); y2=np.arange(-37.3,yend-.001,-.3); far=np.stack([hang_x(y2),y2,y2*0+TZ+r*.9],1); Q=np.concatenate([Q,far,[[float(hang_x(yend)),yend,TZ+r*.9]]])[::-1]
    Q=np.concatenate([Q,Q[-1]+np.arange(1,160)[:,None]*np.array([0,0,-.5])]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; a=np.linspace(0,Lc,n); return np.stack([np.interp(a,s,Q[:,i]) for i in range(3)],1)
def hitch_parts(kw,seed=44):
    a=np.linspace(-.15,2*np.pi*2.0,420); R=RN+KP['r']*.93; y0=needle_y(0); W=np.stack([8.98+1.04*np.clip(a/(2*np.pi*2),0,1),y0+R*np.cos(a),ZN-R*np.sin(a)],1)
    return yarnify(W,KP['r']*1.02,np.random.default_rng(seed),color=np.repeat([WHITE],len(W),0),**kw)
def velocity(ob,V,fps=30.):
    a=ob.data.attributes.new('velocity','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',(np.asarray(V)*fps).astype(np.float32).ravel())
def blur_on(shutter=.5,fps=30):
    s=bpy.context.scene; s.render.fps=fps; s.render.use_motion_blur=True; s.render.motion_blur_shutter=shutter
