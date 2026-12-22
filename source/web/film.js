// 逐帧录成视频（检查动作用，也是打不开网页时的备用）：node film.js 页面.html 输出目录
// 环境变量：VW VH DPR FPS 画面；FROM TO 只截这一段帧（分几个进程一起录）；SHOT=0 只走流程不截图；END 结尾停多少秒；CLEAN=1 不录静音和重看按钮；SLOW=1 滑得慢一些，看录像的人才看得清日期
// 做法：接管网页的时钟，每一步正好前进一帧，图片解码、文字淡入、声音全部按这个时钟走，所以和机器快慢无关
const {chromium}=require('playwright'); const fs=require('fs'), path=require('path'); const [,,file,out]=process.argv; const E=(k,d)=>process.env[k]==null?d:+process.env[k];
const VW=E('VW',412), VH=E('VH',892), DPR=E('DPR',2), FPS=E('FPS',30), FROM=E('FROM',0), TO=E('TO',1e9), SHOT=E('SHOT',1), END=E('END',9); fs.mkdirSync(out,{recursive:true});
const clock=({FPS})=>{ // 在网页自己的程序之前运行
  const R={raf:self.requestAnimationFrame.bind(self),st:self.setTimeout.bind(self),ct:self.clearTimeout.bind(self),now:performance.now.bind(performance)}; let T=0,on=false,id=1e6,pend=0; const rafs=[], timers=new Map(); const F=self.FILM={k:0,log:[],t0:0,get T(){return T},get on(){return on}};
  self.requestAnimationFrame=f=>on?(rafs.push(f),id++):R.raf(f); performance.now=()=>on?T:R.now(); self.setTimeout=(f,ms=0,...a)=>{ if(!on||!(ms>0)) return R.st(f,ms,...a); const k=id++; timers.set(k,{t:T+ms,f,a}); return k; }; self.clearTimeout=k=>timers.has(k)?timers.delete(k):R.ct(k);
  const cib=self.createImageBitmap.bind(self); self.createImageBitmap=(...a)=>{ pend++; return cib(...a).finally(()=>pend--); };
  const OAC=self.OfflineAudioContext, SR=44100; let oc=null, at0=0, run=null, started=false;
  self.AudioContext=function(){ oc=new OAC(2,SR*150,SR); const d=oc.decodeAudioData.bind(oc); oc.decodeAudioData=(b,ok,no)=>{ pend++; return d(b).then(x=>{ pend--; ok&&ok(x); return x; },e=>{ pend--; no&&no(e); }); }; oc.s0=oc.suspend.bind(oc); oc.r0=oc.resume.bind(oc); oc.suspend=oc.resume=()=>Promise.resolve(); Object.defineProperty(oc,'state',{get:()=>'running'}); at0=T; F.audio0=F.k; return oc; };
  const tick=()=>new Promise(r=>R.st(r,0)); const settle=async()=>{ await tick(); while(pend>0) await tick(); await tick(); };
  const anims=()=>{ for(const a of document.getAnimations()){ if(a._v==null){ a._v=T-(a.currentTime||0); a.pause(); } const e=a.effect.getComputedTiming().endTime, c=T-a._v; if(c>=e) a.finish(); else a.currentTime=c; } };
  F.freeze=()=>{ T=R.now(); on=true; F.t0=T; anims(); };
  F.step=async()=>{ T+=1000/FPS; F.k++; if(oc&&started){ await F.susp; }
    for(let g=0;g<500;g++){ let d=null; for(const [k,v] of timers) if(v.t<=T&&(!d||v.t<d[1].t)) d=[k,v]; if(!d) break; timers.delete(d[0]); d[1].f(...d[1].a); await tick(); }
    if(F.script) F.script((T-F.t0)/1000,1/FPS); const q=rafs.splice(0); for(const f of q) f(T); await settle(); anims(); document.body.getBoundingClientRect();
    if(oc){ const t=(T-at0)/1000+1/FPS; F.susp=oc.s0(Math.min(t,149)); if(!started){ started=true; run=oc.startRendering(); } else oc.r0(); }
    const Y=self.YARA; let mb=0; if(Y.G&&Y.G.tex) for(const n in Y.G.tex){ const x=Y.G.tex[n], i=Y.M.img[n]; mb+=(x.w||0)*(x.h||0)*4*(i&&i.m?4/3:1)/1048576; } F.log.push([+((T-F.t0)/1000).toFixed(3),Y.scene,+(Y.S.t||0).toFixed(3),Y.S.mode||'',Math.round(mb)]); return Y.scene; };
  F.sound=async()=>{ if(!oc) return null; await F.susp; oc.r0(); const b=await run, n=Math.min(b.length,Math.ceil((T-at0)/1000*SR)); const o=new Int16Array(n*2), l=b.getChannelData(0), r=b.getChannelData(1); for(let i=0;i<n;i++){ o[i*2]=Math.max(-1,Math.min(1,l[i]))*32767; o[i*2+1]=Math.max(-1,Math.min(1,r[i]))*32767; } const u=new Uint8Array(o.buffer); let s=''; for(let i=0;i<u.length;i+=32768) s+=String.fromCharCode.apply(null,u.subarray(i,i+32768)); return {b:btoa(s),sr:SR,at:(at0-F.t0)/1000}; };
};
const actor=calm=>{ // 像真人一样：等一会儿，拉线，再不紧不慢地往下滑
  const st=document.getElementById('stage'), W=st.clientWidth, H=st.clientHeight, L=st.getBoundingClientRect().left; const ev=(n,x,y)=>st.dispatchEvent(new PointerEvent(n,{clientX:L+x,clientY:y,pointerId:7,button:0,bubbles:true,cancelable:true})); const ease=x=>x*x*(3-2*x); let g=null, wait=4.8, n=0; const F=self.FILM;
  F.script=(t,dt)=>{ const Y=self.YARA, sc=Y.scene;
    if(g){ g.u=Math.min(1,g.u+dt/g.d); const e=g.lin?g.u:ease(g.u); ev('pointermove',g.x+(g.dx||0)*e,g.y+g.dy*e); if(g.u>=1){ ev('pointerup',g.x+(g.dx||0),g.y+g.dy); g=null; } return; }
    wait-=dt; if(wait>0) return;
    if(sc==='Bow'&&Y.S.mode==='idle'){ g={x:W*.62,y:H*.72,dx:-6,dy:H*.2,d:1.5,u:0}; ev('pointerdown',g.x,g.y); wait=1; }
    else if(sc==='Knit'){ const s=Y.S; if(s.t>5.9&&s.gate!=null){ wait=.2; return; } const slow=n<2; g=calm&&!slow?{x:W*.5,y:H*.36,dx:W*.02,dy:H*.2,d:.62,u:0,lin:false}:{x:W*.5,y:H*.36,dx:W*.02,dy:H*(slow?.17:.27),d:slow?.75:.42,u:0,lin:!slow}; ev('pointerdown',g.x,g.y); n++; wait=slow?.55:calm?.36:(s.t<34?.62:.8); } };
};
(async()=>{ const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}); const p=await b.newPage({viewport:{width:VW,height:VH},deviceScaleFactor:DPR}); const err=[]; p.on('pageerror',e=>err.push(e.message)); await p.addInitScript(clock,{FPS});
  await p.goto('file://'+path.resolve(file)+'#debug'); await p.waitForFunction(()=>self.YARA&&YARA.scene==='Bow'&&document.querySelector('#dark').style.opacity==='0',null,{timeout:90000,polling:'raf'}); if(E('CLEAN',0)) await p.addStyleTag({content:'#mute,#again{visibility:hidden!important}'}); await p.evaluate(()=>FILM.freeze()); await p.evaluate(actor,E('SLOW',0));
  let k=0, stop=1e9, t0=Date.now(); for(;k<Math.min(TO,stop);k++){ const sc=await p.evaluate(skip=>{ const g=YARA.G&&YARA.G.g; if(g){ if(skip) g.drawArrays=g.drawElements=()=>{}; else if(Object.prototype.hasOwnProperty.call(g,'drawArrays')){ delete g.drawArrays; delete g.drawElements; } } return FILM.step(); },!SHOT||k<FROM);   // 还没到要截的那一段时不画，只走流程
     if(SHOT&&k>=FROM) await p.screenshot({path:`${out}/f${String(k).padStart(5,'0')}.jpg`,type:'jpeg',quality:96}); if(stop>1e8&&sc==='Night'&&await p.evaluate(()=>document.querySelector('#again').classList.contains('on'))) stop=k+Math.round(END*FPS); if(k%150===149) console.log('frame',k+1,sc,((Date.now()-t0)/1000).toFixed(0)+'s'); if(k>200*FPS) break; }
  const log=await p.evaluate(()=>FILM.log); fs.writeFileSync(out+'/log.json',JSON.stringify(log)); const mk=[]; for(const r of log) if(!mk.length||mk[mk.length-1][1]!==r[1]) mk.push(r); const top={}; for(const r of log) top[r[1]]=Math.max(top[r[1]]||0,r[4]); console.log('贴图占显存的最高值 MB',JSON.stringify(top)); console.log('frames',k,'scenes',mk.map(r=>r[1]+' '+r[0].toFixed(1)+'s').join(' | '),'errors',err);
  if(TO>1e8){ const s=await p.evaluate(()=>FILM.sound()); if(s){ const pcm=Buffer.from(s.b,'base64'), h=Buffer.alloc(44); h.write('RIFF',0); h.writeUInt32LE(36+pcm.length,4); h.write('WAVEfmt ',8); h.writeUInt32LE(16,16); h.writeUInt16LE(1,20); h.writeUInt16LE(2,22); h.writeUInt32LE(s.sr,24); h.writeUInt32LE(s.sr*4,28); h.writeUInt16LE(4,32); h.writeUInt16LE(16,34); h.write('data',36); h.writeUInt32LE(pcm.length,40); fs.writeFileSync(out+'/sound.wav',Buffer.concat([h,pcm])); fs.writeFileSync(out+'/sound_at.txt',String(s.at)); console.log('sound starts at',s.at.toFixed(2)+'s'); } }
  await b.close(); })();
