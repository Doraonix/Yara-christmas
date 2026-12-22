"""蝴蝶结：按真实打法（双活扣平结）摆出初始走线，拉紧，再抽其中一根线头，直到整个结散开。结果存成逐帧的线形。"""
import ctypes,numpy as np,sys,os,time
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
SO=os.environ.get('ROPE_SO','/tmp/claude-0/s/871220695623/scratchpad/rope.so'); lib=ctypes.CDLL(SO)
D=ctypes.POINTER(ctypes.c_double); I=ctypes.POINTER(ctypes.c_int); R=ctypes.c_double; N_=ctypes.c_int
lib.step.argtypes=[N_,I,D,D,D,D,I,R,R,R,N_,N_,R,R,R,R,D,R]; lib.step.restype=None
RAD=.25; L0=.21; BOX=np.array([11.0,12.5,.75,-1.40])      # parcel half width, half height, edge radius, table level
def resample(p,l0=L0):
    p=np.asarray(p,float); q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); o=[]
    for i in range(1,len(q)-2):
        t=np.linspace(0,1,40,endpoint=False)[:,None]; o.append(.5*(2*q[i]+(-q[i-1]+q[i+1])*t+(2*q[i-1]-5*q[i]+4*q[i+1]-q[i+2])*t**2+(-q[i-1]+3*q[i]-3*q[i+1]+q[i+2])*t**3))
    o=np.vstack(o+[p[-1][None]]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))]; n=int(s[-1]/l0)+1
    u=np.arange(n)*l0; return np.stack([np.interp(u,s,o[:,k]) for k in range(3)],1)
lo,hi=.28,.92
A=[(-11.6,-.2,-1.12),(-11.4,-.2,-.5),(-11.0,-.2,.2),(-9,-.15,.25),(-6,-.1,.25),(-3.9,-.15,.4),(-2.7,-.25,.85),(-1.6,-.4,hi),(-.8,-.6,.5),(0,-.8,lo),(.8,-1.0,.5),(1.4,-1.0,hi),(2.0,-.5,hi),(2.15,.3,hi),(2.0,1.1,hi),(1.5,1.6,hi),(.8,1.5,lo+.1),(0,1.2,lo),(-.8,.85,lo+.1),(-1.6,.55,hi),(-2.6,.5,.85),(-3.7,.95,.4),
   (-5.2,2.0,.3),(-6.6,3.3,.35),(-7.7,4.6,.5),(-7.7,5.8,.6),(-6.5,5.9,.6),(-5.2,4.7,.5),(-4.1,3.3,.5),(-3.1,2.1,.7),(-2.4,1.4,.9),(-1.6,1.1,hi),(-.8,1.4,lo+.1),(0,1.75,lo),(.8,2.1,lo+.1),(1.5,2.2,hi),(2.3,1.75,hi),(2.72,.8,hi),(2.75,-.3,hi),(2.6,-1.4,.7),(2.35,-2.9,.3),(2.0,-5,.25),(1.5,-7.6,.25),(1.25,-10.4,.25),(1.2,-12.3,.0),(1.25,-13.3,-.8),(1.3,-14.6,-1.13),(1.1,-16.0,-1.13),(1.6,-17.6,-1.13)]
fl=lambda z: lo+hi-z
B=[(11.6,-.2,-1.12),(11.4,-.2,-.5),(11.0,-.2,.2),(9,-.15,.25),(6,-.1,.25),(3.9,-.15,.25),(2.7,-.25,.27),(1.6,-.4,lo),(.8,-.6,.7),(0,-.8,hi),(-.8,-1.0,.7),(-1.4,-1.0,lo),(-2.0,-.5,lo),(-2.15,.3,lo),(-2.0,1.1,lo),(-1.5,1.6,lo),(-.8,1.5,hi-.1),(0,1.2,hi),(.8,.85,hi-.1),(1.6,.55,lo),(2.6,.5,.27),(3.7,.95,.27),
   (5.2,1.9,.3),(6.8,3.0,.35),(8.1,4.0,.5),(8.4,5.2,.6),(7.3,5.7,.6),(5.9,4.7,.5),(4.4,3.3,.4),(3.1,2.1,.3),(2.4,1.4,.27),(1.6,1.1,lo),(.8,1.4,hi-.1),(0,1.75,hi),(-.8,2.1,hi-.1),(-1.5,2.2,lo),(-2.3,1.75,lo),(-2.72,.8,.27),(-2.75,-.3,.26),(-2.68,-1.6,.26),(-2.52,-3.3,.25),(-2.28,-5.0,.25),(-2.05,-6.5,.25),(-1.52,-7.35,.25),(-1.03,-6.8,.25),(-.96,-5.9,.25),(-.96,-4.9,.25),(-.96,-4.2,.25)]
