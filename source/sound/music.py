"""背景音乐：全部由这个脚本合成，没有用任何录音或素材。
   loop    开场和织毛线时循环的一段（自己写的旋律，C 大调，3/4 拍）
   reveal  拉远揭晓时接上的《平安夜》旋律（Franz Xaver Gruber，1818 年，已进入公有领域），演奏由脚本合成
   音色是蒙了毛毡的钢琴，加一层很轻的弦乐垫底。用法：python music.py 输出目录"""
import sys,os,subprocess
import numpy as np
from scipy.signal import fftconvolve,butter,sosfilt
SR=44100; BPM=69.; BEAT=60/BPM; BAR=3*BEAT; rng=np.random.default_rng(1116)
hz=lambda m: 440*2**((m-69)/12)
def lp(x,f,n=2): return sosfilt(butter(n,f,'low',fs=SR,output='sos'),x,axis=-1)
def bp(x,a,b,n=2): return sosfilt(butter(n,(a,b),'band',fs=SR,output='sos'),x,axis=-1)
_c={}
def piano(m,v,dur):
    """one felt-piano note: soft hammer, few high partials, two-stage decay, slightly beating strings"""
    f0=hz(m); n=int(SR*min(9.,dur+3.2)); t=np.arange(n)/SR; out=np.zeros((2,n)); B=2.6e-4*(f0/220)**1.25; soft=1.05+1.5*(1-v)
    for k in range(1,22):
        fk=k*f0*np.sqrt(1+B*k*k)
        if fk>7200: break
        a=abs(np.sin(np.pi*k*.118))/k**.55*np.exp(-(fk/(520+1200*v))**.85*soft*.80)
        if a<2e-5: continue
        tau=3.6/(1+(fk/620)**1.05)*(220/f0)**.22; e=.74*np.exp(-t/(tau*.42))+.26*np.exp(-t/(tau*1.7))
        for s,(d,p) in enumerate(((-.33,.42),(.29,.58))):
            ph=rng.uniform(0,2*np.pi); w=a*e*np.sin(2*np.pi*fk*2**(d*rng.uniform(.6,1.3)/1200)*t+ph); out[0]+=w*np.sqrt(1-p)*.7; out[1]+=w*np.sqrt(p)*.7
    at=int(SR*(.009+.012*(1-v))); out[:,:at]*=.5-.5*np.cos(np.pi*np.arange(at)/at)
    # felt on string and the key bed: a short dull thump
    h=int(SR*.09); th=bp(rng.normal(0,1,h),90,420)*np.exp(-np.arange(h)/(SR*.018)); out[:,:h]+=th*.020*(.4+v)
    # damper after the written length
    r=int(SR*dur); 
    if r<n: rel=np.ones(n); L=n-r; rel[r:]=np.exp(-np.arange(L)/(SR*.55)); out*=rel
    pan=np.clip((m-66)/60,-.35,.35); out[0]*=1-pan*.6; out[1]*=1+pan*.6
    return out*v**1.25
def pad(ms,dur,att=1.3,rel=1.8,cut=780):
    n=int(SR*(dur+rel)); t=np.arange(n)/SR; o=np.zeros((2,n))
    for m in ms:
        for c in range(2):
            for d in (-7,-2.5,3,7.5):
                f=hz(m)*2**((d+rng.uniform(-1,1))/1200); ph=rng.uniform(0,6.28); vib=.0016*np.sin(2*np.pi*rng.uniform(4.2,5.2)*t+rng.uniform(0,6))
                x=sum(np.sin(k*(2*np.pi*f*t+vib*f*.4+ph))/k**1.25 for k in range(1,8)); o[c]+=x
    env=np.clip(t/att,0,1)**1.5*np.where(t>dur,np.exp(-(t-dur)/(rel*.33)),1); return lp(o*env,cut,2)/len(ms)
def room(sec=2.6):
    n=int(SR*sec); t=np.arange(n)/SR; ir=np.zeros((2,n))
    for c in range(2):
        x=rng.normal(0,1,n); lo=lp(x,900)*np.exp(-t/.62); mi=(lp(x,3200)-lp(x,900))*np.exp(-t/.40); ir[c]=lo+mi*.7
        for d,g in ((.011,.8),(.019,.6),(.031,.5),(.043,.35)): i=int((d+.004*c)*SR); ir[c,i]+=g*6
        ir[c,:int(.006*SR)]=0
    return ir/np.sqrt((ir**2).sum(1,keepdims=True))
