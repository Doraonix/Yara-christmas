/* 文字怎么排：颜文字换成内嵌的整块字形，表情交给手机自带的彩色字体；写长了在词语之间折行，超过三行分到下一组 */
let EMO; try{ EMO=new RegExp('(\\p{Extended_Pictographic}(?:\\uFE0F|\\u200D\\p{Extended_Pictographic}\\uFE0F?|[\\u{1F3FB}-\\u{1F3FF}])*)','gu'); }catch(e){ EMO=/([\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}](?:\uFE0F|\u200D[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}]\uFE0F?)*)/gu; }   // 第二种写法给旧内核用
const KAO=MANIFEST.kao||{}; let KRE=(()=>{ const k=Object.keys(KAO).sort((a,b)=>b.length-a.length).map(s=>s.replace(/[.*+?^${}()|[\]\\/]/g,'\\$&')); return new RegExp(k.length?'('+k.join('|')+')':'($^)'); })();
const EMOFONT='"Noto Color Emoji","Apple Color Emoji","Segoe UI Emoji","Samsung Color Emoji","HarmonyOS Emoji","Twemoji Mozilla",sans-serif';
const PIC={};                                          // 手机里没有的新表情 → 内嵌的图片
function lines(el,text){ el.textContent=''; String(text).split('\n').forEach((s,i)=>{ const l=document.createElement('span'); l.className='l'; l.style.transitionDelay=i*.32+'s'; if(/^[（「『《“]/.test(s)) l.style.marginLeft='-.46em';   // 开括号左边那半格空白伸到外面，左边才齐
  s.split(KRE).forEach((t,k)=>{ if(!t) return; if(k%2){ const e=document.createElement('span'); e.className='k'; e.textContent=KAO[t]; e.dataset.t=t; e.setAttribute('role','img'); e.setAttribute('aria-label',t); l.append(e); return; }
    t.split(EMO).forEach((p,q)=>{ if(!p) return; if(q%2){ const e=document.createElement('span'); e.className='e'; if(PIC[p]){ const m=new Image(); m.src=PIC[p]; m.alt=p; e.append(m); } else e.textContent=p; l.append(e); } else l.append(p); }); }); el.append(l); }); }
/* 网页上显示的原文：检查用 */
const plainText=el=>{ let s=''; for(const n of el.childNodes) s+=n.nodeType===3?n.data:n.dataset&&n.dataset.t||n.alt||plainText(n); return s; };

const LINE=13.92;                                      // 一行多宽（字号的倍数）：412 宽的屏幕上 348 ÷ 25，别的屏幕按比例缩放，所以断行在哪都一样
/* 不能从中间断开的小块：颜文字、表情、英文数字、词语。收尾的标点跟着前一块，开括号跟着后一块 */
function tokens(s){ const out=[], add=(x,glue)=>{ const p=out[out.length-1]; if(p!=null&&(glue||/^[\s，。！？、；：～…）」』》”’】〉·,.!?;:)\]}]/.test(x)||/[（「『《“‘【〈(\[{]$/.test(p))) out[out.length-1]+=x; else out.push(x); };
  let seg=null; try{ seg=new Intl.Segmenter('zh',{granularity:'word'}); }catch(e){}
  s.split(KRE).forEach((t,k)=>{ if(!t) return; if(k%2) return add(t); t.split(EMO).forEach((p,q)=>{ if(!p) return; if(q%2) return add(p,1); for(const x of seg?[...seg.segment(p)].map(a=>a.segment):p.match(/[A-Za-z0-9\u00c0-\u024f'’-]+|[\s\S]/gu)||[]) add(x); }); }); return out; }
/* 太长的行折成几行，尽量一样长 */
function wrap(s,wide,max){ const T=tokens(s), run=lim=>{ const o=['']; for(const t of T){ const n=o[o.length-1]+t; if(o[o.length-1]&&wide(n)>lim) o.push(t.replace(/^\s+/,'')); else o[o.length-1]=n; } return o; }; let best=run(max), lo=wide(s)/best.length*.8, hi=max; if(best.length>12) return best;
  for(let i=0;i<7;i++){ const m=(lo+hi)/2, r=run(m); if(r.length===best.length&&Math.max(...r.map(wide))<=max){ best=r; hi=m; } else lo=m; } return best; }
const STOP=/[，。！？；～…）」』”’]\s*$/;
/* 一行放不下：先在标点处断开，短的并在一行；单独一小句还是放不下，才在词语之间折 */
function fold(s,wide){ const C=[], L=[]; for(const t of tokens(s)) if(!C.length||STOP.test(C[C.length-1])) C.push(t); else C[C.length-1]+=t;
  for(const c of C){ const p=L[L.length-1]; if(p&&p.whole&&wide(p.s+c)<=LINE) p.s+=c; else if(wide(c)<=LINE) L.push({s:c,whole:1}); else for(const x of wrap(c,wide,LINE)) L.push({s:x}); } return L.map(x=>x.s); }
/* 三行一组；要拆的话尽量拆在标点后面 */
function chunk(L){ const o=[]; for(let i=0,n;i<L.length;i+=n){ n=Math.min(3,L.length-i); if(L.length-i>3&&!STOP.test(L[i+2])) n=STOP.test(L[i+1])?2:STOP.test(L[i])?1:3; o.push(L.slice(i,i+n).join('\n')); } return o; }
/* 一天的几组话：每行放得下就原样；放不下就折行，超过三行就拆成几组 */
function pages(list){ const box=document.createElement('div'); box.className='w'; box.style.cssText='visibility:hidden;left:0;right:auto;top:0;font-size:100px;white-space:pre'; document.getElementById('stage').append(box);
  const wide=s=>{ lines(box,s); let m=0; for(const l of box.children){ const r=document.createRange(); r.selectNodeContents(l); m=Math.max(m,r.getBoundingClientRect().width/100); } return m-(/[，。！？、；：～）]\s*$/.test(s)?.5:0)-.075; };
  try{ const all=[...new Set(list.join('\n').split('\n'))], W=new Map(); lines(box,all.join('\n')); [...box.children].forEach((l,i)=>{ const r=document.createRange(); r.selectNodeContents(l); W.set(all[i],r.getBoundingClientRect().width/100-(/[，。！？、；：～）]\s*$/.test(all[i])?.5:0)-.075); });
    const out=[]; for(const g of list){ const L=[]; for(const s of g.split('\n')) L.push(...(W.get(s)<=LINE?[s]:fold(s,wide))); out.push(...chunk(L)); } return out; }
  finally{ box.remove(); } }
