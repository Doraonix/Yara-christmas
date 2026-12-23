// 接管网页的时钟：每一步正好前进一帧，图片解码、文字淡入、声音全部按这个时钟走。film.js 录像和 test_pull.js 录声音共用；在网页自己的程序之前运行
module.exports=({FPS,LEN=150})=>{
  const R={raf:self.requestAnimationFrame.bind(self),st:self.setTimeout.bind(self),ct:self.clearTimeout.bind(self),now:performance.now.bind(performance)}; let T=0,on=false,id=1e6,pend=0; const rafs=[], timers=new Map(); const F=self.FILM={k:0,log:[],t0:0,get T(){return T},get on(){return on}};
  self.requestAnimationFrame=f=>on?(rafs.push(f),id++):R.raf(f); performance.now=()=>on?T:R.now(); self.setTimeout=(f,ms=0,...a)=>{ if(!on||!(ms>0)) return R.st(f,ms,...a); const k=id++; timers.set(k,{t:T+ms,f,a}); return k; }; self.clearTimeout=k=>timers.has(k)?timers.delete(k):R.ct(k);
  const cib=self.createImageBitmap.bind(self); self.createImageBitmap=(...a)=>{ pend++; return cib(...a).finally(()=>pend--); };
  const OAC=self.OfflineAudioContext, SR=44100; let oc=null, at0=0, run=null, started=false;
  self.AudioContext=function(){ oc=new OAC(2,SR*LEN,SR); const d=oc.decodeAudioData.bind(oc); oc.decodeAudioData=(b,ok,no)=>{ pend++; return d(b).then(x=>{ pend--; ok&&ok(x); return x; },e=>{ pend--; no&&no(e); }); }; oc.s0=oc.suspend.bind(oc); oc.r0=oc.resume.bind(oc); oc.suspend=oc.resume=()=>Promise.resolve(); Object.defineProperty(oc,'state',{get:()=>'running'}); at0=T; F.audio0=F.k; return oc; };
  const tick=()=>new Promise(r=>R.st(r,0)); const settle=async()=>{ await tick(); while(pend>0) await tick(); await tick(); };
  const anims=first=>{ for(const a of document.getAnimations()){ if(a._v==null){ a._v=T-(first?a.currentTime||0:0); a.pause(); } const e=a.effect.getComputedTiming().endTime, c=T-a._v; if(c>=e) a.finish(); else a.currentTime=c; } };
  F.freeze=()=>{ T=1e6; on=true; F.t0=T; anims(1); };   // 定格之后才开始的淡入淡出一律从这一帧算起，每次录出来都一样
  F.step=async()=>{ T+=1000/FPS; F.k++; if(oc&&started){ await F.susp; }
    for(let g=0;g<500;g++){ let d=null; for(const [k,v] of timers) if(v.t<=T&&(!d||v.t<d[1].t)) d=[k,v]; if(!d) break; timers.delete(d[0]); d[1].f(...d[1].a); await tick(); }
    if(F.script) F.script((T-F.t0)/1000,1/FPS); const q=rafs.splice(0); for(const f of q) f(T); await settle(); anims(); document.body.getBoundingClientRect();
    if(oc){ const t=(T-at0)/1000+1/FPS; F.susp=oc.s0(Math.min(t,LEN-1)); if(!started){ started=true; run=oc.startRendering(); } else oc.r0(); }
    const Y=self.YARA, moving=document.getAnimations().some(a=>a.playState!=='finished'&&a._v!=null&&T-a._v<a.effect.getComputedTiming().endTime+60); F.same=Y.scene==='Knit'&&!moving&&Y.S.pic!=null&&Y.S.pic===F.pic; F.pic=Y.S.pic; let mb=0; if(Y.G&&Y.G.tex) for(const n in Y.G.tex){ const x=Y.G.tex[n], i=Y.M.img[n]; mb+=(x.w||0)*(x.h||0)*4*(i&&i.m?4/3:1)/1048576; } F.log.push([+((T-F.t0)/1000).toFixed(3),Y.scene,+(Y.S.t||0).toFixed(3),Y.S.mode||'',Math.round(mb)]); return Y.scene; };
  F.sound=async()=>{ if(!oc) return null; await F.susp; oc.r0(); const b=await run, n=Math.min(b.length,Math.ceil((T-at0)/1000*SR)); const o=new Int16Array(n*2), l=b.getChannelData(0), r=b.getChannelData(1); for(let i=0;i<n;i++){ o[i*2]=Math.max(-1,Math.min(1,l[i]))*32767; o[i*2+1]=Math.max(-1,Math.min(1,r[i]))*32767; } const u=new Uint8Array(o.buffer); let s=''; for(let i=0;i<u.length;i+=32768) s+=String.fromCharCode.apply(null,u.subarray(i,i+32768)); return {b:btoa(s),sr:SR,at:(at0-F.t0)/1000}; };
};