class Sim:
    def __init__(s):
        a,b=resample(A),resample(B); s.na,s.nb=len(a),len(b); s.x=np.vstack([a,b]).copy(); s.N=len(s.x); s.rope=np.r_[np.zeros(s.na),np.ones(s.nb)].astype(np.int32); s.v=np.zeros_like(s.x); s.w=np.ones(s.N); s.drv=np.zeros(s.N,np.int32); s.t=s.x.copy()
    def step(s,dt=1/60,sub=8,it=14,grav=40.,damp=.985,mu=.12,bend=.02,mub=.03):
        p=lambda a: a.ctypes.data_as(D)
        lib.step(s.N,s.rope.ctypes.data_as(I),p(s.x),p(s.v),p(s.w),p(s.t),s.drv.ctypes.data_as(I),L0,RAD,dt,sub,it,grav,damp,mu,bend,p(BOX),mub)
    def drive(s,i,pos): s.drv[i]=1; s.t[i]=pos
    def free(s,i): s.drv[i]=0
def view(frames,na,path,cols=5,sc=13,box=(-14,14,-19,9)):
    from PIL import Image,ImageDraw
    W,H=int((box[1]-box[0])*sc),int((box[3]-box[2])*sc); rows=(len(frames)+cols-1)//cols; S=Image.new('RGB',(W*cols,H*rows),(30,50,42))
    for k,x in enumerate(frames):
        im=Image.new('RGB',(W,H),(38,62,52)); d=ImageDraw.Draw(im); X=lambda p:((p[0]-box[0])*sc,(box[3]-p[1])*sc)
        d.rounded_rectangle([*X((-11,12.5)),*X((11,-12.5))],10,fill=(52,84,68)); seg=[(max(x[i][2],x[i+1][2]),i) for i in range(len(x)-1) if i!=na-1 or len(x)!=len(frames[0])]; seg.sort()
        for z,i in seg:
            if z<-.9 and abs(x[i][0])<12 and abs(x[i][1])<12.4: continue
            base=(235,225,205) if i<na else (205,190,235); f=min(1.,.55+.35*(z+.2)) if z>-.5 else .5; r=RAD*sc
            a,b=X(x[i]),X(x[i+1]); d.line([a,b],fill=tuple(int(c*.35) for c in base),width=int(2*r+3)); d.line([a,b],fill=tuple(int(c*f) for c in base),width=int(2*r))
        S.paste(im,((k%cols)*W,(k//cols)*H))
    S.save(path); print(path,S.size)
if __name__=='__main__':
    t0=time.time(); s=Sim(); print('particles',s.N,s.na,s.nb); fr=[s.x.copy()]; na=s.na; e=s.N-1
    for i in (0,1,2,na,na+1,na+2): s.drive(i,s.x[i])
    x0=s.x.copy(); tip1=int(np.argmin(np.where(s.rope==0,s.x[:,0]+np.where(s.x[:,1]>3,0,99),99))); tip2=int(np.argmax(np.where(s.rope==1,s.x[:,0]-np.where(s.x[:,1]>3,0,99),-99)))
    print('ears',s.x[tip1],s.x[tip2])
    # relax the hand-placed shape, then snug the knot by pulling the band and both ears outward
    for k in range(60): s.step(damp=.90,grav=10)
    fr.append(s.x.copy())
    for k in range(200):
        u=min(1,k/150); 
        for i in (0,1,2): s.drive(i,x0[i]+np.array([0,0,-0.0]))
        s.drive(tip1,x0[tip1]+np.array([-2.0,-.6,.0])*u+np.array([0,0,.25-.0])); s.drive(tip2,x0[tip2]+np.array([2.0,-.8,0])*u+np.array([0,0,.25]))
        s.step(damp=.94,grav=25,mu=.05)
        if k%50==49: fr.append(s.x.copy())
    s.free(tip1); s.free(tip2)
    for k in range(120): s.step(damp=.93,grav=40,mu=.35,mub=.3)
    fr.append(s.x.copy()); print('sim',time.time()-t0); np.save('/tmp/claude-0/s/871220695623/scratchpad/bow_rest.npy',s.x); view(fr,na,'/tmp/claude-0/s/871220695623/scratchpad/bow0.png',cols=4)
