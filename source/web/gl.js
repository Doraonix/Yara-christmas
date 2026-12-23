/* 画面合成：所有图都用同一套画面坐标（X 向右、Y 向上，1 = 一针宽），由同一台相机渲染，按坐标摆放即可对齐 */
const HEAD=`#version 300 es
precision highp float; precision highp sampler2D;`;
const VS=HEAD+`
layout(location=0) in vec2 a; uniform vec4 uCam; uniform vec4 uR; uniform vec4 uX; out vec2 vP; out vec2 vS; out vec2 vQ;
void main(){ vec2 p=mix(uR.xy,uR.zw,a); vP=p; vec2 q=p;
  q=vec2(uX.x+(q.x-uX.x)*cos(uX.w)-(q.y-uX.y)*sin(uX.w), uX.y+(q.x-uX.x)*sin(uX.w)+(q.y-uX.y)*cos(uX.w));
  vQ=q; vec2 c=(q-uCam.xy)*uCam.zw; vS=c*.5+.5; gl_Position=vec4(c,0.,1.); }`;
/* 统一的光：越靠下越暗一点，结尾时整体收暗。最后加极轻的抖动（正负半级），暗处就看不出断层和压缩的小方块 */
const LIGHT=`
uniform vec4 uL; uniform vec4 uL2; in vec2 vS;
float h12(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float lum(){ float v=1.-uL.x*smoothstep(uL.y,-.05,vS.y); if(uL.z>0.) v*=1.-uL.z*smoothstep(uL.w,1.05,vS.y); if(uL2.z>0.){ vec2 d=(vS-uL2.xy)*vec2(1.,1.25); v*=mix(1.,exp(-dot(d,d)*uL2.w),uL2.z); } return v; }
vec3 lit(vec3 c){ return c*lum(); }
float dith(){ return (fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5)/255.; }`;
/* 大面积的布、织片、全景：用不到遮罩和分界线，单独用一个精简的画法，手机画一帧更省 */
const VS_PLAIN=HEAD+`
layout(location=0) in vec2 a; uniform vec4 uCam; uniform vec4 uR,uUV; out vec2 vP; out vec2 vS; out vec2 vT;
void main(){ vec2 p=mix(uR.xy,uR.zw,a); vP=p; vT=(p-uUV.xy)/(uUV.zw-uUV.xy); vT.y=1.-vT.y; vec2 c=(p-uCam.xy)*uCam.zw; vS=c*.5+.5; gl_Position=vec4(c,0.,1.); }`;
const FS_PLAIN=HEAD+LIGHT+`
in vec2 vP; in vec2 vT; out vec4 o; uniform sampler2D uT; uniform vec4 uR,uF,uC; uniform float uB,uOp;
void main(){
  float a=uC.a;
  if(uF.x>0.) a*=smoothstep(uR.x,uR.x+uF.x,vP.x);
  if(uF.y>0.) a*=1.-smoothstep(uR.z-uF.y,uR.z,vP.x);
  if(uF.z>0.) a*=smoothstep(uR.y,uR.y+uF.z,vP.y);
  if(uF.w>0.) a*=1.-smoothstep(uR.w-uF.w,uR.w,vP.y);
  vec4 c=texture(uT,vT,uB); o=vec4(lit(c.rgb*uC.rgb)+dith()*uOp,c.a)*a;
}`;
const FS_TEX=HEAD+LIGHT+`
in vec2 vP; in vec2 vQ; out vec4 o; uniform sampler2D uT,uK; uniform vec4 uKR,uKM; uniform vec4 uR,uUV,uF,uM; uniform vec4 uC; uniform vec4 uW,uN,uG,uS; uniform float uB,uOp;
/* 线圈落在针上的影子：离线圈中心多远处结束，越靠针的下沿越远（数值量自织片的渲染图） */
float loopS(float c){ float v=max((uS.y-vQ.y)/.4+.5,0.), e=c+.415+.23*v*v; return 1.-smoothstep(e-.08,e+.09,vQ.x); }
/* 手织的轻微歪斜：分界线沿着这一列针脚的真实位置走 */
float warp(vec2 p){ return .10*sin(p.y*.21+uW.x)+.06*sin(p.y*.47+uW.y+p.x*.13); }
void main(){
  vec2 uv=(vP-uUV.xy)/(uUV.zw-uUV.xy); uv.y=1.-uv.y;
  float a=uC.a;
  if(uF.x>0.) a*=smoothstep(uR.x,uR.x+uF.x,vP.x);
  if(uF.y>0.) a*=1.-smoothstep(uR.z-uF.y,uR.z,vP.x);
  if(uF.z>0.) a*=smoothstep(uR.y,uR.y+uF.z,vP.y);
  if(uF.w>0.) a*=1.-smoothstep(uR.w-uF.w,uR.w,vP.y);
  if(uM.y!=0.){ float x=vP.x-warp(vP)*(1.-clamp((vP.y-uW.z)/1.,0.,1.)); float m=smoothstep(-uM.z,uM.z,(uM.x-x)*uM.y); a*=uM.w>.5?step(.0005,m):m; }
  if(uN.w>0.){ vec2 d=vP-uN.xy; a*=smoothstep(0.,1.,uN.z*(1.+.75)-.75*exp(-dot(d,d)*uN.w)); }          // 从四周往中间变
  if(uKM.w>1.5){ vec2 k=(vQ-uKR.xy)/(uKR.zw-uKR.xy); float b=k.x>0.&&k.x<1.&&k.y>0.&&k.y<1.?texture(uK,vec2(k.x,1.-k.y)).r:0.; a*=mix(b,1.,uKM.y*(1.-smoothstep(.34,.40,abs(vQ.y-uKM.x)))); }   // 只画线圈本身；band=1 时针身上那一段整块都画，绒毛和影子才是原样
  else if(uKM.w>0.){ vec2 k=(vQ-uKR.xy)/(uKR.zw-uKR.xy); if(k.x>0.&&k.x<1.&&k.y>-.3&&k.y<1.3){ float m=smoothstep(.05,.20,(uKM.x-vQ.x)*uKM.y), b=smoothstep(.30,.80,texture(uK,vec2(k.x,1.-clamp(k.y,.02,.98))).r); a*=1.-b*m; } }   // 被线圈挡住的地方
  float gl=0.;
  if(uG.w>0.){ float x=vP.x-warp(vP), v=abs(2.*fract(x)-1.); float yy=vP.y+4.46e-4*(vP.y-6.3)*(vP.y-6.3); vec2 q=vec2(x,(yy-uG.x-.32*v)/uG.y); vec2 id=floor(q); float r=h12(id*7.31+2.7); float k=clamp((uG.z-id.y*uG.w-r*uG.w*1.6-(q.y-id.y)*1.5)/.7,0.,1.); a*=k*k*(3.-2.*k); gl=k*(1.-k)*.5; }   // 一针一针填上，前沿顺着针脚的 V 形往上走
  if(a<=.002) discard;
  vec4 c=texture(uT,uv,uB); c.rgb*=uC.rgb*(1.+gl); if(uS.z>0.) c.rgb*=mix(vec3(1.),vec3(.40,.33,.20),max(loopS(uS.x)*uS.z,loopS(uS.x+1.)*uS.w));
  if(uOp<0.){ o=vec4(pow(uC.rgb,vec3(c.a*a)),1.); return; }   // 影子：按颜色压暗底下的东西。用乘方，两块影子交界处正好接成一整块
  o=vec4(lit(c.rgb)+dith()*uOp,c.a)*a;
}`;
/* 抽线的画面：毛线只占一小部分，所以每一帧拆成 64 像素的小块存。这里把相邻两帧用到的小块一次画完，按比例混成一层 */
const VS_TILE=HEAD+`
layout(location=0) in vec4 a; layout(location=1) in vec4 b; uniform vec4 uCam; out vec2 vS; out vec2 vA; out vec2 vB; flat out vec2 vE;
void main(){ vA=a.zw; vB=b.xy; vE=b.zw; vec2 c=(a.xy-uCam.xy)*uCam.zw; vS=c*.5+.5; gl_Position=vec4(c,0.,1.); }`;
const FS_TILE=HEAD+LIGHT+`
in vec2 vA; in vec2 vB; flat in vec2 vE; out vec4 o; uniform sampler2D uT,uT2; uniform vec2 uK;
void main(){ vec4 c=texture(uT,vA)*(uK.x*vE.x)+texture(uT2,vB)*(uK.y*vE.y); o=vec4(lit(c.rgb),c.a); }`;
/* 毛线带：沿曲线铺一段真实渲染的毛线（自带绒毛和影子） */
const VS_RIB=HEAD+`
layout(location=0) in vec4 a; uniform vec4 uCam; out vec2 vT; out vec2 vS; out vec2 vP;
void main(){ vT=a.zw; vP=a.xy; vec2 c=(a.xy-uCam.xy)*uCam.zw; vS=c*.5+.5; gl_Position=vec4(c,0.,1.); }`;
const FS_RIB=HEAD+LIGHT+`
in vec2 vT; in vec2 vP; out vec4 o; uniform sampler2D uT; uniform vec4 uC; uniform vec4 uE;
void main(){ vec4 c=texture(uT,vT); float a=uC.a; if(uE.y>0.) a*=smoothstep(uE.x,uE.x+uE.y,vT.x); if(uE.w>0.) a*=1.-smoothstep(uE.z-uE.w,uE.z,vT.x);
  o=vec4(lit(c.rgb*uC.rgb),c.a)*a; }`;
