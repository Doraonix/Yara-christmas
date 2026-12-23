"""量 test_pull.js 录下来的拉线声：响度、峰值、频谱、起音、爆音，和音乐比。python pull_level.py 目录 [另一个目录]，给两个目录时后一个是修改后"""
import sys,json,numpy as np
from scipy.io import wavfile
from scipy.signal import lfilter,butter,sosfilt,welch
def kw(x,sr):
    """K 计权（ITU-R BS.1770）：接近人耳对响度的感觉"""
    f0,G,Q=1681.974450955533,3.999843853973347,.7071752369554196; K=np.tan(np.pi*f0/sr); V=10**(G/20); Vb=V**.4996667741545416; a0=1+K/Q+K*K
    x=lfilter([(V+Vb*K/Q+K*K)/a0,2*(K*K-V)/a0,(V-Vb*K/Q+K*K)/a0],[1,2*(K*K-1)/a0,(1-K/Q+K*K)/a0],x); f0,Q=38.13547087602444,.5003270373238773; K=np.tan(np.pi*f0/sr); a0=1+K/Q+K*K
    return lfilter([1,-2,1],[1,2*(K*K-1)/a0,(1-K/Q+K*K)/a0],x)
dB=lambda p: 10*np.log10(np.maximum(p,1e-12))
def load(d,n):
    sr,x=wavfile.read(f'{d}/{n}.wav'); return sr,(x.astype(float)/32768)
def mom(x,sr,w=.4,h=.05):
    """每 0.05 秒量一次前 0.4 秒的响度（LUFS）"""
    y=sum(kw(x[:,c],sr)**2 for c in range(2)); c=np.r_[0,np.cumsum(y)]; n=int(w*sr); t=np.arange(int(h*sr),len(y),int(h*sr)); return t/sr,-.691+dB(np.array([(c[i]-c[max(0,i-n)])/n for i in t]))
BANDS=((60,300),(300,1000),(1000,2000),(2000,4000),(4000,8000),(8000,16000))
def measure(d,g):
    J=json.load(open(f'{d}/{g}_fx.json')); sr,fx=load(d,g+'_fx'); _,mu=load(d,g+'_mus'); _,al=load(d,g+'_all'); L=min(len(fx),len(mu),len(al)); fx,mu,al=fx[:L],mu[:L],al[:L]; a0=J['a0']; a,e=int((.10-a0)*sr),int((J['open']-a0)*sr); a=max(a,0); seg=fx[a:e]; m=seg.mean(1); o={}
    y=sum(kw(fx[:,c],sr)**2 for c in range(2))[a:e]; z=sum(kw(mu[:,c],sr)**2 for c in range(2))[a:e]; o['响度']=-.691+dB(y.mean()); o['音乐响度']=-.691+dB(z.mean()); t,F=mom(fx,sr); _,M=mom(mu,sr); k=(t>a/sr+.15)&(t<e/sr); o['最响的一刻']=F[k].max(); o['比音乐最多高出']=(F-M)[k].max(); k2=k&(t>a/sr+.6); o['0.6 秒后比音乐最多高出']=(F-M)[k2].max()
    o['峰值']=np.abs(seg).max(); o['合起来峰值']=np.abs(al[a:e]).max(); f,P=welch(m,sr,nperseg=4096); df=f[1]-f[0]; o['重心 Hz']=(f*P).sum()/P.sum(); o['频段 dB']=[round(float(dB(P[(f>=lo)&(f<hi)].sum()*df)),1) for lo,hi in BANDS]; o['2k 以上占比 %']=100*P[f>=2000].sum()/P.sum()
    n=int(.01*sr); q=np.sqrt(np.convolve(m*m,np.ones(n)/n,'same'))[::n//2]; top=np.percentile(q,97); on=np.argmax(q>.1*top) if (q>.1*top).any() else 0; up=np.argmax(q>.9*top); o['起音 10→90% 毫秒']=(up-on)*5.; r=q[4:]-q[:-4]; o['20 毫秒内最大涨幅']=r.max()
    h=sosfilt(butter(4,6000,'hp',fs=sr,output='sos'),m); w=int(.002*sr); hh=np.sqrt(np.convolve(h*h,np.ones(w)/w,'same')); o['高频尖峰']=hh.max(); o['相邻采样最大跳变']=np.abs(np.diff(m)).max(); return o
if __name__=='__main__':
    D=sys.argv[1:]; 
    for g,n in (('slow','慢慢拉'),('fast','快速拉'),('shuttle','来回拉'),('tap','只点一下')):
        print('──',n)
        for d,t in zip(D,('修改前','修改后') if len(D)>1 else ('',)):
            try: o=measure(d,g)
            except FileNotFoundError: continue
            print(' ',t,' | '.join(f'{k} {v if isinstance(v,list) else round(float(v),4) if abs(v)<1 else round(float(v),1)}' for k,v in o.items()))
    for d,t in zip(D,('修改前','修改后') if len(D)>1 else ('',)):
        try: J=json.load(open(d+'/life_fx.json')); sr,x=load(d,'life_fx')
        except FileNotFoundError: continue
        w=lambda a,b: 20*np.log10(max(1e-7,np.abs(x[int((a-J['a0'])*sr):int((b-J['a0'])*sr)]).max())); print('──',t,'静音开关：静音后 %.0f dB，到织毛线时打开，没动手 %.0f dB（拉线声剩下 %s）；重看时第二次拉线峰值 %.0f dB，第一次 %.0f dB'%(w(J['mute']+.6,J['unmute']),w(J['unmute']+.05,J['again']),J['left'],w(J['tap2'],J['open2']),w(J['tap'],J['mute'])))
        try: sr,y=load(d,'slow_mute'); K=json.load(open(d+'/slow_mute.json')); q=lambda a,b: 20*np.log10(max(1e-7,np.abs(y[int((a+.1-K['a0'])*sr):int((b+.1-K['a0'])*sr)]).max())); print('   拉的时候静音再打开：静音前 %.0f dB，静音中 %.0f dB，打开后 %.0f dB'%(q(.6,1.2),q(1.8,2.6),q(3.,3.6)))
        except FileNotFoundError: pass
