/* 一行行长出来：画面只由进度 t 决定（t=5.4 表示第 5 行已完成、第 6 行织了四成），所以快滑、回滑、停在半路都不会错 */
const K={C:.72,RN:.4,ny:j=>(j-1)*.72+1.235,yb:j=>(j-1)*.72,W0:3.10234957,W1:3.57752971};
const clamp=(x,a,b)=>x<a?a:x>b?b:x, mix=(a,b,t)=>a+(b-a)*t, ss=(a,b,x)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)};
/* 织这一行时针尖走到哪一列；单数行从左到右，双数行从右到左。屏幕外的部分走得快些 */
function front(f){ const p=[[0,-1.2],[.10,4.2],[.90,15.8],[1,23.2]]; for(let i=1;i<4;i++) if(f<=p[i][0]){ const [a,x]=p[i-1],[b,y]=p[i]; return mix(x,y,(f-a)/(b-a)); } return 23.2; }
function knitState(t){ const j=Math.min(39,Math.floor(t+1e-6)), f=clamp(t-j,0,1), dir=(j+1)%2?1:-1, xr=front(f); const x=dir>0?xr:22-xr;
  const c=Math.floor(x), q=x-c, step=c+ss(.18,.82,q); return {j,f,dir,x,cut:dir>0?step:step,q}; }
function catmull(p,n){ const o=[],m=p.length; for(let i=0;i<m-1;i++){ const a=p[Math.max(0,i-1)],b=p[i],c=p[i+1],d=p[Math.min(m-1,i+2)]; for(let k=0;k<n;k++){ const t=k/n,t2=t*t,t3=t2*t; o.push([0,1].map(q=>.5*(2*b[q]+(c[q]-a[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*t2+(3*b[q]-a[q]-3*c[q]+d[q])*t3))); } } o.push(p[m-1].slice(0,2)); return o; }
const S2=n=>'strip_'+String(n).padStart(2,'0');
/* sway：线的惯性摆动量；tug：开头线头往下垂动的量 */
function drawKnit(G,t,{sway=0,tug=0,time=0,strand=1}={}){
  const s=knitState(t), {j,f,dir}=s, y0=K.yb(j), y1=K.yb(j+1), cut=s.cut, A=S2(j), B=S2(j+1), moving=f>0&&f<1;
  G.draw('linen_a'); G.draw('linen_b');
  if(j>0||f>0) G.draw('full',{clip:[-99,-99,99,(moving||f===1?y1:y0)-.88],f:[0,0,.35,0]});
  const m=moving?[cut,dir,.06,0]:null;
  // 还没织到的那一侧：第 j 行仍在针上
  if(f<1){ G.warp=[K.W0,K.W1,K.ny(j)-1.4,0]; G.draw(A,{f:[0,0,.2,.45],m:m?[cut,-dir,.06,1]:null}); }
  // 已经织过的一侧：第 j+1 行挂在针上
  if(f>0){ G.warp=[K.W0,K.W1,K.ny(j+1)-1.4,0]; G.draw(B,{f:[0,0,.2,.45],m}); }
  if(t<1.2) drawTail(G,t,tug,time);
  if(moving) needles(G,s,sway,strand); else if(strand&&j%2&&f===0) yarn(G,22.8,K.ny(j),1,sway,strand);
  return s;
}
/* 两根针尖：一根带着新的一行，一根退出旧的一行 */
function needles(G,s,sway,strand){
  const {j,dir,q}=s, yB=K.ny(j+1), yA=K.ny(j), x=mix(s.x,s.cut,.65), w=Math.sin(q*Math.PI*2), dip=Math.sin(q*Math.PI);
  const tr=G.tex.tip_r, tl=G.tex.tip_l; if(!tr||!tl) return;
  const cy=14.915; // 小图里针的中心高度
  // 旧针：尖端朝着已经织完的一侧
  const ax=x-dir*1.55, a=dir>0?'tip_l':'tip_r';
  G.draw(a,{sprite:1,at:[ax-11,yA-cy],clip:dir>0?[-99,-99,s.cut+.04,99]:[s.cut-.04,-99,99,99],f:dir>0?[0,.08,0,0]:[.08,0,0,0],rot:[x+dir*.6,yA,dir*.012*w]});
  yarn(G,x,yB,dir,sway,strand);
  const bx=x+dir*(2.05+.12*w), b=dir>0?'tip_r':'tip_l';
  G.draw(b,{sprite:1,at:[bx-11,yB-cy],clip:dir>0?[s.cut-.06,-99,99,99]:[-99,-99,s.cut+.06,99],f:dir>0?[.1,0,0,0]:[0,.1,0,0],rot:[x-dir*.4,yB,-dir*(.03*dip+.012)]});
}
/* 工作线：从左边过来，搭到针尖上 */
function yarn(G,x,yB,dir,sway,a){
  const w=clamp(sway,-1,1), h=.10*Math.sin(x*.9); let p;
  if(dir>0) p=[[-2,yB+1.25],[x*.30,yB+1.55+h],[x*.62,yB+1.85+w*.25],[x-1.35,yB+2.05+w*.3],[x-.25,yB+1.75+w*.2],[x+.46,yB+1.02],[x+.50,yB+.35],[x+.34,yB-.05]];
  else p=[[-2,yB+.95],[x*.35,yB+1.30+h],[x*.68,yB+1.62+w*.25],[x-1.5,yB+1.62+w*.25],[x-.75,yB+1.12+w*.1],[x-.42,yB+.42],[x-.30,yB-.05]];
  p=catmull(p,14); let L=0; for(let i=1;i<p.length;i++) L+=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);
  G.ribbon('strand_h',p,{wa:.62,wb:.95,c:.66,s0:4-L,repeat:1,a});
}
/* 开头：针上搭着的线头，轻轻往下垂动 */
function drawTail(G,t,tug,time){
  const base=[[10.02,.62],[10.02,.2],[10.02,-.35],[9.98,-1.15],[9.84,-2.1],[9.96,-3.3],[10.20,-4.5],[10.12,-5.7],[9.93,-6.7],[9.98,-7.55]];
  const p=base.map(([x,y])=>{ const k=ss(-.2,-7.5,y); return [x+Math.sin(time*1.1+y*.55)*.07*k,y-tug*k*(.55+.45*k)]; });
  const fr=front(clamp(t,0,1)), gone=t>0?ss(9,11.2,fr):0;
  const c=catmull(p,10), top=c.findIndex(q=>q[1]<.05); 
  G.ribbon('strand_v',c.slice(top),{vertical:1,wa:.95,wb:.95,c:1.42,s0:.66,ds:8.17/(8.17+tug*.9),a:1});
}
