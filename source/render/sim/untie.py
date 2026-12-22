from bow import *
SC='/tmp/claude-0/s/871220695623/scratchpad/'
def rest():
    s=Sim(); na=s.na; x0=s.x.copy(); fr=[]
    for i in (0,1,2,na,na+1,na+2): s.drive(i,x0[i])
    ia=np.arange(s.N); 
    def tip(rope,sg): m=(s.rope==rope)&(x0[:,1]>2.5); return int(ia[m][np.argmax(sg*x0[m,0]+.3*x0[m,1])])
    t1,t2=tip(0,-1),tip(1,1); q=lambda t,d: int(t+d/L0)
    for k in range(60): s.step(damp=.90,grav=10)
    y0=s.x.copy(); ez=lambda u:u*u*(3-2*u)
    # 1. snug: ears pulled hard, tails pulled too, so the knot closes up
    for k in range(260):
        u=ez(min(1,k/200)); s.drive(t1,y0[t1]*(1-u)+np.array([-9.6,3.0,.6])*u); s.drive(t2,y0[t2]*(1-u)+np.array([9.8,3.4,.6])*u)
        for i,p in ((na-1,(1.9,-18.6,-1.13)),(s.N-1,(-3.4,-9.4,.3))): s.drive(i,y0[i]*(1-u)+np.array(p)*u)
        s.step(damp=.93,grav=20,mu=.02,mub=.0)
    fr.append(s.x.copy())
    # 2. let the ears relax into round loops
    g=[(t1,(-8.3,1.7,.8)),(q(t1,-2.7),(-6.6,.35,.6)),(q(t1,2.7),(-6.4,3.2,.6)),(t2,(8.5,2.2,.8)),(q(t2,-2.7),(6.8,.75,.6)),(q(t2,2.7),(6.5,3.65,.6))]
    y1=s.x.copy()
    for k in range(260):
        u=ez(min(1,k/200))
        for i,p in g: s.drive(i,y1[i]*(1-u)+np.array(p)*u)
        s.drive(s.N-1,y1[s.N-1]*(1-u)+np.array([-2.9,-9.0,.26])*u); s.drive(na-1,y1[na-1]*(1-u)+np.array([2.3,-17.6,-1.13])*u)
        s.step(damp=.92,grav=20,mu=.25,mub=.0,bend=.10)
    fr.append(s.x.copy())
    for i,_ in g: s.free(i)
    s.free(s.N-1)
    for k in range(150): s.step(damp=.86,grav=40,mu=.5,mub=.6,bend=.10)
    s.v[:]=0; fr.append(s.x.copy()); return s,fr
DR=19.0
def untie(s,T=2.6,fps=60):
    """抽其中一根线头。包裹上的线绷着，结留在原位，直到这一侧的圈完全滑出来，其余的线才松开收走"""
    na=s.na; e=na-1; p0=s.x[e].copy(); x0=s.x.copy(); b0=x0[na:na+3].copy(); out=[x0.copy()]; Dl=[0.]; d=0.; ia=np.arange(s.N)
    band=lambda rope,sg: [int(i) for i in ia if s.rope[i]==rope and (i<70 if rope==0 else i<na+70) and sg*x0[i,0]>2.9]
    ba,bb=band(0,-1),band(1,1)
    for i in ba+bb: s.drive(i,x0[i])
    n=int(T*fps)
    for k in range(n):
        t=k/fps; v=np.interp(t,[0,.30,.95,1.25,1.5,1.8,2.2,3.0],[0,9,19,26,44,62,75,75]); d+=v/fps
        s.drive(e,p0+np.array([-.03*min(d,20),-d,0]))
        if d>=DR and ba:                                         # loop is out: left half goes with the hand, right half runs back round the parcel
            for i in ba+bb: s.free(i)
            ba=[]
        r=max(0,d-DR-.5)*1.25
        if r>0:
            for i in range(3):
                q=b0[i].copy(); q[2]-=r
                if q[2]<-1.13: q[0]+=-1.13-q[2]; q[2]=-1.13
                s.drive(na+i,q)
        s.step(1/fps,sub=16,it=16,damp=.992,grav=60,mu=.0,mub=.02,bend=.06); out.append(s.x.copy()); Dl.append(d)
    return np.array(out),np.array(Dl)
if __name__=='__main__':
    t0=time.time(); s,fr=rest(); print('rest',time.time()-t0); view(fr,s.na,SC+'bow1.png',cols=3,sc=17,box=(-14,14,-19,9)); np.save(SC+'bow_rest.npy',s.x)
    F,Dl=untie(s); print('untie',time.time()-t0,F.shape); np.savez_compressed(SC+'untie.npz',F=F.astype(np.float32),D=Dl,na=s.na)
    idx=[0,16,28,38,46,54,60,65,70,74,78,82,86,90,94,98,103,108,114,120]; print([round(float(Dl[i]),1) for i in idx]); view([F[i] for i in idx],s.na,SC+'bow2.png',cols=5,sc=13,box=(-14,14,-28,9))
