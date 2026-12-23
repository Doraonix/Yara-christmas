/* 声音：背景音乐是自己合成的两段（source/sound/music.py）；抽线、展布、棒针的声音在这里现场合成，没有用任何录音素材 */
const Sound=(()=>{
  let c=null, main, mus, fx, get=null, list=null, muted=false, ready=null, noise=null, wool=null, yarnG, yarnF, loopN=null, loopG=null, loopT=0, revN=null, revG=null, stage='loop', lastTick=0, wanted=false, buf={}, pullR, pullG=null, pullK=0, pullAt=-9, soft=null;
  const PERIOD=83.47826086956522, BAR=PERIOD/32, PRE=.55, MUSIC=.55, PULL=.1, FR=24000, r=(a,b)=>a+Math.random()*(b-a);
  function build(){ const AC=self.AudioContext||self.webkitAudioContext; if(!AC) return; try{ c=new AC({latencyHint:'interactive'}); }catch(e){ try{ c=new AC(); }catch(_){ return; } }
    main=c.createGain(); main.gain.value=muted?0:1; const lim=c.createDynamicsCompressor(); lim.threshold.value=-10; lim.ratio.value=6; lim.attack.value=.004; lim.release.value=.2; main.connect(lim); lim.connect(c.destination);
    mus=c.createGain(); mus.gain.value=MUSIC; mus.connect(main); fx=c.createGain(); fx.gain.value=.9; fx.connect(main);
    const n=c.sampleRate*3|0; noise=c.createBuffer(1,n,c.sampleRate); let d=noise.getChannelData(0), a=0, b=0; for(let i=0;i<n;i++){ const w=Math.random()*2-1; a=.985*a+.18*w; b=.6*b+.4*w; d[i]=(a*.7+b*.5)*.5; }
    // 毛线相互摩擦：很多细小、疏密不均的沙沙声
    wool=c.createBuffer(1,n,c.sampleRate); d=wool.getChannelData(0); let e=0,t=0,g=0; for(let i=0;i<n;i++){ if(--t<0){ t=r(60,900)|0; g=Math.pow(Math.random(),2.2); } e+=(g-e)*.012; const k=Math.min(1,i/2000,(n-i)/2000); d[i]=(Math.random()*2-1)*e*k; }
    const s=c.createBufferSource(); s.buffer=wool; s.loop=true; yarnF=c.createBiquadFilter(); yarnF.type='bandpass'; yarnF.frequency.value=1500; yarnF.Q.value=.55; yarnG=c.createGain(); yarnG.gain.value=0; s.connect(yarnF); yarnF.connect(yarnG); yarnG.connect(fx); s.start();
    // 开头拉线的声音单独一路。只有这一个声源，怎么拉都不会叠起来。pullR 跟着音乐一起淡入；pullG 是两级音量连着用，进来和出去都是缓的
    const sb=c.createBuffer(1,6*FR,FR), y=c.createBufferSource(), lo=c.createBiquadFilter(), lv=c.createGain(); sb.getChannelData(0).set(felt()); y.buffer=sb; y.loop=true; lo.type='lowpass'; lo.frequency.value=700; lo.Q.value=.5; lv.gain.value=PULL; pullR=c.createGain(); pullR.gain.value=0; pullG=[c.createGain(),c.createGain()]; y.connect(lo); let o=lo; for(const g of [...pullG,pullR,lv]){ o.connect(g); o=g; } for(const g of pullG) g.gain.value=0; lv.connect(fx); y.start();
  }
  /* 粗毛线轻轻滑过亚麻布：一层闷闷的低频，慢慢起伏，首尾接得上，循环听不出来。里面没有两千赫以上的东西，采样率低一点就够 */
  function felt(){ if(soft) return soft; const m=6*FR, w=new Float32Array(m), d=new Float32Array(m), P=Math.PI*2, lp=f=>1-Math.exp(-P*f/FR), k1=lp(480), k2=lp(760), k3=lp(85), B=240, wave=i=>{ const u=P*i/m; return 1+.20*Math.sin(11*u+.7)+.15*Math.sin(17*u+2.1)+.09*Math.sin(29*u+4); }; for(let i=0;i<m;i++) w[i]=Math.random()*2-1;
    let p=0,q=0,h=0,e=0,a0=0,a1=0; for(let z=0;z<2;z++) for(let i=0;i<m;i++){ p+=(w[i]-p)*k1; q+=(p-q)*k2; h+=(q-h)*k3; if(z){ const j=i%B; if(!j){ a0=wave(i); a1=(wave(i+B)-a0)/B; } d[i]=(q-h)*(a0+a1*j); e+=d[i]*d[i]; } }   // 滤两遍，第二遍的开头正好接着第一遍的结尾
    const n=.1/Math.sqrt(e/m); for(let i=0;i<m;i++) d[i]*=n; return soft=d; }
  /* 拉线声的大小：0 是没有。手停一下、换个方向不算停 */
  function slide(k){ if(!pullG||Math.abs(k-pullK)<.004) return; for(const g of pullG) g.gain.setTargetAtTime(k,c.currentTime,k>pullK?.28:.42); pullK=k; }
  const swell=(t,d)=>{ const v=pullR.gain; v.cancelScheduledValues(t); v.setValueAtTime(v.value,t); v.linearRampToValueAtTime(1,t+d); };
  async function load(){ if(ready||!c||!get) return ready; ready=(async()=>{ for(const k of ['loop','reveal','gold']) if(list[k]){ const b=(await get(list[k])).slice().buffer; buf[k]=await new Promise((ok,no)=>{ const p=c.decodeAudioData(b,ok,no); if(p&&p.catch) p.catch(no); }); if(k==='loop') play(); } })().catch(e=>{ console.warn('sound',e); if(!loopN) swell(c.currentTime,2.4); }); return ready; }
  function play(){ if(!c||loopN||!buf.loop||stage!=='loop'||!wanted) return; loopG=c.createGain(); loopG.connect(mus); const t=c.currentTime+.05; loopG.gain.setValueAtTime(0,t); loopG.gain.linearRampToValueAtTime(1,t+3.2); loopN=c.createBufferSource(); loopN.buffer=buf.loop; loopN.loop=true; loopN.loopStart=PRE; loopN.loopEnd=PRE+PERIOD; loopN.connect(loopG); loopN.start(t,1.0); loopT=t; swell(t,2.4); }
  const fade=(g,to,t0,d)=>{ if(!g) return; const v=g.gain; v.cancelScheduledValues(t0); v.setValueAtTime(v.value,t0); v.linearRampToValueAtTime(to,t0+d); };
  function puff(t,o){ const s=c.createBufferSource(); s.buffer=o.wool?wool:noise; s.playbackRate.value=o.rate||1; const f=c.createBiquadFilter(); f.type=o.type||'bandpass'; f.Q.value=o.q||.7; f.frequency.setValueAtTime(o.f0,t); f.frequency.linearRampToValueAtTime(o.f1||o.f0,t+o.d); const g=c.createGain(); g.gain.setValueAtTime(0,t); g.gain.linearRampToValueAtTime(o.v,t+o.d*(o.a||.4)); g.gain.linearRampToValueAtTime(0,t+o.d); s.connect(f); f.connect(g); g.connect(fx); s.start(t,r(0,1.5),o.d+.1); }
  function wood(t,v,p){ for(const [f,q,d] of [[1180,1,.030],[2050,.55,.020],[3370,.22,.012]]){ const o=c.createOscillator(), g=c.createGain(); o.frequency.value=f*p; g.gain.setValueAtTime(0,t); g.gain.linearRampToValueAtTime(v*q,t+.0012); g.gain.exponentialRampToValueAtTime(.0001,t+d*3.2); o.connect(g); g.connect(fx); o.start(t); o.stop(t+d*3.4); } puff(t,{f0:2600,d:.018,v:v*.7,a:.1,q:.8}); }
  const on=()=>c&&c.state==='running'&&!muted;
  return {
    start(){ wanted=true; if(!c) build(); if(!c) return; if(c.state!=='running'&&!document.hidden){ const p=c.resume(); if(p&&p.catch) p.catch(()=>{}); } load(); play(); },
    prepare(g,l){ get=g; list=l; if(c) load(); setTimeout(felt,900); },   // 拉线声先算好，手碰到线时不耽误
    /* v：手拉得多快，0 到 1。快慢只差不到 2 dB，音色不变 */
    pull(v){ if(!c||c.state!=='running') return; const t=c.currentTime; if(v>.01) pullAt=t; slide(t-pullAt<.15?.9+.1*Math.min(1,v):0); },
    fx(k){ if(k==='cloth') slide(0); if(!on()) return; const t=c.currentTime+.01;   // 线结松开（pop）不再单独响一声，就是滑动声稍微大一点再散掉
      if(k==='cloth'){ yarnG.gain.setTargetAtTime(0,t,.1); for(const [a,d,v] of [[.05,1.35,.34],[.40,1.35,.30],[1.48,1.3,.32],[1.76,1.3,.30]]){ puff(t+a,{f0:520,f1:1250,d,v,a:.55,q:.5}); puff(t+a+d*.35,{wool:1,f0:2300,f1:1500,d:d*.65,v:v*.5,a:.6}); puff(t+a+d-.10,{f0:210,f1:110,d:.24,v:.5,a:.18,type:'lowpass'}); } } },
    knit(v,t){ if(!on()) return; yarnG.gain.setTargetAtTime(v>.02?.03+.13*v:0,c.currentTime,.06); yarnF.frequency.setTargetAtTime(1500+700*v,c.currentTime,.1); },
    row(j,sp){ if(!on()) return; const t=c.currentTime; if(t-lastTick>.085){ lastTick=t; const v=.050*r(.75,1.1); wood(t+.004,v,r(.95,1.05)); wood(t+r(.045,.07),v*.55,r(1.06,1.15)); } if(j===6&&buf.gold){ const s=c.createBufferSource(), g=c.createGain(); s.buffer=buf.gold; g.gain.value=.55; s.connect(g); g.connect(mus); s.start(t+.05); } },
    reveal(){ stage='reveal'; if(!c||!buf.reveal){ if(ready) ready.then(()=>{ if(stage==='reveal'&&!revN) this.reveal(); }); return; } if(revN) return; yarnG.gain.setTargetAtTime(0,c.currentTime,.1); let t=c.currentTime+.35; if(loopN){ const p=(t-loopT)/BAR; t=loopT+Math.ceil(p)*BAR; fade(loopG,0,Math.max(c.currentTime,t-.6),2.2); const n=loopN; n.stop(t+2.2); loopN=null; } revG=c.createGain(); revG.gain.value=1.15; revG.connect(mus); revN=c.createBufferSource(); revN.buffer=buf.reveal; revN.connect(revG); revN.start(t); },
    fill(){}, night(){ if(on()) puff(c.currentTime+.05,{f0:300,f1:180,d:3.2,v:.05,a:.5,type:'lowpass'}); },
    again(){ if(!c) return; const t=c.currentTime; slide(0); pullR.gain.cancelScheduledValues(t); pullR.gain.setTargetAtTime(0,t,.25); fade(revG,0,t,1.3); fade(loopG,0,t,1.3); for(const n of [revN,loopN]) if(n) try{ n.stop(t+1.4); }catch(e){} revN=loopN=null; stage='loop'; setTimeout(()=>{ if(stage==='loop') play(); },1700); },
    away(h){ if(!c) return; if(h) c.suspend().catch(()=>{}); else if(wanted) c.resume().catch(()=>{}); },
    toggle(){ muted=!muted; if(c){ const t=c.currentTime; main.gain.cancelScheduledValues(t); main.gain.setTargetAtTime(muted?0:1,t,.08); } return muted; },
    get state(){ return {ctx:c&&c.state,buf:Object.keys(buf),stage,loop:!!loopN,rev:!!revN,muted,pull:pullK}; }, get out(){ return {c,main}; }
  }; })();
