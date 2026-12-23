/* 流程：包裹 → 抽线 → 布打开 → 推近 → 一行行织 → 拉远 → 填成树 → 灯暗 */
(()=>{'use strict';
const $=i=>document.getElementById(i), stage=$('stage'), cv=$('cv'), M=MANIFEST, now=()=>performance.now()/1000;
// 改文案时漏了引号或逗号，网页读不出文案：直接说明，不要一片黑。正常打开时不会出现
if(typeof TEXT==='undefined'||typeof DATES==='undefined'){ const p=document.createElement('p'); p.textContent='文案区里有个引号或逗号写漏了，检查一下文件最上面刚改过的那句'; p.style.cssText='position:absolute;z-index:99;left:10%;right:10%;top:42%;margin:0;text-align:center;line-height:1.8;color:#f0e7d6;font-size:18px'; stage.append(p); return; }
const sleep=ms=>new Promise(r=>setTimeout(r,ms));

/* ───────── 素材：每一包拆成若干段 base64，排在网页后面，边解析边解码；用到哪张就只等到哪张 ───────── */
const packs={};
function pack(n){ if(packs[n]) return packs[n].all; const P=packs[n]={buf:new Uint8Array(M.packs[n][0]),got:0,wait:[]}; P.all=(async()=>{ const W=8001*20; let o=0,t=performance.now();
  for(let k=0;k<M.packs[n][1];k++){ let el; while(!(el=$('p-'+n+'-'+k))||!(el.nextElementSibling||document.readyState!=='loading')) await sleep(25);
    const s=el.textContent; el.remove(); for(let i=1;i<s.length;i+=W){ const b=atob(s.slice(i,i+W)); for(let j=0,L=b.length;j<L;j++) P.buf[o++]=b.charCodeAt(j); P.got=o; if(performance.now()-t>6){ P.wait=P.wait.filter(w=>w[0]>o||(w[1](),false)); await sleep(0); t=performance.now(); } } }
  P.got=Infinity; for(const w of P.wait) w[1](); P.wait=[]; })(); return P.all; }
const bytes=async i=>{ pack(i.p); const P=packs[i.p]; if(P.got<i.o+i.n) await new Promise(r=>P.wait.push([i.o+i.n,r])); return P.buf.subarray(i.o,i.o+i.n); };
async function bitmap(n){ const i=M.img[n], blob=new Blob([await bytes(i)],{type:'image/webp'});
  if(self.createImageBitmap){ try{ return await createImageBitmap(blob,{premultiplyAlpha:i.a?'premultiply':'none',colorSpaceConversion:'none'}); }catch(e){} }
  const im=new Image(); im.src=URL.createObjectURL(blob); await im.decode(); URL.revokeObjectURL(im.src); return im; }
const done=b=>{ if(b&&b.close) b.close(); };

/* ───────── 贴图：用到才上传，用完就放 ───────── */
let G=null, lost=false; const busy=new Map(), bad=new Map(), queue=[], mips=n=>!!M.img[n].m||cv.width<1000;   // 低分辨率屏幕上所有图都要缩小显示，用多级缩放图避免布纹闪烁
/* 要用的图都到齐了吗；没到的顺手去取。有一张怎么都解不出来时跳过它，不让她卡在半路 */
function need(...ns){ let ok=true; for(const n of ns){ if(G.tex[n]||!M.img[n]||bad.get(n)>2) continue; ok=false; if(busy.has(n)||lost) continue;
  busy.set(n,1); bitmap(n).then(b=>{ if(b.width*b.height>5e5) queue.push({n,b,y:0}); else { if(!lost&&!dropped.has(n)) G.upload(n,b,M.img[n].r,{alpha:!!M.img[n].a,mip:mips(n)}); end(n,b); } }).catch(e=>{ console.warn(n,e); bad.set(n,(bad.get(n)||0)+1); end(n); }); } return ok; }
const end=(n,b)=>{ done(b); busy.delete(n); dropped.delete(n); };
/* 后面才用的图，在后台一两张地备着，不和正在放的画面抢解码 */
const later=ns=>{ for(const n of ns){ if(busy.size>1) return; need(n); } };
/* 大图分几帧上传，每帧只传一条，画面就不会顿一下 */
function pump(){ const q=queue[0]; if(!q) return; if(lost||dropped.has(q.n)){ if(q.t) G.g.deleteTexture(q.t.t); queue.shift(); end(q.n,q.b); return; } if(!q.t) q.t=G.slices(q.b,{mip:mips(q.n)}); q.y=q.t.part(q.y,Math.ceil(4.5e5/q.b.width)); if(q.y>=q.b.height){ q.t.finish(q.n,M.img[q.n].r); queue.shift(); end(q.n,q.b); } }
const dropped=new Set();
function drop(...ns){ for(const n of ns){ if(busy.has(n)) dropped.add(n); G.free(n); } }
/* 连续画面：提前解几帧，只留附近的 */
class Reel{
  constructor(names){ this.n=names; this.c=new Map(); this.b=new Set(); this.slot=new Map(); this.f=new Map(); this.id=++Reel.k; this.reset(); }
  reset(){ this.slot.clear(); this.free=['a','b','c'].map(x=>'f'+this.id+x); this.of={}; }   // of：哪块贴图里现在是第几张
  want(i,ahead=7,behind=2){ const a=Math.max(0,i-behind), b=Math.min(this.n.length-1,i+ahead); for(const k of [...this.c.keys()]) if(k<a-(behind?2:0)||k>b+2){ done(this.c.get(k)); this.c.delete(k); }
    for(let r=0;r<=Math.max(ahead,behind)&&this.b.size<4;r++) for(const k of [i+r,i-r]) if(k>=a&&k<=b&&!this.c.has(k)&&!this.b.has(k)&&!(this.f.get(k)>2)&&this.b.size<4){ this.b.add(k); bitmap(this.n[k]).then(x=>{ this.dead?done(x):this.c.set(k,x); }).catch(()=>this.f.set(k,(this.f.get(k)||0)+1)).finally(()=>this.b.delete(k)); } }
  has(i){ return this.slot.has(i)||this.c.has(i)||this.f.get(i)>2; }
  /* 返回这一帧的贴图名；还没解好就返回 null */
  tex(i,keep){ if(this.slot.has(i)){ const s=this.slot.get(i); this.slot.delete(i); this.slot.set(i,s); return s; } const b=this.c.get(i); if(!b) return null;
    let s=this.free.pop(); if(!s){ for(const [k,v] of this.slot) if(k!==keep){ s=v; this.slot.delete(k); break; } } G.fill(G.room(s,M.pullS[0],M.pullS[1],{mip:cv.width<1000}),b,0,1e9,true); this.slot.set(i,s); this.of[s]=i; return s; }
  /* 画第 a、b 两块贴图，b 占 f */
  draw(a,b,f){ G.tiles(a,b,M.img[this.n[this.of[a]]],M.img[this.n[this.of[b]]],f); }
  near(i){ let best=null; for(const k of [...this.slot.keys(),...this.c.keys()]) if(best==null||Math.abs(k-i)<Math.abs(best-i)) best=k; return best; }
  end(){ this.dead=1; for(const b of this.c.values()) done(b); this.c.clear(); for(const s of this.slot.values()) G.free(s); this.slot.clear(); }
}
Reel.k=0;
/* 布打开的画面：第一张是整幅，往后每张只有变了的几块，按顺序贴进同一张大图。没动的布就是同一份像素，不会闪；手机要解的图也不到一半 */
class Film{
  /* 主干一秒 30 张（names）；布动得快的地方两张之间还有一张（half：第几张后面 → 图名），合起来一秒 60 张。中间那张不贴进大图，只在当时盖上去画一次，来不及就不用，改成前后两张过渡 */
  constructor(names,half){ this.n=names; this.f=new Map(); this.L=[{p:'film',at:k=>names[k],s:M.openS},{p:'half',at:k=>half[k],s:M.halfS}]; for(const l of this.L){ l.c=new Map(); l.b=new Set(); } this.reset(); }
  reset(){ this.i=-1; this.T=null; for(const l of this.L) l.u=[]; }   // i：主干贴到第几张了；u：两块轮流用的贴图里各是哪一张、传到哪了
  got(k,h=0){ const u=this.L[h].u[k%2]; return !!u&&u.k===k&&!!u.ok; }
  /* 底图在不在；刚换过（第一次、重看、显卡重置）就从头贴起 */
  base(){ const T=G.tex[this.n[0]]; if(!T){ this.reset(); need(this.n[0]); if(bad.get(this.n[0])>2) this.bad=1; return false; } if(T!==this.T){ this.reset(); this.T=T; this.i=0; } return true; }
  /* 提前解图：按要用的先后排，主干优先 */
  want(ahead){ const i=Math.max(this.i,0), J=[]; for(const h of [0,1]){ const l=this.L[h], a=h?i:i+1, b=h?(this.lite?-1:i+4):Math.min(this.n.length-1,i+ahead); for(const k of [...l.c.keys()]) if(k<a||k>b+2){ done(l.c.get(k)); l.c.delete(k); }
      if(!this.bad) for(let k=a;k<=b;k++) if(l.at(k)&&!l.c.has(k)&&!l.b.has(k)&&!this.got(k,h)) J.push([k+h*2,k,h]); }
    J.sort((x,y)=>x[0]-y[0]); for(const [,k,h] of J){ const l=this.L[h]; if(l.b.size>=(h?2:4)) continue; l.b.add(k); bitmap(l.at(k)).then(x=>{ this.dead||(h&&k<this.i)?done(x):l.c.set(k,x); }).catch(()=>{ if(h){ this.lite=1; return; } const t=(this.f.get(k)||0)+1; this.f.set(k,t); if(t>2) this.bad=1; }).finally(()=>l.b.delete(k)); } }
  can(i){ i=Math.min(i,this.n.length-1); if(this.i<0) return false; for(let k=this.i+1;k<=i;k++) if(!this.got(k)&&!this.L[0].c.has(k)) return false; return true; }
  calm(){ return this.bad||this.L[0].c.size>4||!(this.L[0].b.size+this.L[1].b.size); }   // 手里攒够了，可以去忙别的
  /* 把第 k 张的小图传给显卡，先不贴。px：这一次最多传多少像素；返回还剩多少。总是提前传、分几次传完，每一帧的活儿差不多重，画面就不会顿 */
  part(k,px=1e9,h=0){ const l=this.L[h], b=l.c.get(k); if(this.i<0||!b||px<=0||this.got(k,h)) return px; let u=l.u[k%2]; if(!u||u.k!==k) u=l.u[k%2]={k,y:0}; const y=u.y; u.y=G.fill(G.room(l.p+k%2,l.s[0],l.s[1],{mip:cv.width<1000}),b,y,Math.ceil(px/b.width)); if(u.y>=b.height){ u.ok=1; done(b); l.c.delete(k); } return px-(u.y-y)*b.width; }
  to(i,f=0){ while(this.i<i){ this.part(this.i+1); if(!this.got(this.i+1)) break; G.paste('film'+(this.i+1)%2,this.n[0],M.img[this.n[this.i+1]].b); this.i++; }
    const k=this.i; let px=2.9e6; if(!this.lite&&f<.45) px-=1e9-this.part(k,1e9,1); px=this.part(k+1,Math.max(px,1.1e6)); if(!this.lite) px=this.part(k+1,px,1); this.part(k+2,px); }
  /* 把第 k 张变了的几块盖在大图上 */
  over(k,h,a){ const l=this.L[h], nm=l.p+k%2, F=G.tex[nm]; if(!F||a<=.01) return; const r=M.img[this.n[0]].r, p=(r[2]-r[0])/this.T.w; for(const [sx,sy,x,y,w,q] of M.img[l.at(k)].b){ const X=r[0]+(x-sx)*p, Y=r[3]-(y-sy)*p; F.rect=[X,Y-F.h*p,X+F.w*p,Y]; G.draw(nm,{a,clip:[r[0]+x*p,r[3]-(y+q)*p,r[0]+(x+w)*p,r[3]-y*p]}); } }
  /* 画到第 i 张；f 是往下一张走了多少。有中间那张：前半段过渡到它，后半段再过渡到下一张 */
  draw(a,f){ if(!G.draw(this.n[0],{a})) return; const i=this.i, n=this.got(i+1); if(f<=.01) return; if(this.got(i,1)){ this.over(i,1,a*Math.min(1,f*2)); if(n) this.over(i+1,0,a*(f*2-1)); } else if(n) this.over(i+1,0,a*f); }
  end(){ this.dead=1; for(const l of this.L){ for(const b of l.c.values()) done(b); l.c.clear(); } drop('film0','film1','half0','half1',this.n[0]); }
}

/* ───────── 画面大小 ───────── */
const FW=28.4, FH=28.4*2676/1236; let W=1,H=1,asp=2.165;
/* 电脑这类低分屏按整数倍多画一些再缩小，布纹才不会起波纹 */
function size(){ const iw=innerWidth, ih=innerHeight, wide=iw/ih>.64; let w=iw,h=ih; if(wide){ h=ih; w=Math.round(ih*1236/2676); } stage.style.width=w+'px'; stage.style.height=h+'px';
  const pr=Math.min(devicePixelRatio||1,3), d=pr<2?pr*Math.ceil(2/pr):pr, k=Math.min(1,Math.sqrt(5.4e6/(w*h*d*d))); W=w; H=h; asp=h/w; const cw=Math.round(w*d*k), ch=Math.round(h*d*k); if(cv.width!==cw||cv.height!==ch){ cv.width=cw; cv.height=ch; }
  stage.style.setProperty('--u',clamp(w/412,.72,1.5)+'px'); U=clamp(w/412,.72,1.5); fitAll(); wake(); }
const wake=()=>{ if(scene===Knit) S.drawn=''; if(scene===Night&&S.still){ S.still=false; S.t=34; } };   // 结尾静止后不再重画；尺寸变了或切回来时要补画一次
let U=1;
const cover=()=>Math.min(FW,FH/asp);
/* 全景。开场对准包裹；揭晓和结尾从上边对齐。屏幕比样图矮（浏览器上下有工具栏）时镜头稍微退后，左右多露一点布，让织片、线和字都放得下 */
const wideCam=kind=>{ if(kind==='bow'){ const w=cover(), h=w*asp; return {x:11,y:clamp(5.9,6.3-FH/2+h/2,6.3+FH/2-h/2),w}; }
  const s=clamp((2.165-asp)/.4,0,1), w=Math.min(mix(FW,32.2,s),FH/asp), h=w*asp, top=Math.min(6.3+FH/2,30.05+h*mix(.1137,mix(.055,.08,clamp((asp-1.55)/.215,0,1)),s)); return {x:11,y:Math.max(top-h/2,6.3-FH/2+h/2),w}; };
const closeCam=(t,x=10,w=10)=>{ const j=Math.max(0,t), h=w*asp; return {x,y:clamp(K.ny(j)+h*.38-h/2,-13.35+h/2,36.98-h/2),w}; };   // 不越过布的上下边
const lerpCam=(a,b,k)=>{ const w=a.w*Math.pow(b.w/a.w,k), q=Math.abs(b.w-a.w)<1e-6?k:(w-a.w)/(b.w-a.w); return {x:mix(a.x,b.x,q),y:mix(a.y,b.y,q),w}; };

/* ───────── 文字 ───────── */
const widest=el=>{ let m=0; el.style.whiteSpace='pre'; for(const l of el.querySelectorAll('.l')){ const r=document.createRange(); r.selectNodeContents(l); m=Math.max(m,r.getBoundingClientRect().width); } el.style.whiteSpace=''; return m; };
/* 先按正常字号放；一行放不下就略缩小；再放不下才折行，保证任何字数都不会被截断 */
function fit(el,base,maxH){ const avail=el.clientWidth, ls=[...el.querySelectorAll('.l')]; if(!ls.length||!avail) return;
  let k=1; for(;k>.795;k-=.04){ el.style.fontSize=base*U*k+'px'; if(widest(el)<=avail+.5) break; } if(k<=.795) k=.88;
  for(;k>.4;k-=.04){ el.style.fontSize=base*U*k+'px'; if(el.scrollHeight<=maxH+1) break; } }
const words={opening:$('w-opening'),row6:$('w-row6'),note0:$('w-note0'),note1:$('w-note1'),surprise:$('w-surprise'),ending:$('w-ending'),date:$('w-date')};
function setWords(){ lines(words.opening,TEXT.opening); lines(words.row6,TEXT.row6); lines(words.surprise,TEXT.surprise); words.ending.textContent=''; for(const t of [].concat(TEXT.ending)){ const p=document.createElement('span'); p.className='p'; lines(p,t); words.ending.append(p); } }
/* 全景里那根线的下沿（画面坐标）。揭晓和结尾的字放在它下面，不压在线上 */
const YARN=[[-1,-3.6],[.5,-5.4],[2.4,-6.5],[5.5,-7.05],[7.9,-6.7],[11.6,-5.95],[14.3,-6.2],[17.1,-7],[19.8,-8],[21.7,-8.8],[22.6,-9.6],[23.5,-10.6],[24.4,-12.1],[25.4,-15.6],[26.2,-24]];
const yarnLow=(a,b)=>{ const at=x=>{ let i=1; while(i<YARN.length-1&&YARN[i][0]<x) i++; const p=YARN[i-1], q=YARN[i]; return mix(p[1],q[1],clamp((x-p[0])/(q[0]-p[0]),0,1)); }; return Math.min(at(a),at(b),...YARN.filter(p=>p[0]>a&&p[0]<b).map(p=>p[1])); };
/* 每一行字真正占的位置：左、右、上（相对这一段的顶）*/
function boxes(el){ const L=stage.getBoundingClientRect().left, f=parseFloat(el.style.fontSize), out=[]; for(const l of el.querySelectorAll('.l')){ const g=document.createRange(), y=l.getBoundingClientRect().top; g.selectNodeContents(l); for(const r of g.getClientRects()) if(r.width>1) out.push([r.left-L,r.right-L,l.offsetTop+r.top-y+(r.height-f)/2]); } return [out,f]; }
/* 放在线的下面，离底边 rest；放不下就先收紧行距，再略缩小，再折行；改得特别长时才允许盖到线上 */
function place(el,base,rest,maxH){ if(!el.clientWidth||!el.querySelector('.l')) return; const c=wideCam('knit'), h=c.w*asp, inset=Math.max(0,parseFloat(getComputedStyle($('again')).bottom)-20*U)||0; el.style.bottom='auto'; el.style.top='0px'; const top=y=>{ el.style.top=y+'px'; };
  for(const wrap of [0,1]) for(const [lh,gap,min] of [[1.72,9,.92],[1.56,5,.8]]) for(let k=1;k>min-.01;k-=.04){ el.style.lineHeight=lh; el.style.setProperty('--gap',gap); el.style.fontSize=base*U*k+'px'; const [bs,f]=boxes(el), hh=el.offsetHeight; if(!wrap&&widest(el)>el.clientWidth+.5) continue;
    let y=0; for(const b of bs) y=Math.max(y,(c.y+h/2-yarnLow(c.x-c.w/2+b[0]/W*c.w,c.x-c.w/2+b[1]/W*c.w))/h*H+.32*f-b[2]);
    const last=bs[bs.length-1], low=(el===words.ending&&last&&last[1]>W-58*U?64:30)*U+inset; if(y+hh<=H-low){ top(Math.max(y,H-rest*U-inset-hh)); return; } }
  el.style.lineHeight=''; el.style.removeProperty('--gap'); fit(el,base,maxH); top(H-rest*U-inset-el.offsetHeight); }
/* 每次约会的字和第 6 行那句同一个字号、同一个位置。屏幕矮的时候，单数行从上面横过去的那根线会碰到第三行字：线先松下来一点（keep），还不够再收一点行距 */
let keep=1; function fitNotes(){ const f=Math.min(25*U,words.note0.clientWidth/LINE), px=W/10, top=H*.126, needle=H*.38, room=needle-(LAY+.50)*px-9*U-top, lh=clamp((room/f-.5)/2.5,1.42,1.72); for(const k of ['note0','note1']){ words[k].style.fontSize=f+'px'; words[k].style.lineHeight=lh; }
  keep=clamp(((needle-(top+f*(2.5*lh+.5))-12*U)/px-.45-LAY)/(1.85-LAY),0,1); }
function fitAll(){ if(!words.opening.childNodes.length) return; fit(words.opening,25,H*.17); fit(words.row6,25,H*.165); fitNotes(); place(words.surprise,25,92,H*.25); place(words.ending,23,74,H*(asp<2?.27:.33)); words.date.style.fontSize=18*U+'px'; }
const say=k=>{ const c=words[k].classList; c.remove('off'); c.add('on'); }, hush=k=>{ const c=words[k].classList; if(c.contains('on')){ c.remove('on'); c.add('off'); } };
const day0=(()=>{ const [y,m,d]=DATES.start.split('-').map(Number); return [y,m-1,d]; })();
const dateText=j=>{ const d=new Date(day0[0],day0[1],day0[2]+j-1); return DATES.format(d.getMonth()+1,d.getDate()); };
/* 哪一行停下来看字 → 那天的几组话。第 6 行的第一组就是 row6 那句 */
const ROW6={}, DAYS=new Map(), seen=new Set(); let stops=[], fontsIn=false;   // seen：看完的行，重看时不再停
function setDays(fix=x=>x){ DAYS.clear(); const a=new Date(...day0); for(const k in TEXT.days||{}){ const m=String(k).match(/(\d+)\D+(\d+)/), j=m?Math.round((new Date(day0[0],m[1]-1,+m[2])-a)/864e5)+1:0, l=[].concat(TEXT.days[k]).map(String).filter(x=>x.trim()); if(!(j>0&&j<40)){ console.warn('这个日期没有对应的行：',k); continue; } if(l.length) DAYS.set(j,fix(l)); }
  if(String(TEXT.row6||'').trim()) DAYS.set(6,[ROW6,...(DAYS.get(6)||[])]); stops=[...DAYS.keys()].sort((x,y)=>x-y); }
/* 换一组字：旧的先淡出，新的接着一行行出来。d：1 往后翻，-1 往回翻，0 刚停下来。返回用的是哪一块 */
function flip(old,text,d){ const k=text===ROW6?'row6':old==='note0'?'note1':'note0', el=words[k], c=el.classList; if(old){ const o=words[old].classList; o.toggle('back',d<0); hush(old); o.add('swap'); }
  if(k!=='row6') lines(el,text); el.querySelectorAll('.l').forEach((l,n)=>{ l.style.transitionDelay=d?.17+n*.26+'s':n*.32+'s'; }); c.remove('on','off','swap','back'); c.toggle('next',!!d); if(d<0) c.add('back'); el.getBoundingClientRect(); c.add('on'); return k; }
let dateRow=0;
function showDate(j){ if(j===dateRow) return; const el=words.date, back=j<dateRow; dateRow=j; const old=[...el.children]; for(const o of old){ if(o.dataset.x) continue; o.dataset.x=1; o.style.opacity=0; o.style.transform=`translateY(${back?.32:-.32}em)`; setTimeout(()=>o.remove(),260); } while(el.children.length>3) el.firstChild.remove();
  if(j<1) return; const b=document.createElement('b'); b.textContent=dateText(j); if(j===6) b.className='gold'; b.style.opacity=0; b.style.transform=`translateY(${back?-.32:.32}em)`; el.append(b); b.getBoundingClientRect(); b.style.opacity=1; b.style.transform='none'; }

/* ───────── 各个阶段 ───────── */
let scene=null, S={}, clock=0; const P={down:false,x:0,y:0,x0:0,y0:0,t0:0,moved:0};
const perUnit=()=>W/G.cam.w;                          // 一针宽 = 多少屏幕像素
const NOL=[0,.5,0,.8,.5,.5,0,1], CLOSE=[.55,.42,0,.8,.5,.5,0,1];
const lightMix=(a,b,k)=>a.map((v,i)=>mix(v,b[i],k));

const Bow={ // 包裹：手指拖多远，线就抽出来多少；松手或点一下就自己解开
  enter(){ S={mode:'idle',D:0,want:0,v:0,k:0,n:0,t:0,reel:new Reel(M.pull)}; G.light=NOL.slice(); need('parcel'); },
  idx(D){ const a=M.pullD; let i=0; while(i<M.pullN-1&&a[i+1]<=D) i++; if(i>=M.pullN-1) return M.pullN-1; return i+(D-a[i])/(a[i+1]-a[i]); },
  update(dt){ S.t+=dt; const s=S; 
    if(s.mode==='idle'){ const c=(s.t-1.6)%3.6, p=s.t<1.6?0:ss(0,.42,c)*(1-ss(.55,1.35,c))+.55*ss(1.25,1.6,c)*(1-ss(1.7,2.5,c)); s.D+=(1.35*p-s.D)*(1-Math.exp(-dt/.05)); s.want=s.D; }
    else if(s.mode==='drag'){ let w=Math.max(clamp(P.moved/perUnit()*.92,0,14),s.keep||0); s.still=Math.abs(w-(s.want||0))<.004?(s.still||0)+dt:0; s.want=w; if(s.still>.1) w=M.pullD[Math.round(this.idx(w))];   /* 手停住时落在整帧上，不留重影 */
      s.D+=(w-s.D)*(1-Math.exp(-dt/.07)); if(s.D>12.6) this.go(); }
    else if(s.mode==='auto'){ s.v+=(Math.min(5+s.t2*7,13)-s.v)*(1-Math.exp(-dt/.18)); s.t2+=dt; const n=Math.min(s.D+s.v*dt,M.pullD[M.pullN-1]); if(s.reel.has(Math.min(M.pullN-1,Math.ceil(this.idx(n))))) s.D=n; if(s.D>=M.pullD[M.pullN-1]-1e-3){ s.mode='run'; s.k=s.n=M.pullN-1; Sound.fx('pop'); } }
    else if(s.mode==='run'){ const E=M.pull.length-1, n=Math.min(E,s.k+dt*60); let j=Math.floor(n+.02); while(j>s.n&&!s.reel.has(j)) j--; if(j>s.n) s.n=j; if(n-s.n<5) s.k=n;   // 线甩出去：一秒 60 张。手机来不及解的那张就跳过，时间照走；落后太多才等一下
      if(s.n>=E){ s.rest=(s.rest||0)+dt; if(s.rest>.22&&Open.ready()) go(Open); } }
    s.i=s.mode==='run'?s.n:this.idx(s.D); s.reel.want(Math.floor(s.mode==='run'?s.k:s.i),s.mode==='idle'?5:s.mode==='run'||s.D>13?14:9,s.mode==='drag'?4:1); if(s.mode!=='idle') Open.warm(); Sound.pull(s.mode==='idle'?0:Math.min(1,Math.abs(s.D-(s.pD||0))/dt/14+(s.mode==='run'&&s.k<M.pull.length-16?.8:0))); s.pD=s.D; },
  go(){ if(S.mode==='auto'||S.mode==='run') return; S.mode='auto'; S.t2=0; S.v=S.D>2?5:2; hush('opening'); },
  down(){ if(S.mode==='idle'){ S.mode='drag'; S.keep=S.D; } },
  up(){ if(S.mode==='drag') this.go(); },
  draw(){ G.cam=wideCam('bow'); G.begin(); G.draw('parcel'); const i=Math.floor(S.i), f=S.mode==='run'?0:S.i-i; let a=S.reel.tex(i); if(!a){ const n=S.reel.near(i); a=n==null?null:S.reel.tex(n); } if(!a) return; const b=f>.002?S.reel.tex(Math.min(i+1,M.pull.length-1),i):null; S.reel.draw(a,b||a,b?f:0); S.last=a; }
};
const OT=M.open.map(n=>+n.slice(-3)-1);              // 主干每张图是第几帧（一秒 30 帧）。布几乎不动时隔三帧才有一张
const Open={ // 布打开
  at(t){ let i=0; while(i<OT.length-1&&OT[i+1]<=t) i++; return i; },
  warm(){ if(!this.r||this.r.dead) this.r=new Film(M.open,M.half); this.r.base(); this.r.want(6); },
  ready(){ this.warm(); return this.r.bad||this.r.can(3); },
  enter(prev){ const old=prev&&prev.reel, last=prev&&prev.last; S={t:0,reel:this.r,old,last,k:0,e:.0167}; Sound.fx('cloth'); },
  update(dt){ const s=S, m=OT.length-1, r=s.reel; if(!r.base()) s.t=0; let st=dt*30; const q=Math.round(st*4)/4; if(q>0&&Math.abs(q-st)<.04) st=q;   // 屏幕一秒刷 60、120 次时每次正好走半张、四分之一张，差的那一点点不攒着
    s.e+=(dt-s.e)*.15; if(s.e>.0225) r.lite=1;                                    // 手机画得慢，就不用中间那些张了
    const n=Math.min(s.t+st,OT[m]), i=this.at(n); if(r.can(i===m||OT[i+1]-OT[i]<2?i:i+1)) s.t=n; else if(r.bad) s.t=OT[m]; else r.lite=1;   // 有一张坏了就直接过渡到布完全打开
    const j=this.at(s.t); if(!r.bad) r.to(j,s.t-OT[j]); r.want(7); if(s.t>4&&s.old){ s.old.end(); s.old=null; drop('parcel'); } if(r.calm()) later(['opened',...Push.list]); if(s.t>=OT[m]){ s.r=(s.r||0)+dt; if(s.r>.2&&need('opened')) go(Push); } },
  draw(){ G.cam=wideCam('bow'); G.begin(); const s=S, i=this.at(s.t), gap=(OT[i+1]||0)-OT[i], f=gap>0?(s.t-OT[i])/gap:0; if(s.old&&s.t<3){ G.draw('parcel'); s.old.draw(s.last,s.last,0); } 
    s.end=M.open[0]; s.reel.draw(s.old&&s.t<3?clamp((s.t+1)/3,0,1):1,s.reel.i===i?f:0); }
};
const Push={ // 推近到织针
  list:['linen_a','linen_b','strip_00b','hitch','strand_l','tip_l','tip_r','shade_l','shade_r','strand_h','strip_01','strip_02','mask_01','mask_02','full_0','full_1'],
  warm(){ return need(...this.list); },
  enter(prev){ S={t:0,in:0,old:prev&&prev.reel,end:prev&&prev.end,go:false}; },
  update(dt){ if(!S.go&&this.warm()) S.go=true; S.t=S.go?S.t+dt:Math.min(S.t+dt,.15); S.in=Math.min(1,S.in+dt/.5); if(S.in>=1&&S.t>.6&&S.old){ S.old.end(); S.old=null; } if(S.t>2.75) go(Knit); },   // 从片子的最后一帧淡到高清图：按时间走，手机再慢也不会没淡完就断掉
  draw(){ const k=ease5(clamp((S.t-.15)/2.5,0,1)), a=wideCam('bow'), b=closeCam(0); G.cam=lerpCam(a,b,k); G.light=lightMix(NOL,CLOSE,k); G.begin(); if(S.end&&S.old&&S.in<1) G.draw(S.end); G.draw('opened',{a:S.end&&S.old?ss(0,1,S.in):1}); const q=1-ss(13.5,21,G.cam.w); if(q>0) drawClose(q); }
};
/* 换成近景高清图：先把线和线圈叠上去，再在它们底下换布和针，这样中途不会发灰 */
function drawClose(q){ const top=ss(0,.35,q), under=ss(.30,1,q), y0=-1.6, y1=2.42; if(under>0){ for(const n of ['linen_a','linen_b']){ G.draw(n,{a:under,clip:[4.2,y1-.45,15.8,99],f:[0,0,.45,0]}); G.draw(n,{a:under,clip:[4.2,-99,15.8,y0+.3],f:[0,0,0,.3]}); } G.draw('strip_00b',{a:under,f:[.5,.5,.3,.45]}); const z=ss(.7,1,q); if(z>0) G.draw('strip_00b',{a:z}); }   // 最后和织毛线的第一帧完全一样，接过去看不出来
  drawHang(G,{a:top,sh:under,tug:0}); G.draw('hitch',{sprite:1,a:top}); }

const PXROW=()=>clamp(H*.098,66,104);               // 滑多少像素织一行
const Knit={
  enter(){ S={pos:T0,t:T0,v:0,mode:'free',dir:0,gate:null,card:null,at:0,stay:0,turn:0,lit:0,lay:0,sm:0,idle:0,hint:0,sway:0,kick:0,tapTo:null,row:0,px:10,hist:[]}; P.x0=P.x; P.y0=P.y; G.light=CLOSE.slice();   // 手指可能从拉线开始就一直没抬
    drop('opened'); $('shade').style.opacity=0; },
  update(dt){ const s=S; s.time=(s.time||0)+dt; s.idle+=dt; if(P.down) s.idle=0;
    // 手松开后：先滑一小段，再停到最近的整行
    if(s.mode==='free'&&!P.down){ if(s.tapTo!=null){ s.pos=Math.min(s.pos+dt*2.6,s.tapTo); if(s.pos>=s.tapTo) s.tapTo=null; }
      else if(Math.abs(s.v)>.9){ s.pos+=s.v*dt; s.v*=Math.exp(-dt/.34); }
      else { s.v=0; let to; if(s.pos<0) to=s.pos>-.42?1:T0; else to=s.pos-Math.floor(s.pos)>(s.last<0?.62:.34)?Math.ceil(s.pos):Math.floor(s.pos); if(s.pos>=0&&s.pos<1&&to===0) to=s.last<0?T0:1; const d=to-s.pos; s.pos+=Math.sign(d)*Math.min(Math.abs(d),dt*Math.max(.5,Math.abs(d)*6)); } }
    const g=s.gate=this.next(s.t); if(g!=null&&s.pos>g){ s.pos=g; s.v=Math.min(0,s.v); }
    s.pos=clamp(clamp(s.pos,s.t-3.2,s.t+3.2),T0,40);
    // 画面跟着手走，但不快过眼睛，也不快过素材；快到有话的那一行时放慢
    const vmax=(g!=null&&s.t>g-1.1&&s.t<g)?2.1:(s.rest>0?1.5:9); s.rest=Math.max(0,(s.rest||0)-dt); let n=s.t+clamp((s.pos-s.t)*(1-Math.exp(-dt/.075)),-vmax*dt,vmax*dt); if(Math.abs(s.pos-n)<.002) n=s.pos;
    if(!this.stock(n)){ n=s.t; s.pos+=(s.t-s.pos)*.15; } const sp=(n-s.t)/Math.max(dt,.001); s.t=n; s.sp=(s.sp||0)+(sp-(s.sp||0))*(1-Math.exp(-dt/.08));
    const kick=s.kick*(1-Math.exp(-dt/.1)); s.kick-=kick; s.sway=clamp(s.sway+kick,-1,1); if(Math.abs(s.kick)<1e-4) s.kick=0;   // 翻一组字，线跟着轻轻晃一下：慢慢荡起来，不是一下跳过去
    s.sway+=(clamp(s.sp*.12,-1,1)-s.sway)*(1-Math.exp(-dt/.18)); s.sm+=(ss(.7,2.4,Math.abs(s.sp))-s.sm)*(1-Math.exp(-dt/.12)); if(s.sm<.001) s.sm=0;
    const row=Math.floor(s.t+1e-4); if(row!==s.row){ if(row>s.row) Sound.row(row,s.sp); s.row=row; } Sound.knit(Math.min(1,Math.abs(s.sp)/6),s.t);
    // 有话的那一行：停稳了字就弹出来。离开时等字淡完日期才换，免得“第一次约会”落在别的日子上
    const at=this.near(s.t); s.stay=at&&at===s.at&&(seen.has(at)||s.t>=at-.015)?s.stay+dt:0; s.at=at;
    if(s.card){ s.card.t+=real; if(s.card.j!==at) this.hide(); } else if(s.stay>(seen.has(at)?.4:.15)&&fontsIn) this.show(at,0,0);
    s.lit=clamp(s.lit+(s.card?dt/.9:-dt/.46),0,1); showDate(!s.card&&s.lit>.06?s.from:s.t<=.02?0:clamp(Math.ceil(s.t-.45),1,40)); words.date.classList.toggle('on',s.t>.02);
    s.lay+=((s.card&&at%2?1:0)-s.lay)*(1-Math.exp(-dt/(s.card?.32:.2))); if(s.lay<.001) s.lay=0;
    // 还没动手，或者停太久：线往下轻轻一坠
    const wait=s.t<=T0+.001?1.0:s.card?5+.22*s.card.len:7; if(s.idle>wait){ const c=(s.idle-wait)%3.0; s.hint=ss(0,.5,c)*(1-ss(.62,1.5,c)); } else s.hint*=Math.exp(-dt/.15);
    const st=knitState(Math.max(0,s.t)); const px=s.t>0&&st.f>0&&st.f<1?10+clamp((st.x-10)/6,-1,1)*.55:10; s.px+=(px-s.px)*(1-Math.exp(-dt/.35));
    if(s.t>1&&Math.abs(s.sp)<.2&&s.idle>.4&&!busy.size) for(let i=0;i<FULLN;i++) if(!G.tex['full_'+i]){ need('full_'+i); break; }
    if(s.t>=39.999&&need('base_day','full_0','full_1','full_2','full_3','full_4','full_5')) go(Reveal); else if(s.t>28) need('base_day','full_0','full_1','full_2','full_3','full_4','full_5'); },
  stock(t){ const j=clamp(Math.floor(t),0,39); let ok=need('linen_a','linen_b','tip_l','tip_r','shade_l','shade_r','strand_h'); for(let k=j;k<=j+1;k++) if(k>=1&&!need(S2(k),MK(k))) ok=false; if(t<0&&!need('strip_00b','hitch','strand_l')) ok=false; if(t<1&&!need('strip_00b')) ok=false; for(let k=j+2;k<=Math.min(40,j+5);k++) need(S2(k),MK(k)); for(let k=j-1;k>=Math.max(1,j-2);k--) need(S2(k),MK(k));
    for(const n in G.tex) if(/^(strip|mask)_\d\d$/.test(n)){ const k=+n.slice(-2); if(k<j-5||k>j+8) drop(n); } if(t>3) drop('hitch','strand_l');
    const yn=K.ny(Math.max(0,t)), lo=yn-10*asp*.62-1.5, hi=yn+1; for(let i=0;i<FULLN;i++){ const r=G.rects['full_'+i]; if(!r) continue; if(r[1]<hi+3&&r[3]>lo){ const g=need('full_'+i); if(!g&&r[1]<hi) ok=false; } } return ok; },
  /* 下一个要停的行；看完的就不再停 */
  next(t){ for(const j of stops) if(j>=t-.02&&!seen.has(j)) return j; return null; },
  /* 正好在哪一行的字上 */
  near(t){ const j=Math.round(t); return DAYS.has(j)&&t>j-.1&&t<j+.12?j:0; },
  /* 停在还没看完的那一行 */
  held(){ return S.gate!=null&&S.t>S.gate-.1&&!S.free; },
  show(j,i,d){ const s=S, l=DAYS.get(j), k=flip(s.card&&s.card.k,l[i],d), n=[...String(l[i]===ROW6?TEXT.row6:l[i]).replace(/\s/g,'')].length; s.card={j,i,k,n:l.length,len:n,t:0,lock:d?.8:Math.min(2.6,1+.1*n),tap:d?.5:1.2}; s.idle=0; },   // lock：刚出来的这一小会儿不接着翻，免得一阵快滑把字滑过去了
  hide(){ const s=S; if(s.lit>.25) s.rest=.55; hush(s.card.k); s.from=s.card.j; s.card=null; s.turn=0; },
  /* d=1 下一组，-1 上一组。返回 false：已经到头了 */
  turn(d){ const s=S, c=s.card, i=c.i+d; if(i>=0&&i<c.n){ this.show(c.j,i,d); s.kick+=d*.9; return true; } if(d>0) seen.add(c.j); return false; },
  /* 点一下：有字就换下一组，看完了返回 false 接着织。重看时字刚出来就点，也当作接着织 */
  tap(){ const s=S, c=s.card; if(!c) return this.held(); if(!seen.has(c.j)){ if(c.t<c.tap) return true; } else if(c.t<.9) return false; return this.turn(1); },
  down(){ const s=S; s.v=0; s.tapTo=null; s.hist=[]; s.turn=0; s.used=s.free=false; },
  move(dx,dy,e){ const s=S; if(!s.ax){ if(Math.hypot(P.x-P.x0,P.y-P.y0)<6) return; s.ax=Math.abs(P.x-P.x0)>Math.abs(P.y-P.y0)*1.3?'x':'y'; }
    const d=s.ax==='x'?dx:dy; if(!s.dir&&Math.abs(d)>.5) s.dir=Math.sign(d); if(!s.dir) return; const r=d*s.dir/PXROW(), c=s.card; s.hist.push([now(),r]); if(s.hist.length>12) s.hist.shift();
    if(this.held()){ s.sway=clamp(s.sway+r*.5,-1,1); if(!c){ if(r>0){ s.pos=s.gate; return; } }   // 停着的时候滑动是翻页：往下滑下一组，往回滑上一组；在第一组往回滑就是拆线。滑一下只翻一组，手指一直不抬、拖得很长才会接着翻
      else { if(c.t<(s.used?.9:r>0?c.lock:.35)){ s.turn=0; return; } s.turn+=r; if(Math.abs(s.turn)<(s.used?2.4:.42)) return; const q=Math.sign(s.turn); s.turn=0; if(this.turn(q)){ s.used=true; return; } if(q<0&&s.used) return; s.free=true; } }
    s.pos=clamp(s.pos+r,T0,40); if(Math.abs(r)>.004) s.last=Math.sign(r); if(s.t<=T0+.01&&s.pos<=T0) { s.dir=0; } },
  up(tap){ const s=S, c=s.card, held=this.held(), used=s.used; s.ax=null; s.turn=0; s.used=s.free=false; if(tap){ if(this.tap()) return; s.last=1; s.tapTo=Math.min(40,s.pos<0?1:Math.floor(s.pos+.02)+1); return; }
    const t=now(); let v=0; const h=(s.hist||[]).filter(a=>t-a[0]<.11); if(h.length>1){ const span=Math.max(.03,t-h[0][0]); v=h.reduce((a,b)=>a+b[1],0)/span; }
    if(held||used){ if(held&&s.pos>s.gate-.1) s.pos=s.gate; s.v=0; if(!held||used||!c||Math.abs(v)<1.6||c.t<(v>0?c.lock:.35)||this.turn(Math.sign(v))) return; }   // 轻轻一甩也算翻页
    s.v=clamp(v,-13,13); },
  wheel(d){ const s=S, c=s.card, t=now(), gap=t-(s.wt||0); s.wt=t; s.idle=0; s.tapTo=null; s.dir=s.dir||1; s.last=Math.sign(d); s.v=0; s.free=false;
    if(gap>.16){ s.wa=0; s.wu=false; } if(this.held()||s.wu){ if(!c&&d>0||s.wu||c&&c.t<(d>0?Math.min(1.2,c.lock):.35)) return; if(c&&(d>0||c.i>0)){ s.wa+=d; if(Math.abs(s.wa)<60) return; s.wu=true; if(this.turn(Math.sign(s.wa))) return; } }   // 滚轮滚一下换一组，停一停再滚才换下一组
    s.pos=clamp(s.pos+d/150,T0,40); },
  step(n){ const s=S, c=s.card; s.idle=0; s.free=false; if(n>0?this.tap():c&&c.i>0&&this.held()&&(c.t<.35||this.turn(-1))) return; s.last=Math.sign(n); s.v=0; if(n>0) s.tapTo=Math.min(40,s.pos<0?1:Math.floor(s.pos+.02)+1); else { s.tapTo=null; s.pos=Math.max(T0,Math.ceil(s.pos-.02)-1); } },
  draw(){ const s=S, tug=s.hint; if(s.t>0){ const k=s.pic=[s.t,s.px,s.sway,tug,s.lay*(1-keep),s.sm].map(v=>v.toFixed(4)).join()+cv.width+'x'+cv.height+','+G.res+','+G.n, q=k+','+Math.floor(clock/2); if(q===s.drawn) return; s.drawn=q; }   // 停着看字时画面没变就不重画，省电
    G.cam=closeCam(Math.max(0,s.t),s.px); G.cam.y+=tug*.05; G.begin(); drawKnit(G,s.t,{sway:s.sway+(s.t>0?tug*.9:0),tug:s.t<=0?tug:0,time:s.time||0,lay:s.lay,keep,sm:s.sm}); }
};
/* 三个时间点：拉远、停住看 YA / RA、一针针填满 */
const Reveal={
  back:[.55,4.35], fill:[6.2,9.2],
  enter(prev){ S={t:0,px:prev.px,said:0}; words.date.classList.remove('on'); showDate(0); for(const k of ['row6','note0','note1']) hush(k); need('tree','night'); Sound.reveal(); },
  update(dt){ const p=S.t; S.t+=dt; if(S.t>this.fill[0]&&!need('tree')) S.t=Math.min(S.t,this.fill[0]); if(p<this.fill[0]&&S.t>=this.fill[0]) Sound.fill(); if(S.t>this.back[1]) { drop('linen_a','linen_b','tip_l','tip_r','shade_l','shade_r','strand_h'); for(let k=30;k<=40;k++) drop(S2(k),MK(k)); }
    if(S.t>this.fill[1]+.35&&!S.said){ S.said=1; say('surprise'); $('shade').style.opacity=1; } if(S.t>this.fill[1]+7.2) this.next(); },
  up(){ if(S.t>this.fill[1]+4.4) this.next(); },
  next(){ if(need('night')) go(Night); },
  draw(){ const k=ease5((S.t-this.back[0])/(this.back[1]-this.back[0])), a=closeCam(40,S.px), b=wideCam('knit'); G.cam=lerpCam(a,b,k); G.light=lightMix(CLOSE,NOL,k); G.begin(); const w=G.cam.w, a0=ss(0,.45,S.t); if(a0<1) drawKnit(G,40,{});   // 先从“刚织完”的画面淡到整片织片，镜头还没动
    else { G.draw('base_day'); const q=1-ss(11,15,w); if(q>0){ G.draw('linen_a',{a:q}); G.draw('linen_b',{a:q}); } } drawPiece(a0*(1-ss(20,26,w))); treeFill((S.t-this.fill[0])/(this.fill[1]-this.fill[0])); }
};
const drawPiece=a=>{ if(a>0) drawFull(G,{f:[.3,.3,.4,.5],top:.5,a}); };   // 近景用的高清织片。镜头还在快速后退时就让位给按全景尺寸渲染的那张；停稳了再换，会先糊一下再清楚
function treeFill(p){ if(p<=0) return; G.warp=[K.W0,K.W1,99,0]; if(p>=1.15) G.draw('tree',{}); else G.draw('tree',{g:[4.42,.72,p*32,1]}); }
const Night={
  enter(){ S={t:0,n:0}; hush('surprise'); Sound.night(); },
  update(dt){ S.t+=dt; const at=[3.6,6.6,10.0]; const ps=words.ending.querySelectorAll('.p'); for(let i=0;i<ps.length;i++) if(S.t>(at[i]!=null?at[i]:10+3*(i-2))) ps[i].classList.add('on'); const end=ps.length>3?10+3*(ps.length-3):10; if(S.t>end+4.5&&!S.bye) $('again').classList.add('on'); for(let i=0;i<FULLN;i++) drop('full_'+i); if(S.t>6.2) drop('base_day','tree'); if(S.t>40&&!S.still){ S.still=true; setTimeout(()=>{ if(scene===Night&&S.still) awake(false); },30000); } },
  draw(){ G.cam=wideCam('knit'); G.cam.w*=1-.012*ss(0,30,S.t); G.light=NOL.slice(); G.begin(); if(S.t<6.2){ G.draw('base_day'); treeFill(2); } const p=clamp(S.t/5.6,0,1); G.draw('night',{a:1,n:p<1?[11,16,p*p*(3-2*p),.0032]:[0,0,0,0]}); }
};

function go(n){ const prev=S; if(scene&&scene.leave) scene.leave(); scene=n; n.enter(prev); document.documentElement.dataset.scene=Object.keys(ALL).find(k=>ALL[k]===n); }
const ALL={Bow,Open,Push,Knit,Reveal,Night};

/* 看的时候不让手机自己熄屏；结尾放完半分钟后再放开 */
let wl=null, wlOn=false; async function awake(on){ wlOn=on; try{ if(on){ if(wl||!navigator.wakeLock||document.hidden) return; wl=1; const l=await navigator.wakeLock.request('screen'); wl=l; l.addEventListener('release',()=>{ if(wl===l) wl=null; }); if(!wlOn) l.release(); } else if(wl&&wl.release) wl.release(); }catch(e){ wl=null; } }
const touched=()=>{ Sound.start(); awake(true); };

/* ───────── 手势 ───────── */
function onDown(x,y){ touched(); P.down=true; P.x=P.x0=x; P.y=P.y0=y; P.t0=now(); P.moved=0; stage.classList.add('held'); if(scene&&scene.down) scene.down(); }
function onMove(x,y){ if(!P.down) return; const dx=x-P.x, dy=y-P.y; P.x=x; P.y=y; P.moved=Math.max(P.moved*.0+Math.hypot(x-P.x0,y-P.y0),0); if(scene&&scene.move) scene.move(dx,dy); }
function onUp(){ touched(); if(!P.down) return; P.down=false; stage.classList.remove('held'); const tap=Math.hypot(P.x-P.x0,P.y-P.y0)<9&&now()-P.t0<.45; if(scene&&scene.up) scene.up(tap); }
function bind(){
  const loc=e=>[e.clientX,e.clientY]; let id=null;
  if(self.PointerEvent){ stage.addEventListener('pointerdown',e=>{ if(id!=null||e.button>0) return; id=e.pointerId; try{ stage.setPointerCapture(id); }catch(_){} onDown(...loc(e)); }); stage.addEventListener('pointermove',e=>{ if(e.pointerId===id) onMove(...loc(e)); }); for(const n of ['pointerup','pointercancel','lostpointercapture']) stage.addEventListener(n,e=>{ if(e.pointerId===id){ id=null; onUp(); } }); }
  else { stage.addEventListener('touchstart',e=>{ const t=e.changedTouches[0]; onDown(t.clientX,t.clientY); }); stage.addEventListener('touchmove',e=>{ const t=e.changedTouches[0]; onMove(t.clientX,t.clientY); }); for(const n of ['touchend','touchcancel']) stage.addEventListener(n,onUp); }
  document.addEventListener('touchmove',e=>e.preventDefault(),{passive:false}); document.addEventListener('gesturestart',e=>e.preventDefault()); document.addEventListener('contextmenu',e=>e.preventDefault());
  addEventListener('wheel',e=>{ e.preventDefault(); touched(); const d=clamp(e.deltaY*(e.deltaMode?30:1),-140,140); if(scene===Bow) Bow.go(); else if(scene&&scene.wheel) scene.wheel(d); },{passive:false});
  addEventListener('keydown',e=>{ const k=e.key; if([' ','Enter','ArrowDown','ArrowUp','PageDown','PageUp'].includes(k)){ e.preventDefault(); touched(); const f=k==='ArrowUp'||k==='PageUp'?-1:1; if(scene===Bow) Bow.go(); else if(scene===Knit) Knit.step(f); else if(scene&&scene.up) scene.up(true); } });
  for(const b of [$('mute'),$('again')]) for(const n of ['pointerdown','touchstart']) b.addEventListener(n,e=>e.stopPropagation());
  $('mute').addEventListener('click',()=>{ touched(); $('mute').classList.toggle('off',Sound.toggle()); });
  $('again').addEventListener('click',again);
  addEventListener('resize',size); addEventListener('orientationchange',()=>setTimeout(size,250));
  document.addEventListener('visibilitychange',()=>{ Sound.away(document.hidden); if(!document.hidden){ wake(); if(wlOn) awake(true); } }); addEventListener('pageshow',wake);
}
/* 从头再来一遍 */
async function again(){ if(S.bye) return; S.bye=1; S.still=false; $('again').classList.remove('on'); $('dark').style.opacity=1; Sound.again(); await sleep(1500); for(const p of words.ending.querySelectorAll('.p')) p.classList.remove('on'); $('shade').style.opacity=0; for(const n of Object.keys(G.tex)) G.free(n); Open.r=null; await first(); }
async function first(){ go(Bow); while(!(G.tex.parcel&&S.reel.has(0))) await sleep(20); await sleep(60); $('dark').style.opacity=0; Promise.all([sleep(700),inFont(TEXT.opening)||Promise.race([allFont,sleep(5000)])]).then(()=>{ if(scene===Bow&&S.mode!=='auto'&&S.mode!=='run') say('opening'); }); $('mute').classList.add('on'); }

let last=0;
/* 手机跟不上的时候（连着四十帧里有三分之一以上慢于每秒四十来张），快速移动中的画面少画一些像素，一停下来就恢复原样。
   少画了也没变快（比如省电模式本来就只刷新一半），就恢复，不再动。跟得上的手机从头到尾都是原画质 */
const Pace={ v:1, n:0, slow:0, sum:0, from:0, off:false,
  fast(){ return scene===Knit?Math.abs(S.sp||0)>.35:scene===Reveal?S.t>.8&&S.t<3.7:scene===Push?S.t>.4&&S.t<2.3:false; },
  tick(dt){ const f=!this.off&&!G.noLow&&this.fast(); G.res=f?this.v:1; if(!f){ this.n=this.slow=this.sum=0; return; } this.n++; this.sum+=Math.min(dt,.1); if(dt>.024) this.slow++; if(this.n<40) return; const a=this.sum/this.n, bad=this.slow>13; this.n=this.slow=this.sum=0;
    if(bad&&this.v>.65){ if(this.v===1) this.from=a; this.v=this.v>.9?.8:.64; } else if(bad&&a>this.from*.88){ this.v=1; this.off=true; } } };
let real=0;                                          // 这一帧真正过了多久：字出来多久才能翻页按它算，手机再卡，看完点一下也不会不理人
function frame(ms){ requestAnimationFrame(frame); const raw=(ms-last)/1000, dt=clamp(raw,.001,.05); real=clamp(raw,.001,1); last=ms; if(!scene||lost) return; clock+=dt; if(scene===Night&&S.still) return; const t=DBG&&performance.now(); pump(); scene.update(dt); Pace.tick(raw); scene.draw(); G.end(); if(DBG) DBG(dt,performance.now()-t); }
let DBG=null;

let allFont=Promise.resolve();
async function fonts(){ setDays(); if(!self.FontFace){ KRE=/($^)/; fontsIn=true; return; } const add=async(n,r,fam='ZQ')=>{ const f=new FontFace(fam,(await bytes(M.font[n])).slice().buffer,r?{unicodeRange:r}:{}); await f.load(); document.fonts.add(f); };
  try{ await add('zq0',M.font.zq0.u); fitAll(); }catch(e){ console.warn('font',e); } const km=add('km',null,'KM').catch(e=>{ console.warn('font',e); KRE=/($^)/; });   // 颜文字字形万一没装上，就按原文的字符显示
  allFont=add('zq1',M.font.zq1.u).then(fitAll).catch(e=>console.warn('font',e)); Promise.all([km,allFont]).then(newEmoji).catch(e=>console.warn('emoji',e)).then(()=>{ setDays(pages); fontsIn=true; }).catch(e=>{ console.warn('days',e); setDays(); fontsIn=true; }); }
/* 较新的表情旧系统里没有：画一下看有没有颜色，没有就换成内嵌的图，不留方框 */
async function newEmoji(){ const c=document.createElement('canvas'); c.width=c.height=32; const g=c.getContext('2d',{willReadFrequently:true}); for(const p in M.emo||{}){ let n=0; if(g){ g.clearRect(0,0,32,32); g.font='22px '+EMOFONT; g.textBaseline='middle'; g.fillText(p,2,17); const d=g.getImageData(0,0,32,32).data; for(let i=0;i<d.length;i+=4) if(d[i+3]>60&&Math.max(d[i],d[i+1],d[i+2])-Math.min(d[i],d[i+1],d[i+2])>40) n++; } if(n<30||location.hash.includes('noemoji')) PIC[p]=URL.createObjectURL(new Blob([await bytes(M.emo[p])],{type:'image/webp'})); } }
/* 小字库里有没有这句话的全部用字。改过的文案可能要用到大字库，那就等它到了再显示，免得先出现别的字体 */
const inFont=t=>{ const r=M.font.zq0.u.split(',').map(x=>x.slice(2).split('-').map(h=>parseInt(h,16))); return [...String(t).replace(EMO,'').replace(/\s/g,'')].every(c=>{ const n=c.codePointAt(0); return r.some(q=>n>=q[0]&&n<=(q[1]||q[0])); }); };

if(location.hash.includes("debug")) self.YARA={closeCam,wideCam,Pace,Sound,get scene(){return document.documentElement.dataset.scene},get S(){return S},get G(){return G},go:n=>go(ALL[n]),ALL,need,set dbg(f){DBG=f},M,fitAll,setWords,size,pack,words,DAYS,seen,setDays,pages,plainText,PIC,get keep(){return keep},get stops(){return stops},get ready(){return fontsIn},skipText(){ for(const j of stops) seen.add(j); }};
async function start(){
  setWords(); await fonts();
  try{ G=new GL(cv); }catch(e){ size(); return Plain.start({M,bytes,say,hush,words,flip,days:async()=>{ while(!fontsIn) await sleep(30); return stops.map(j=>[j,DAYS.get(j)]); },cam:wideCam,date:j=>{ showDate(j); words.date.classList.toggle('on',j>0); }}); }
  G.rects={}; for(const n in M.img) G.rects[n]=M.img[n].r;
  cv.addEventListener('webglcontextlost',e=>{ e.preventDefault(); lost=true; }); cv.addEventListener('webglcontextrestored',()=>{ G.tex={}; G.init(); lost=false; wake(); for(const r of [S.reel,S.old,Open.r]) if(r) r.reset(); need(...({Bow:['parcel'],Open:['opened'],Push:['opened'],Knit:[],Reveal:['base_day','tree','night'],Night:['night','base_day','tree']}[Object.keys(ALL).find(k=>ALL[k]===scene)]||[])); if(scene===Reveal) for(let i=0;i<FULLN;i++) need('full_'+i); });
  size(); bind(); requestAnimationFrame(frame); if(location.hash.includes('skip')){ go(Knit); $('dark').style.opacity=0; } else await first(); Sound.prepare(bytes,M.snd); pack('pull').then(()=>pack('open')).then(()=>pack('half')).then(()=>pack('knit')).then(()=>pack('end'));
}
start();
})();
