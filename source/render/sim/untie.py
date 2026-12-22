from bow import *
SC=os.path.join(os.path.dirname(os.path.abspath(__file__)),'')   # 结果 untie.npz 就放在这个文件夹里
def rest():
    s=Sim(); na=s.na; x0=s.x.copy(); fr=[]
    ub=int(np.argmin(np.where((s.rope==1)&(x0[:,0]<0),x0[:,1],9)))                 # the little turn below the edge of the cloth, where this end leads inside
    for i in [0,1,2,na,na+1,na+2,ub]+list(range(s.N-8,s.N)): s.drive(i,x0[i])
    ia=np.arange(s.N); 
    def tip(rope,sg): m=(s.rope==rope)&(x0[:,1]>2.5); return int(ia[m][np.argmax(sg*x0[m,0]+.3*x0[m,1])])
    t1,t2=tip(0,-1),tip(1,1); q=lambda t,d: int(t+d/L0)
    for k in range(60): s.step(damp=.90,grav=10)
    y0=s.x.copy(); ez=lambda u:u*u*(3-2*u)
    # 1. snug: ears pulled hard, tails pulled too, so the knot closes up
    for k in range(260):
        u=ez(min(1,k/200)); s.drive(t1,y0[t1]*(1-u)+np.array([-9.6,3.0,.6])*u); s.drive(t2,y0[t2]*(1-u)+np.array([9.8,3.4,.6])*u)
        for i,p in ((na-1,(1.9,-18.6,-1.13)),): s.drive(i,y0[i]*(1-u)+np.array(p)*u)
        s.step(damp=.93,grav=20,mu=.02,mub=.0)
    fr.append(s.x.copy())
    # 2. let the ears relax into round loops
    g=[(t1,(-8.3,1.7,.8)),(q(t1,-2.7),(-6.6,.35,.6)),(q(t1,2.7),(-6.4,3.2,.6)),(t2,(8.5,2.2,.8)),(q(t2,-2.7),(6.8,.75,.6)),(q(t2,2.7),(6.5,3.65,.6))]
    y1=s.x.copy()
    for k in range(260):
        u=ez(min(1,k/200))
        for i,p in g: s.drive(i,y1[i]*(1-u)+np.array(p)*u)
        s.drive(na-1,y1[na-1]*(1-u)+np.array([2.3,-17.6,-1.13])*u)
        s.step(damp=.92,grav=20,mu=.25,mub=.0,bend=.10)
    fr.append(s.x.copy())
    for i,_ in g: s.free(i)
    s.free(ub)
    for k in range(150): s.step(damp=.86,grav=40,mu=.5,mub=.6,bend=.10)
    s.v[:]=0; fr.append(s.x.copy()); return s,fr
DR=19.0
def join(s):
    """from here on it is one yarn: hand end, left half, underneath the parcel, right half, and on under the flap"""
    na=s.na; a,b=s.x[:na][::-1],s.x[na:]; av,bv=s.v[:na][::-1],s.v[na:]
    p=resample([a[-1],(-11.3,-.2,-1.62),(-10.4,-.2,-1.80),(-5,-.2,-1.82),(0,-.2,-1.82),(5,-.2,-1.82),(10.4,-.2,-1.80),(11.3,-.2,-1.62),b[0]])[1:]
    if np.linalg.norm(p[-1]-b[0])<L0*.6: p=p[:-1]
    q=Sim.__new__(Sim); q.x=np.vstack([a,p,b]).copy(); q.v=np.vstack([av,p*0,bv]).copy(); q.N=len(q.x); q.na=q.N; q.nb=0; q.rope=np.zeros(q.N,np.int32); q.w=np.ones(q.N); q.drv=np.zeros(q.N,np.int32); q.t=q.x.copy(); q.split=(na,len(p)); return q
def hang_x(Y):
    """where the yarn finally lies, in picture coordinates: from the needle down and out of the picture (same formula in web/knit.js)"""
    e=.5-np.asarray(Y,float); t=np.clip((e-.5)/5.5,0,1); return 10.04+.40*np.sin(.40*e)*t*t*(3-2*t)*np.exp(-np.clip(e,0,None)/30)