IR=room()
def mix(events,pads,total,wrap,wet=.30):
    n=int(round(total*SR)); m=np.zeros((2,n+SR*14))
    def put(x,t0): i=int(round(t0*SR)); m[:,i:i+x.shape[1]]+=x[:,:m.shape[1]-i]
    for t0,note,v,d in events: put(piano(note,v,d),max(0,t0+rng.normal(0,.007)))
    a=np.sqrt((m[:,:n]**2).mean()); q=m; m=np.zeros_like(q)
    for t0,notes,d,g in pads: put(pad(notes,d)*g,t0)
    if pads: print('piano rms %.4f, strings %.1f dB below'%(a,20*np.log10(a/np.sqrt((m[:,:n]**2).mean()))))
    m+=q
    w=np.stack([fftconvolve(m[c],IR[c])[:m.shape[1]] for c in range(2)]); w=sosfilt(butter(1,140,'high',fs=SR,output='sos'),w,axis=-1); m=m*(1-wet*.45)+w*wet
    if wrap: k=m.shape[1]-n; m[:,:k]+=m[:,n:]; return m[:,:n]
    return m
CH={'C':(48,55,60,64,67),'C9':(48,55,62,64,67),'C/E':(52,55,60,64,67),'C/G':(43,55,60,64,67),'G/B':(47,55,62,67,71),'G':(43,55,59,62,67),'Am':(45,52,60,64,67),'Em':(40,52,59,62,67),'F':(41,53,60,64,69),'F6':(41,53,60,62,69),'Dm':(38,53,57,60,65),'G7':(43,53,59,62,67)}
def arps(ch,t0,v=.30,pat=(0,1,2,3,4,3)):
    c=CH[ch]; o=[]
    for i,p in enumerate(pat):
        if p is None: continue
        o.append((t0+i*BEAT/2,c[p],v*(1.12 if i==0 else .84+.10*np.sin(i*2.1))*rng.uniform(.92,1.06),BAR*1.02-i*BEAT/2+.25))
    return o
def loop():
    chords='C9 C Am Am F F C/E G  C G/B Am C/G F C/E Dm G  F G Em Am F C/E Dm G7  C G/B Am Em F C/E F6 G'.split()
    G4,A4,B4,C5,D5,E5,F5,G5=67,69,71,72,74,76,77,79; _=None
    mel=[[(_,3)],[(_,2),(G4,1)],[(E5,2),(D5,1)],[(C5,3)],[(A4,1),(C5,1),(D5,1)],[(E5,2),(C5,1)],[(G4,2),(C5,1)],[(D5,3)],
         [(E5,2),(G5,1)],[(D5,3)],[(C5,2),(E5,1)],[(G4,3)],[(A4,1),(C5,1),(F5,1)],[(E5,2),(C5,1)],[(D5,1.5),(C5,.5),(A4,1)],[(B4,2),(G4,1)],
         [(A4,1),(C5,1),(F5,1)],[(G5,2),(D5,1)],[(E5,1.5),(D5,.5),(B4,1)],[(C5,3)],[(A4,1),(C5,1),(E5,1)],[(G5,2),(E5,1)],[(F5,1.5),(E5,.5),(D5,1)],[(D5,2),(B4,1)],
         [(C5,3)],[(_,1),(G4,1),(D5,1)],[(C5,2),(A4,1)],[(G4,3)],[(A4,1),(C5,1),(A4,1)],[(G4,3)],[(A4,1.5),(C5,.5),(D5,1)],[(D5,3)]]
    ev=[]; pd=[]
    for b,(c,m) in enumerate(zip(chords,mel)):
        t=b*BAR; swell=.92+.10*np.sin(np.pi*(b%8)/7.); thin=b<4 or b>=28
        ev+=arps(c,t,.27*swell,(0,1,2,None,3,None) if thin else ((0,1,2,3,4,3) if b%2==0 else (0,1,3,2,3,None)))
        x=t
        for n,d in m:
            if n: ev.append((x+.012,n,(.50 if d>=2 else .43)*swell*rng.uniform(.95,1.04),d*BEAT+.45))
            x+=d*BEAT
        if b%2==0: pd.append((t,[p+12 if p<52 else p for p in CH[c][:4]],2*BAR-.4,.010 if thin else .014))
    return mix(ev,pd,len(chords)*BAR,True),len(chords)*BAR
