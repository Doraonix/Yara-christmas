/* 一行行长出来：画面只由进度 t 决定（t=5.4 表示第 5 行已完成、第 6 行织了四成），所以快滑、回滑、停在半路都不会错。
   t 从 -0.6 开始：-0.6 → 0 这一小段是把线沿着针带到左端，准备起第一行。 */
const T0=-.6;
const K={C:.72,RN:.4,ny:j=>(j-1)*.72+1.235,yb:j=>(j-1)*.72,W0:3.10234957,W1:3.57752971};
/* 针在画面里真正的高度：相机从下方略微仰着看，越靠上的行越往下收一点（第 40 行差 0.23 针）。单独叠上去的针尖和线要用这个高度才对得上织片 */
const PY=j=>{ const y=K.ny(j)-6.3; return 6.3+118*(118*y+1.2)/(13936.4+6*y); };
const clamp=(x,a,b)=>x<a?a:x>b?b:x, mix=(a,b,t)=>a+(b-a)*t, ss=(a,b,x)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)}, ease5=x=>{x=clamp(x,0,1);return x*x*x*(x*(6*x-15)+10)};
/* 越往上离灯越近、越白。针尖和线是单独的小图，跟着所在的行微调（数值量自第 8、20、32 行的渲染图） */
const tone=j=>[1+.0011*(j-23),1+.0021*(j-25),1+.0030*(j-26)];
/* 织这一行时针尖走到哪一列；单数行从左到右，双数行从右到左。屏幕外的部分走得快些 */
function front(f){ const p=[[0,-1.2],[.10,4.2],[.90,15.8],[1,23.2]]; for(let i=1;i<4;i++) if(f<=p[i][0]){ const [a,x]=p[i-1],[b,y]=p[i]; return mix(x,y,(f-a)/(b-a)); } return 23.2; }
function knitState(t){ const j=clamp(Math.floor(t+1e-6),0,39), f=clamp(t-j,0,1), dir=(j+1)%2?1:-1, xr=front(f); const x=dir>0?xr:22-xr;
  const c=Math.floor(x), q=x-c, step=c+ss(.36,.64,q); return {j,f,dir,x,cut:step,q}; }