class GL{
  constructor(cv){
    const g=this.g=cv.getContext('webgl2',{alpha:false,antialias:false,depth:false,stencil:false,premultipliedAlpha:true,preserveDrawingBuffer:false,powerPreference:'high-performance'});
    if(!g) throw new Error('no-webgl2'); this.cv=cv; this.tex={}; this.cam={x:10,y:0,w:10}; this.light=[0,.5,0,.8,.5,.5,0,1]; this.warp=[0,0,-99,0]; this.n=0; this.init();
  }
  init(){ const g=this.g;
    this.max=g.getParameter(g.MAX_TEXTURE_SIZE); this.fb=null; this.n++;   // n：贴图每变一次加一，画面没变就不用重画
    this.pt=this.prog(VS,FS_TEX); this.pl=this.prog(VS_PLAIN,FS_PLAIN); this.pr=this.prog(VS_RIB,FS_RIB); this.pp=this.prog(VS_TILE,FS_TILE);
    this.q=g.createVertexArray(); g.bindVertexArray(this.q); const b=g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER,b); g.bufferData(g.ARRAY_BUFFER,new Float32Array([0,0,1,0,0,1,1,1]),g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0,2,g.FLOAT,false,0,0);
    this.rv=g.createVertexArray(); g.bindVertexArray(this.rv); this.rb=g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER,this.rb); g.bufferData(g.ARRAY_BUFFER,4*4*2*400,g.DYNAMIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0,4,g.FLOAT,false,0,0);
    this.tv=g.createVertexArray(); g.bindVertexArray(this.tv); this.tb=g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER,this.tb); this.tn=0; for(const k of [0,1]){ g.enableVertexAttribArray(k); g.vertexAttribPointer(k,4,g.FLOAT,false,32,k*16); }
    this.soft(); g.enable(g.BLEND); g.blendFunc(g.ONE,g.ONE_MINUS_SRC_ALPHA); g.disable(g.DEPTH_TEST); g.pixelStorei(g.UNPACK_ALIGNMENT,1); this.warm(); }
  /* 把后面才用到的画法先各画一小块：有的手机第一次遇到一种混合方式要现编译，留到织毛线时就会顿一下。画完马上会被第一屏盖住 */
  warm(){ this.cam={x:0,y:0,w:40}; this.light=[0,0,0,1,0,0,0,1]; this.begin(); this.tex.__w={...this.shadowTex,rect:[0,0,1,1]}; this.draw('__w',{a:.5}); this.draw('__w',{a:.5,m:[.5,1,.07,0]}); this.draw('__w',{mul:[.5,.5,.5],a:.5}); this.ribbon('__w',[[0,0],[.5,0],[1,0]],{wa:.3,wb:.3,c:.5,flat:1}); delete this.tex.__w; }
  prog(v,f){ const g=this.g,p=g.createProgram(); for(const [t,s] of [[g.VERTEX_SHADER,v],[g.FRAGMENT_SHADER,f]]){ const h=g.createShader(t); g.shaderSource(h,s); g.compileShader(h); if(!g.getShaderParameter(h,g.COMPILE_STATUS)&&!g.isContextLost()) throw new Error(g.getShaderInfoLog(h)); g.attachShader(p,h); }
    g.linkProgram(p); if(!g.getProgramParameter(p,g.LINK_STATUS)&&!g.isContextLost()) throw new Error(g.getProgramInfoLog(p)); const u={}; const n=g.getProgramParameter(p,g.ACTIVE_UNIFORMS)||0; for(let i=0;i<n;i++){ const a=g.getActiveUniform(p,i); u[a.name]=g.getUniformLocation(p,a.name); } return {p,u}; }
  /* 软影子的横截面 */
  soft(){ const g=this.g,n=64,d=new Uint8Array(n*4); for(let i=0;i<n;i++){ const x=Math.abs((i+.5)/n*2-1), k=x<.52?1:Math.max(0,1-(x-.52)/.48); d[i*4+3]=Math.round(255*k*k*(3-2*k)); } const t=g.createTexture(); g.bindTexture(g.TEXTURE_2D,t); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false); g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,1,n,0,g.RGBA,g.UNSIGNED_BYTE,d); for(const [k,v] of [[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE],[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR]]) g.texParameteri(g.TEXTURE_2D,k,v); this.shadowTex={t,rect:[0,0,1,1],w:1,h:n}; }
  /* 线的影子：lift 是线离底下多高，灯在左上方，所以影子总往右下偏；ea/eb 是两头淡出的长度 */
  shadow(pts,lift,o={}){ const q=pts.map((p,i)=>{ const h=typeof lift==='function'?lift(i/(pts.length-1),p):lift; return [p[0]+.95*h,p[1]-h]; }); let L=0; for(let i=1;i<q.length;i++) L+=Math.hypot(q[i][0]-q[i-1][0],q[i][1]-q[i-1][1]); const w=o.w||.46; this.tex.__soft=this.shadowTex; this.ribbon('__soft',q,{wa:w,wb:w,c:.5,flat:1,a:o.a==null?.7:o.a,e:[0,o.ea||0,L,o.eb||0]}); delete this.tex.__soft; }
  /* rect = 这张图在画面坐标里的位置 [x0,y0,x1,y1] */
  upload(name,img,rect,{mip=false,alpha=false}={}){ const g=this.g; let t=this.tex[name]; if(!t) t=this.tex[name]={t:g.createTexture()}; t.rect=rect; t.w=img.width; t.h=img.height; t.mip=mip; t.mf=0; this.n++;
    g.bindTexture(g.TEXTURE_2D,t.t); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,!(self.ImageBitmap&&img instanceof ImageBitmap)&&alpha); const t0=this.prof&&performance.now(); g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,g.RGBA,g.UNSIGNED_BYTE,img); if(this.prof) this.prof.push([name,img.width*img.height/1e6,performance.now()-t0]);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
    if(mip){ g.generateMipmap(g.TEXTURE_2D); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR); } else g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR); return t; }
  /* 大小固定、反复使用的贴图：连续画面一张接一张地填进去，不用每张都重新分配显存（那会顿一下） */
  room(name,w,h,{mip=false}={}){ let t=this.tex[name]; if(t&&t.fix===w+'x'+h+mip) return t; if(t) this.free(name); const g=this.g; t=this.tex[name]={t:g.createTexture(),rect:[0,0,1,1],w,h,mip,st:1,fix:w+'x'+h+mip}; g.bindTexture(g.TEXTURE_2D,t.t); g.texStorage2D(g.TEXTURE_2D,mip?Math.floor(Math.log2(Math.max(w,h)))+1:1,g.RGBA8,w,h);
    for(const k of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,mip?g.LINEAR_MIPMAP_LINEAR:g.LINEAR); this.n++; return t; }
  /* 从第 y 行起填 n 行，返回填到哪了 */
  fill(t,img,y=0,n=1e9,alpha=false){ const g=this.g,w=img.width,h=img.height; n=Math.min(n,h-y); const t0=this.prof&&performance.now(); g.bindTexture(g.TEXTURE_2D,t.t); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,!(self.ImageBitmap&&img instanceof ImageBitmap)&&alpha);
    if(y===0&&n===h||this.sOK===false){ g.texSubImage2D(g.TEXTURE_2D,0,0,0,g.RGBA,g.UNSIGNED_BYTE,img); n=h-y; }
    else { const first=this.sOK===undefined; if(first) g.getError(); g.pixelStorei(g.UNPACK_SKIP_ROWS,y); g.texSubImage2D(g.TEXTURE_2D,0,0,y,w,n,g.RGBA,g.UNSIGNED_BYTE,img); g.pixelStorei(g.UNPACK_SKIP_ROWS,0); if(first&&!(this.sOK=g.getError()===g.NO_ERROR)) return this.fill(t,img,0,1e9,alpha); }   // 有的浏览器不支持只传一条，就整张传
    if(this.prof) this.prof.push(['fill',w*n/1e6,performance.now()-t0]); if(t.mip&&y+n>=h) this.small(t); this.n++; return y+n; }
  /* 分片上传：先开好整张贴图，再一条一条填 */
  slices(img,{mip=false}={}){ const g=this.g,w=img.width,h=img.height,t=g.createTexture(); g.bindTexture(g.TEXTURE_2D,t); g.texStorage2D(g.TEXTURE_2D,mip?Math.floor(Math.log2(Math.max(w,h)))+1:1,g.RGBA8,w,h); for(const k of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D,k,g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,mip?g.LINEAR_MIPMAP_LINEAR:g.LINEAR);
    return {t, part:(y,n)=>{ n=Math.min(n,h-y); const t0=this.prof&&performance.now(); g.bindTexture(g.TEXTURE_2D,t); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false); const first=this.sOK===undefined; if(first) g.getError(); if(this.sOK!==false){ g.pixelStorei(g.UNPACK_SKIP_ROWS,y); g.texSubImage2D(g.TEXTURE_2D,0,0,y,w,n,g.RGBA,g.UNSIGNED_BYTE,img); g.pixelStorei(g.UNPACK_SKIP_ROWS,0); if(first) this.sOK=g.getError()===g.NO_ERROR; }
        if(this.sOK===false){ g.texSubImage2D(g.TEXTURE_2D,0,0,0,g.RGBA,g.UNSIGNED_BYTE,img); return h; }   // 有的浏览器不支持只传一条，就整张传
        if(this.prof) this.prof.push(['slice',w*n/1e6,performance.now()-t0]); return y+n; },
      finish:(name,rect)=>{ if(mip){ g.bindTexture(g.TEXTURE_2D,t); g.generateMipmap(g.TEXTURE_2D); } if(this.tex[name]) g.deleteTexture(this.tex[name].t); this.tex[name]={t,rect,w,h,mip,st:1}; this.n++; }}; }
  /* 把一张小图里的几块原样拷到大图上：[小图里的 x,y, 大图里的 x,y, 宽,高]，单位是像素 */
  paste(from,to,parts){ const g=this.g,A=this.tex[from],B=this.tex[to]; if(!A||!B) return; if(!this.fb) this.fb=g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER,this.fb); g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,A.t,0); g.bindTexture(g.TEXTURE_2D,B.t); for(const [sx,sy,x,y,w,h] of parts) g.copyTexSubImage2D(g.TEXTURE_2D,0,x,y,sx,sy,w,h); if(B.mip) this.small(B); g.bindFramebuffer(g.FRAMEBUFFER,null); }
  free(name){ const t=this.tex[name]; if(t){ this.g.deleteTexture(t.t); delete this.tex[name]; this.n++; } }
  /* res 小于 1 时先画到小一号的画面上，end() 再放大到屏幕：只在手机跟不上、画面又正在快速移动时用（见 app.js 的 Pace） */
  begin(){ const g=this.g, q=this.res||1; let w=this.cv.width,h=this.cv.height; if(q<1){ w=Math.round(w*q); h=Math.round(h*q); let L=this.low; if(!L||L.w!==w||L.h!==h){ if(L){ g.deleteTexture(L.t); g.deleteFramebuffer(L.f); } L=this.low={w,h,t:g.createTexture(),f:g.createFramebuffer()}; g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D,L.t); g.texStorage2D(g.TEXTURE_2D,1,g.RGBA8,w,h); g.bindFramebuffer(g.FRAMEBUFFER,L.f); g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,L.t,0); if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE){ g.bindFramebuffer(g.FRAMEBUFFER,null); this.res=1; this.noLow=1; return this.begin(); } }
    g.bindFramebuffer(g.FRAMEBUFFER,L.f); this.lo=1; }
    g.viewport(0,0,w,h); g.clearColor(.022,.045,.037,1); g.clear(g.COLOR_BUFFER_BIT); const c=this.cam,a=this.cv.height/this.cv.width; this.u=[c.x,c.y,2/c.w,2/(c.w*a)]; this.vh=c.w*a; this.view=[c.x-c.w/2,c.y-this.vh/2,c.x+c.w/2,c.y+this.vh/2]; }
  end(){ if(!this.lo) return; this.lo=0; const g=this.g,L=this.low; g.bindFramebuffer(g.READ_FRAMEBUFFER,L.f); g.bindFramebuffer(g.DRAW_FRAMEBUFFER,null); g.blitFramebuffer(0,0,L.w,L.h,0,0,this.cv.width,this.cv.height,g.COLOR_BUFFER_BIT,g.LINEAR); g.bindFramebuffer(g.FRAMEBUFFER,null); }
  common(p){ const g=this.g,l=this.light; g.useProgram(p.p); g.uniform4fv(p.u.uCam,this.u); g.uniform4f(p.u.uL,l[0],l[1],l[2],l[3]); g.uniform4f(p.u.uL2,l[4],l[5],l[6],l[7]); }
  /* o.k={tex,cut,side}：这一行线圈的遮罩，线圈挡在前面的地方不画；side=1 表示线圈在 cut 左边。o.k={tex,only:1,y,band}：反过来，只画线圈（y 是针的高度，band=1 时针身那一段整块画） */
  /* 重新生成各级小图；眼下用不到就先记着，等真的要缩小时再做 */
  small(t){ if(t.st&&t.mf===this.g.LINEAR) t.old=1; else this.g.generateMipmap(this.g.TEXTURE_2D); }
  /* 图缩得不多时直接采原图，缩得多了才用备好的小图：分界处两种采法结果一样，看不出切换，手机省一半采样 */
  sharp(t,uv,o){ if(!t.mip||!t.w) return; const g=this.g, s=t.w/(uv[2]-uv[0])*this.cam.w/(this.lo?this.low.w:this.cv.width)*2**(o.bias==null?-.5:o.bias), f=s>1?g.LINEAR_MIPMAP_LINEAR:g.LINEAR; if(t.mf!==f){ t.mf=f; g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,f); if(t.st) g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAX_LEVEL,s>1?1000:0); if(s>1&&t.old){ t.old=0; g.generateMipmap(g.TEXTURE_2D); } } }
  /* o.mul=[r,g,b]：这张图当影子用，把底下的颜色乘上这个数 */
  /* o.shade=[线圈中心, 针的高度, 这个线圈的影子多深, 右边下一个线圈的影子多深] */
  /* 画一张图；o.clip 只画其中一块，o.f 四边羽化 [左,右,下,上]，o.m 按列切换 [x,方向,羽化,实心] ，o.at 平移，o.rot 旋转 [cx,cy,弧度] */
  draw(name,o={}){ const t=this.tex[name]; if(!t) return false; const g=this.g,p=this.pt; let uv=t.rect; if(o.at) uv=[uv[0]+o.at[0],uv[1]+o.at[1],uv[2]+o.at[0],uv[3]+o.at[1]];
    let r=o.clip?[Math.max(uv[0],o.clip[0]),Math.max(uv[1],o.clip[1]),Math.min(uv[2],o.clip[2]),Math.min(uv[3],o.clip[3])]:uv; if(r[0]>=r[2]||r[1]>=r[3]) return true;
    if(!o.rot&&(r[0]>=this.view[2]||r[2]<=this.view[0]||r[1]>=this.view[3]||r[3]<=this.view[1])) return true; const al=o.a==null?1:o.a; if(al<=0) return true;
    if(!(o.k||o.m||o.n||o.g||o.shade||o.mul||o.rot)){ const q=this.pl, c=o.c||[1,1,1]; this.common(q); g.activeTexture(g.TEXTURE0); g.bindVertexArray(this.q); g.bindTexture(g.TEXTURE_2D,t.t); this.sharp(t,uv,o); g.uniform4fv(q.u.uR,r); g.uniform4fv(q.u.uUV,uv); g.uniform4fv(q.u.uF,o.f||[0,0,0,0]); g.uniform4f(q.u.uC,c[0],c[1],c[2],al); g.uniform1f(q.u.uB,o.bias==null?-.5:o.bias); g.uniform1f(q.u.uOp,o.sprite?0:1); g.drawArrays(g.TRIANGLE_STRIP,0,4); return true; }
    const k=o.k&&this.tex[o.k.tex]; g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D,k?k.t:this.shadowTex.t); g.activeTexture(g.TEXTURE0);
    this.common(p); g.uniform1i(p.u.uK,1); if(k){ g.uniform4fv(p.u.uKR,k.rect); if(o.k.only) g.uniform4f(p.u.uKM,o.k.y,o.k.band,0,2); else g.uniform4f(p.u.uKM,o.k.cut,o.k.side,0,1); } else g.uniform4f(p.u.uKM,0,0,1,0);
    g.bindVertexArray(this.q); g.bindTexture(g.TEXTURE_2D,t.t); this.sharp(t,uv,o); g.uniform4fv(p.u.uR,r); g.uniform4fv(p.u.uUV,uv); g.uniform4fv(p.u.uF,o.f||[0,0,0,0]); g.uniform4fv(p.u.uM,o.m||[0,0,0,0]); const c=o.mul||o.c||[1,1,1]; g.uniform4f(p.u.uC,c[0],c[1],c[2],al);
    g.uniform4fv(p.u.uW,this.warp); g.uniform4fv(p.u.uN,o.n||[0,0,0,0]); g.uniform4fv(p.u.uG,o.g||[0,1,0,0]); g.uniform4fv(p.u.uS,o.shade||[0,0,0,0]); g.uniform1f(p.u.uB,o.bias==null?-.5:o.bias); g.uniform1f(p.u.uOp,o.mul?-1:o.sprite?0:1); if(o.mul) g.blendFunc(g.DST_COLOR,g.ZERO); const q=o.rot||[0,0,0]; g.uniform4f(p.u.uX,q[0],q[1],0,q[2]); g.drawArrays(g.TRIANGLE_STRIP,0,4); if(o.mul) g.blendFunc(g.ONE,g.ONE_MINUS_SRC_ALPHA); return true; }
  /* 画两帧抽线画面，b 占 f。帧信息 A、B：g=用到哪些小块（整幅按 64 像素分格，一行行数），s=小图大小，r=整幅的位置 */
  tiles(a,b,A,B,f){ const ta=this.tex[a], tb=this.tex[b]||ta; if(!ta) return false; const g=this.g,p=this.pp,W=1236,H=2676,T=64,ap=2,c=T+2*ap,gw=Math.ceil(W/T),R=A.r,px=(R[2]-R[0])/W, m=new Map(); A.g.forEach((t,i)=>m.set(t,[i,-1])); if(f>0) B.g.forEach((t,i)=>{ const q=m.get(t); if(q) q[1]=i; else m.set(t,[-1,i]); });
    const v=new Float32Array(m.size*48); let o=0; const ca=A.s[0]/c, cb=B.s[0]/c; for(const [t,[i,j]] of m){ const x=t%gw*T, y=Math.floor(t/gw)*T, w=Math.min(T,W-x), h=Math.min(T,H-y), ax=i<0?0:i%ca*c+ap, ay=i<0?0:Math.floor(i/ca)*c+ap, bx=j<0?0:j%cb*c+ap, by=j<0?0:Math.floor(j/cb)*c+ap;
      for(const [u,k] of [[0,0],[1,0],[0,1],[0,1],[1,0],[1,1]]){ v[o]=R[0]+(x+u*w)*px; v[o+1]=R[3]-(y+k*h)*px; v[o+2]=(ax+u*w)/ta.w; v[o+3]=(ay+k*h)/ta.h; v[o+4]=(bx+u*w)/tb.w; v[o+5]=(by+k*h)/tb.h; v[o+6]=i<0?0:1; v[o+7]=j<0?0:1; o+=8; } }
    this.common(p); g.bindVertexArray(this.tv); g.bindBuffer(g.ARRAY_BUFFER,this.tb); if(v.byteLength>this.tn){ this.tn=v.byteLength*2; g.bufferData(g.ARRAY_BUFFER,this.tn,g.DYNAMIC_DRAW); } g.bufferSubData(g.ARRAY_BUFFER,0,v);
    g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D,tb.t); g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D,ta.t); g.uniform1i(p.u.uT,0); g.uniform1i(p.u.uT2,1); g.uniform2f(p.u.uK,1-f,f); g.drawArrays(g.TRIANGLES,0,m.size*6); return true; }
  /* 毛线带：pts=[[x,y]...]，wa/wb 为曲线两侧宽度，s0 为贴图起点（单位：针宽），vertical 表示贴图里的线是竖的 */
  ribbon(name,pts,o){ const t=this.tex[name]; if(!t||pts.length<2) return; const g=this.g,n=pts.length,v=new Float32Array(n*8),R=t.rect,L=o.vertical?R[3]-R[1]:R[2]-R[0],W=o.vertical?R[2]-R[0]:R[3]-R[1]; let s=o.s0||0;
    for(let i=0;i<n;i++){ const a=pts[Math.max(0,i-1)],b=pts[Math.min(n-1,i+1)]; let dx=b[0]-a[0],dy=b[1]-a[1]; const d=Math.hypot(dx,dy)||1; dx/=d; dy/=d; if(i) s+=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1])*(o.ds||1);
      const nx=-dy,ny=dx, A=o.wa,B=o.wb, u=s/L; const k=i*8; // side A = left of travel direction
      v[k]=pts[i][0]+nx*A; v[k+1]=pts[i][1]+ny*A; v[k+4]=pts[i][0]-nx*B; v[k+5]=pts[i][1]-ny*B;
      if(o.flat){ v[k+2]=s; v[k+3]=0; v[k+6]=s; v[k+7]=1; } else if(o.vertical){ v[k+2]=(o.c+A)/W; v[k+3]=u; v[k+6]=(o.c-B)/W; v[k+7]=u; } else { v[k+2]=u; v[k+3]=(o.c-A)/W; v[k+6]=u; v[k+7]=(o.c+B)/W; } }
    const p=this.pr; this.common(p); g.bindVertexArray(this.rv); g.bindBuffer(g.ARRAY_BUFFER,this.rb); g.bufferSubData(g.ARRAY_BUFFER,0,v); g.bindTexture(g.TEXTURE_2D,t.t); if(o.repeat&&!t.rep){ g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.MIRRORED_REPEAT); t.rep=1; }
    const c=o.color||[1,1,1]; g.uniform4f(p.u.uC,c[0],c[1],c[2],o.a==null?1:o.a); g.uniform4fv(p.u.uE,o.e||[0,0,0,0]); g.drawArrays(g.TRIANGLE_STRIP,0,n*2); }
}