def settle(G,k0,k1):
    """the last little loop flips open and the yarn comes to rest on its final line"""
    n=G.shape[1]; y=np.linspace(-4.2,-150,30000); X=hang_x(y+5.6)-11.; s=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(y)))]
    out=G[:k1+1].copy()
    for k in range(k0,k1+1):
        g=G[k]; a=np.r_[0,np.cumsum(np.linalg.norm(np.diff(g[::-1],axis=0),axis=1))]; yy=np.interp(a,s,y); P=np.stack([np.interp(a,s,X),yy,np.interp(-yy,[12.2,13.3],[.25,-2.05])],1)[::-1]
        u=(k-k0)/(k1-k0); u=u*u*(3-2*u); w=np.interp(a[::-1],[0,60],[1,1]); out[k]=g*(1-u*w[:,None])+P*(u*w[:,None]); out[k][:,2]+=.9*np.sin(np.pi*u)*np.exp(-((a[::-1]-6)/4)**2)*(k<k1)
    return out
def untie(s,T=3.5,fps=60):
    """抽其中一根线头。包裹上的线绷着，结留在原位，直到这一侧的圈完全滑出来，整根线才绕过包裹抽走，最后从布边直直垂下来"""
    na=s.na; e=na-1; p0=s.x[e].copy(); x0=s.x.copy(); A=[x0.copy()]; Dl=[0.]; d=0.; ia=np.arange(s.N); Bx=[]; S=ctypes.c_double.in_dll(lib,'self_scale'); S.value=1.
    band=lambda rope,sg: [int(i) for i in ia if s.rope[i]==rope and (i<70 if rope==0 else i<na+70) and sg*x0[i,0]>2.9]
    for i in band(0,-1)+band(1,1)+list(range(s.N-8,s.N)): s.drive(i,x0[i])
    n=int(T*fps); hand=lambda d: p0+np.array([-.05*min(d,26),-d,0]); q=None; end=None
    import bow; t2=np.array([11.0,12.5,.75,-2.3])
    for k in range(n):
        t=k/fps; v=np.interp(t,[0,.30,.95,1.25,1.45,1.75],[0,9,19,26,60,100])
        if end is not None: v=min(v,max(0,(end-d)*5.5))                                   # the hand slows down before the yarn goes taut
        d+=v/fps
        if d>=DR and q is None:
            q=join(s); k0=k; bow.BOX=t2; end=(q.N-1)*L0-np.linalg.norm(p0-q.x[-1])-.55; print('joined at frame',k,q.N,q.split,'pull in all',round(end,1))
            for i in range(q.N-8,q.N): q.drive(i,q.x[i])
        if q is None: s.drive(e,hand(d)); s.step(1/fps,sub=16,it=16,damp=.992,grav=60,mu=.0,mub=.02,bend=.06); A.append(s.x.copy())
        else:
            S.value=float(np.interp(k-k0,[0,26,34],[1,1,0])); late=np.interp(end-d,[0,12],[1,0]); q.drive(0,hand(d)); q.step(1/fps,sub=24,it=34,damp=.985-.05*late,grav=60,mu=.0,mub=.0+.02*late,bend=.05); Bx.append(q.x.copy())
        Dl.append(d)
    return np.array(A),np.array(Bx),np.array(Dl),q.split
if __name__=='__main__':
    t0=time.time(); s,fr=rest(); print('rest',time.time()-t0); view(fr,s.na,SC+'bow1.png',cols=3,sc=17,box=(-14,14,-19,9)); np.save(SC+'bow_rest.npy',s.x)
    F,G,Dl,sp=untie(s); G=settle(G,58,90); Dl=Dl[:len(F)+len(G)]; print('untie',time.time()-t0,F.shape,G.shape); np.savez_compressed(SC+'untie.npz',F=F.astype(np.float32),G=G.astype(np.float32),D=Dl,na=s.na,split=sp)
    n1=len(F); idx=[0,n1+20,n1+40]+[n1+k for k in range(56,91,3)]; idx=[i for i in idx if i<n1+len(G)][:20]
    view([F[i] if i<n1 else G[i-n1] for i in idx],s.na,SC+'bow2.png',cols=5,sc=13,box=(-14,14,-28,9)); print('stretch',[round(float(np.linalg.norm(np.diff(G[i],axis=0),axis=1).max()/L0),2) for i in range(0,len(G),15)])