function catmull(p,n){ const o=[],m=p.length; for(let i=0;i<m-1;i++){ const a=p[Math.max(0,i-1)],b=p[i],c=p[i+1],d=p[Math.min(m-1,i+2)]; for(let k=0;k<n;k++){ const t=k/n,t2=t*t,t3=t2*t; o.push([0,1].map(q=>.5*(2*b[q]+(c[q]-a[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*t2+(3*b[q]-a[q]-3*c[q]+d[q])*t3))); } } o.push(p[m-1].slice(0,2)); return o; }
const S2=n=>'strip_'+String(n).padStart(2,'0'), MK=n=>'mask_'+String(n).padStart(2,'0');
const FULLN=6;
function drawFull(G,o={}){ let ok=true; const R=[]; for(let i=0;i<FULLN;i++) R.push(G.rects['full_'+i]);
  for(let i=0;i<FULLN;i++){ const r=R[i]; if(!r) continue; let y0=i&&R[i-1]?(r[1]+R[i-1][3])/2:r[1], y1=i<FULLN-1&&R[i+1]?(r[3]+R[i+1][1])/2:r[3]; const c=o.clip||[-99,-99,99,99]; const q=[Math.max(c[0],r[0]),Math.max(c[1],y0),Math.min(c[2],r[2]),Math.min(c[3],y1)]; if(q[1]>=q[3]) continue;
    const f=o.f?[o.f[0],o.f[1],0,c[3]<y1-.4?o.f[3]:0]:[0,0,0,0]; if(i===0&&o.f) f[2]=o.f[2]; if(i===FULLN-1&&o.top) f[3]=o.top; if(!G.draw('full_'+i,{...o,clip:q,f})) ok=false; } return ok; }
/* 拆下来的线垂着的位置，和开场渲染用的是同一个公式（render/sim_path.py） */
const hangX=Y=>{ const e=.5-Y; return 10.04+.40*Math.sin(.40*e)*ss(.5,6,e)*Math.exp(-Math.max(e,0)/30); };
/* 垂线：tug 是往下拽的量；dx 是整根往左带的量 */
function drawHang(G,{tug=0,dx=0,lag=0,time=0,a=1,sh=a,low=-25}={}){
  const p=[]; for(let y=.12;y>low-1;y-=.55){ const e=.5-y, k=ss(0,5,e); const slack=1-.62*clamp(tug,0,1); p.push([10.04+(hangX(y)-10.04)*slack+dx*mix(1,1-lag,ss(0,9,e))+Math.sin(time*.9+y*.4)*.035*k*(1-clamp(tug,0,1)),y]); }
  if(sh>0) G.shadow(p,.26,{a:.76*sh,ea:.5});
  G.ribbon('strand_l',p,{vertical:1,wa:.75,wb:.75,c:1.2,s0:.5-.45*clamp(tug,0,1),a});
}
function drawStart(G,t,o){ // 线搭在裸针上；往下滑时先把它带到左端
  const u=clamp((t-T0)/-T0,0,1), dx=-7.4*ease5(u*.98+.02*u), lag=.55*Math.sin(Math.PI*u);
  G.draw('strip_00b'); drawHang(G,{...o,dx,lag}); G.draw('hitch',{sprite:1,at:[dx,-.05*(o.tug||0)]});
}
/* sway：线的惯性摆动量；tug：开头线往下轻轻一坠的量 */
/* lay：停下来看字时，线往下松了多少（0 到 1），给第三行字让出地方；keep 是松到底时还留多少高度（1 就是不用让） */
function drawKnit(G,t,o={}){
  const {sway=0,strand=1}=o, lay=(o.lay||0)*(1-(o.keep==null?1:o.keep)), ly=lay>0?PY(Math.round(t)):0; G.draw('linen_a'); G.draw('linen_b');
  if(t<0){ drawStart(G,t,o); return knitState(0); }
  const s=knitState(t), {j,f,dir}=s, y0=K.yb(j), y1=K.yb(j+1), cut=s.cut, A=j?S2(j):'strip_00b', B=S2(j+1), moving=f>0&&f<1;
  if(j>1) drawFull(G,{clip:[-99,-99,99,(moving||f===1?y1:y0)-.88],f:[0,0,.35,0]});
  const m=moving?[cut,dir,.07,0]:null;
  // 还没织到的那一侧：第 j 行仍在针上
  if(f<1){ G.warp=[K.W0,K.W1,K.ny(j)-1.4,0]; G.draw(A,{f:[0,0,.2,.45],m:m?[cut,-dir,.07,1]:null}); }
  // 已经织过的一侧：第 j+1 行挂在针上
  if(f>0){ G.warp=[K.W0,K.W1,K.ny(j+1)-1.4,0]; G.draw(B,{f:[0,0,.2,.45],m}); }
  if(moving) needles(G,s,sway,strand,lay,ly); else if(strand&&((j%2&&f===0))) yarn(G,22.8,PY(j),1,sway,strand,tone(j),lay,ly);
  return s;
}
/* 两根针尖：一根带着新的一行，一根退出旧的一行。针几乎贴着织片，所以影子又近又软 */
function needles(G,s,sway,strand,lay,ly){
  const {j,dir,q}=s, yB=PY(j+1), yA=PY(j), cut=s.cut, x=mix(s.x,cut,.5), w=Math.sin(q*Math.PI*2), dip=Math.sin(q*Math.PI), b0=tone(j), b1=tone(j+1);
  // 针穿在线圈里：朝左的针尖右边是第一个线圈，朝右的针尖左边是最后一个线圈；针尖伸到那个线圈正后方才淡出，线圈用遮罩挡在前面
  const tip=(nm,at,rot,b,r)=>{ const L=nm==='l', sh=G.tex['shade_'+nm], mk=MK(r), on=!!G.tex[mk], c=(L?Math.ceil(cut-.64):Math.floor(cut-.64))+.64, e=on?(L?c+.17:c-.17):(L?cut+.40:cut-.10), w=on?.34:.12;
    const o={sprite:1,at,rot,clip:L?[-99,-99,e,99]:[e,-99,99,99],f:L?[0,w,0,0]:[w,0,0,0],k:on?{tex:mk,cut,side:L?-1:1}:null};
    if(sh) G.draw('shade_'+nm,{...o,a:.62,k:o.k&&{...o.k,soft:1}}); G.draw('tip_'+nm,{...o,c:b,shade:L?null:[c+.22,c+.80,.46]}); };
  const cy=PY(20); // 小图是在第 20 行渲染的
  const ax=x-dir*1.55, bx=x+dir*(2.05+.12*w);
  tip(dir>0?'l':'r',[ax-11,yA-cy],[x+dir*.6,yA,dir*.012*w],b0,j);
  yarn(G,x,yB,dir,sway,strand,b1,lay,ly);
  tip(dir>0?'r':'l',[bx-11,yB-cy],[x-dir*.4,yB,-dir*(.03*dip+.012)],b1,j+1);
}
const LAY=1.1;                                         // 线最低松到针上方这么高，正好在线圈顶上，不压着它们
/* 工作线：从左边过来，搭到针尖上 */
function yarn(G,x,yB,dir,sway,a,b,lay=0,ly=0){
  const w=clamp(sway,-1,1), h=.10*Math.sin(x*.9); let p;
  if(dir>0) p=[[-2,yB+1.25],[x*.30,yB+1.55+h],[x*.62,yB+1.85+w*.25],[x-1.35,yB+2.05+w*.3],[x-.25,yB+1.75+w*.2],[x+.46,yB+1.02],[x+.50,yB+.35],[x+.34,yB-.05]];
  else p=[[-2,yB+.95],[x*.35,yB+1.30+h],[x*.68,yB+1.62+w*.25],[x-1.5,yB+1.62+w*.25],[x-.75,yB+1.12+w*.1],[x-.42,yB+.42],[x-.30,yB-.05]];
  if(lay>0) for(const q of p) q[1]=mix(q[1],ly+LAY,lay*ss(0,2.6,x-.6-q[0]));
  p=catmull(p,14); let L=0; for(let i=1;i<p.length;i++) L+=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);
  G.shadow(p,dir>0?u=>.25+.30*ss(.80,1,u)*(L>4?1:0):u=>.25-.10*ss(.80,1,u),{a:.76*a,eb:dir>0?.55:.95});   // 从右往左织时，线尾旁边就是刚挂上的线圈，影子收短，不压到它上面
  G.ribbon('strand_h',p,{wa:.62,wb:.62,c:.85,s0:4-L,repeat:1,a,color:b});
}