def reveal():
    """'Silent Night': first eight bars, then the last eight"""
    G4,A4,B4,C5,D5,E5,F5=67,69,71,72,74,76,77; E4,F4,D4,C4=64,65,62,60
    tune=[('C',[(G4,1.5),(A4,.5),(G4,1)]),('C/E',[(E4,3)]),('C',[(G4,1.5),(A4,.5),(G4,1)]),('Am',[(E4,3)]),('G',[(D5,2),(D5,1)]),('G7',[(B4,3)]),('C',[(C5,2),(C5,1)]),('C/E',[(G4,3)]),
          ('G',[(D5,2),(D5,1)]),('G7',[(F5,1.5),(D5,.5),(B4,1)]),('C',[(C5,3)]),('Am',[(E5,3)]),('C/G',[(C5,1.5),(G4,.5),(E4,1)]),('G7',[(G4,1.5),(F4,.5),(D4,1)]),('C',[(C4,3)]),('C9',[(_N,3)])]
    ev=[]; pd=[]; t=0.
    for b,(c,m) in enumerate(tune):
        k=1.0 if b<11 else 1+.035*(b-10); g=(.80,.84,.88,.92,1.,.98,.96,.90,.96,1.,.92,.88,.80,.72,.62,.50)[b]
        if b<15: ev+=[(t+(a-t)*k,n,v,d) for a,n,v,d in arps(c,t,.27*g,(0,1,2,3,2,None) if b<14 else (0,None,1,None,2,None))]
        x=t
        for n,d in m:
            if n:
                ev.append((x+.014,n,(.60 if d>=1.5 else .52)*g,d*BEAT*k+.55))
                if b in (4,8,9,11) : ev.append((x+.020,n-12 if n>=72 else n-5,.24*g,d*BEAT*k+.4))
            x+=d*BEAT*k
        if b%2==0: pd.append((t,[p+12 if p<52 else p for p in CH[c][:4]]+([CH[c][4]] if b>3 else []),2*BAR*k-.3,(.020,.024,.027,.024,.026,.022,.018,.012)[b//2]))
        t+=BAR*k
    ev+=[(t-BAR*1.1,67,.26,4.),(t-BAR*1.1+BEAT*1.1,72,.24,4.),(t-BAR*1.1+BEAT*2.3,76,.20,5.)]
    x=mix(ev,pd,t,False,.34); n=int((t+5.5)*SR); x=x[:,:n]; f=int(4*SR); x[:,-f:]*=np.linspace(1,0,f)**1.6; return x,t
_N=None
def chime():
    """the gold row: two soft notes"""
    x=mix([(0,72,.40,2.2),(.16,79,.34,2.4)],[],1.,False,.36); n=int(3.6*SR); x=x[:,:n]; x[:,-SR:]*=np.linspace(1,0,SR); return x
def out(x,name,kb,peak):
    x=x/np.abs(x).max()*peak; raw=np.clip(x.T*32767,-32768,32767).astype('<i2').tobytes(); f=os.path.join(D,name)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','2','-i','-','-codec:a','libmp3lame','-b:a',f'{kb}k','-joint_stereo','1',f+'.mp3'],input=raw,check=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(SR),'-ac','2','-i','-',os.path.join(T,name+'.wav')],input=raw,check=True); print(name,round(x.shape[1]/SR,2),'s',os.path.getsize(f+'.mp3')//1024,'KB')
if __name__=='__main__':
    D=sys.argv[1]; T=sys.argv[2] if len(sys.argv)>2 else D; os.makedirs(D,exist_ok=True); os.makedirs(T,exist_ok=True)
    a,p=loop(); pre=SR; a=np.concatenate([a[:,-pre:],a,a[:,:2*SR]],1); out(a,'loop',96,.80); b,t=reveal(); out(b,'reveal',96,.86); out(chime(),'gold',80,.5); print('period',p,'bar',BAR)
