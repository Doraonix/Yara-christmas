/* 画面合成：所有图都用同一套画面坐标（X 向右、Y 向上，1 = 一针宽），由同一台相机渲染，按坐标摆放即可对齐 */
const HEAD=`#version 300 es
precision highp float; precision highp sampler2D;`;
const VS=HEAD+`
layout(location=0) in vec2 a; uniform vec4 uCam; uniform vec4 uR; uniform vec4 uX; out vec2 vP; out vec2 vS;
void main(){ vec2 p=mix(uR.xy,uR.zw,a); vP=p; vec2 q=p;
  q=vec2(uX.x+(q.x-uX.x)*cos(uX.w)-(q.y-uX.y)*sin(uX.w), uX.y+(q.x-uX.x)*sin(uX.w)+(q.y-uX.y)*cos(uX.w));
  vec2 c=(q-uCam.xy)*uCam.zw; vS=c*.5+.5; gl_Position=vec4(c,0.,1.); }`;
/* 统一的光：越靠下越暗一点，结尾时整体收暗；加极轻的抖动避免暗部断层 */
const LIGHT=`
uniform vec4 uL; uniform vec4 uL2; in vec2 vS;
float h12(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float lum(){ float v=1.-uL.x*smoothstep(uL.y,-.05,vS.y); v*=1.-uL.z*smoothstep(uL.w,1.05,vS.y); vec2 d=(vS-uL2.xy)*vec2(1.,1.25); return v*mix(1.,mix(.0,1.,exp(-dot(d,d)*uL2.w)),uL2.z); }
vec3 lit(vec3 c){ return c*lum(); }`;
const FS_TEX=HEAD+LIGHT+`
in vec2 vP; out vec4 o; uniform sampler2D uT; uniform vec4 uR,uUV,uF,uM; uniform vec4 uC; uniform vec4 uW; uniform float uB,uOp;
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
  if(a<=.002) discard;
  vec4 c=texture(uT,uv,uB); c.rgb*=uC.rgb;
  o=vec4(lit(c.rgb+(h12(gl_FragCoord.xy)-.5)/255.*uOp),c.a)*a;
}`;
/* 毛线带：沿曲线铺一段真实渲染的毛线（自带绒毛和影子） */
const VS_RIB=HEAD+`
layout(location=0) in vec4 a; uniform vec4 uCam; out vec2 vT; out vec2 vS; out vec2 vP;
void main(){ vT=a.zw; vP=a.xy; vec2 c=(a.xy-uCam.xy)*uCam.zw; vS=c*.5+.5; gl_Position=vec4(c,0.,1.); }`;
const FS_RIB=HEAD+LIGHT+`
in vec2 vT; in vec2 vP; out vec4 o; uniform sampler2D uT; uniform vec4 uC; uniform vec4 uM;
void main(){ vec4 c=texture(uT,vT); float a=uC.a; if(uM.y!=0.) a*=smoothstep(-uM.z,uM.z,(uM.x-vP.x)*uM.y); 
  o=vec4(lit(c.rgb*uC.rgb),c.a)*a; }`;
class GL{
  constructor(cv){
    const g=this.g=cv.getContext('webgl2',{alpha:false,antialias:false,depth:false,stencil:false,premultipliedAlpha:true,preserveDrawingBuffer:false,powerPreference:'high-performance'});
    if(!g) throw new Error('no-webgl2'); this.cv=cv; this.tex={}; this.cam={x:10,y:0,w:10}; this.light=[0,.5,0,.8,.5,.5,0,1]; this.warp=[0,0,-99,0]; this.init();
  }
  init(){ const g=this.g;
    this.max=g.getParameter(g.MAX_TEXTURE_SIZE);
    this.pt=this.prog(VS,FS_TEX); this.pr=this.prog(VS_RIB,FS_RIB);
    this.q=g.createVertexArray(); g.bindVertexArray(this.q); const b=g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER,b); g.bufferData(g.ARRAY_BUFFER,new Float32Array([0,0,1,0,0,1,1,1]),g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0,2,g.FLOAT,false,0,0);
    this.rv=g.createVertexArray(); g.bindVertexArray(this.rv); this.rb=g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER,this.rb); g.bufferData(g.ARRAY_BUFFER,4*4*2*400,g.DYNAMIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0,4,g.FLOAT,false,0,0);
    g.enable(g.BLEND); g.blendFunc(g.ONE,g.ONE_MINUS_SRC_ALPHA); g.disable(g.DEPTH_TEST); g.pixelStorei(g.UNPACK_ALIGNMENT,1); }
  prog(v,f){ const g=this.g,p=g.createProgram(); for(const [t,s] of [[g.VERTEX_SHADER,v],[g.FRAGMENT_SHADER,f]]){ const h=g.createShader(t); g.shaderSource(h,s); g.compileShader(h); if(!g.getShaderParameter(h,g.COMPILE_STATUS)&&!g.isContextLost()) throw new Error(g.getShaderInfoLog(h)); g.attachShader(p,h); }
    g.linkProgram(p); if(!g.getProgramParameter(p,g.LINK_STATUS)&&!g.isContextLost()) throw new Error(g.getProgramInfoLog(p)); const u={}; const n=g.getProgramParameter(p,g.ACTIVE_UNIFORMS)||0; for(let i=0;i<n;i++){ const a=g.getActiveUniform(p,i); u[a.name]=g.getUniformLocation(p,a.name); } return {p,u}; }
  /* rect = 这张图在画面坐标里的位置 [x0,y0,x1,y1] */
  upload(name,img,rect,{mip=false,alpha=false}={}){ const g=this.g; let t=this.tex[name]; if(!t) t=this.tex[name]={t:g.createTexture()}; t.rect=rect; t.w=img.width; t.h=img.height;
    g.bindTexture(g.TEXTURE_2D,t.t); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,!(self.ImageBitmap&&img instanceof ImageBitmap)&&alpha); g.texImage2D(g.TEXTURE_2D,0,alpha?g.RGBA8:g.RGB8,alpha?g.RGBA:g.RGB,g.UNSIGNED_BYTE,img);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
    if(mip){ g.generateMipmap(g.TEXTURE_2D); g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR); } else g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR); return t; }
  free(name){ const t=this.tex[name]; if(t){ this.g.deleteTexture(t.t); delete this.tex[name]; } }
  begin(){ const g=this.g; g.viewport(0,0,this.cv.width,this.cv.height); g.clearColor(.022,.045,.037,1); g.clear(g.COLOR_BUFFER_BIT); const c=this.cam,a=this.cv.height/this.cv.width; this.u=[c.x,c.y,2/c.w,2/(c.w*a)]; this.vh=c.w*a; this.view=[c.x-c.w/2,c.y-this.vh/2,c.x+c.w/2,c.y+this.vh/2]; }
  common(p){ const g=this.g,l=this.light; g.useProgram(p.p); g.uniform4fv(p.u.uCam,this.u); g.uniform4f(p.u.uL,l[0],l[1],l[2],l[3]); g.uniform4f(p.u.uL2,l[4],l[5],l[6],l[7]); }
  /* 画一张图；o.clip 只画其中一块，o.f 四边羽化 [左,右,下,上]，o.m 按列切换 [x,方向,羽化,实心] ，o.at 平移，o.rot 旋转 [cx,cy,弧度] */
  draw(name,o={}){ const t=this.tex[name]; if(!t) return false; const g=this.g,p=this.pt; let uv=t.rect; if(o.at) uv=[uv[0]+o.at[0],uv[1]+o.at[1],uv[2]+o.at[0],uv[3]+o.at[1]];
    let r=o.clip?[Math.max(uv[0],o.clip[0]),Math.max(uv[1],o.clip[1]),Math.min(uv[2],o.clip[2]),Math.min(uv[3],o.clip[3])]:uv; if(r[0]>=r[2]||r[1]>=r[3]) return true;
    if(!o.rot&&(r[0]>=this.view[2]||r[2]<=this.view[0]||r[1]>=this.view[3]||r[3]<=this.view[1])) return true; const al=o.a==null?1:o.a; if(al<=0) return true;
    this.common(p); g.bindVertexArray(this.q); g.bindTexture(g.TEXTURE_2D,t.t); g.uniform4fv(p.u.uR,r); g.uniform4fv(p.u.uUV,uv); g.uniform4fv(p.u.uF,o.f||[0,0,0,0]); g.uniform4fv(p.u.uM,o.m||[0,0,0,0]); const c=o.c||[1,1,1]; g.uniform4f(p.u.uC,c[0],c[1],c[2],al);
    g.uniform4fv(p.u.uW,this.warp); g.uniform1f(p.u.uB,o.bias||0); g.uniform1f(p.u.uOp,o.sprite?0:1); const q=o.rot||[0,0,0]; g.uniform4f(p.u.uX,q[0],q[1],0,q[2]); g.drawArrays(g.TRIANGLE_STRIP,0,4); return true; }
  /* 毛线带：pts=[[x,y]...]，wa/wb 为曲线两侧宽度，s0 为贴图起点（单位：针宽），vertical 表示贴图里的线是竖的 */
  ribbon(name,pts,o){ const t=this.tex[name]; if(!t||pts.length<2) return; const g=this.g,n=pts.length,v=new Float32Array(n*8),R=t.rect,L=o.vertical?R[3]-R[1]:R[2]-R[0],W=o.vertical?R[2]-R[0]:R[3]-R[1]; let s=o.s0||0;
    for(let i=0;i<n;i++){ const a=pts[Math.max(0,i-1)],b=pts[Math.min(n-1,i+1)]; let dx=b[0]-a[0],dy=b[1]-a[1]; const d=Math.hypot(dx,dy)||1; dx/=d; dy/=d; if(i) s+=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1])*(o.ds||1);
      const nx=-dy,ny=dx, A=o.wa,B=o.wb, u=s/L; const k=i*8; // side A = left of travel direction
      v[k]=pts[i][0]+nx*A; v[k+1]=pts[i][1]+ny*A; v[k+4]=pts[i][0]-nx*B; v[k+5]=pts[i][1]-ny*B;
      if(o.vertical){ v[k+2]=(o.c+A)/W; v[k+3]=u; v[k+6]=(o.c-B)/W; v[k+7]=u; } else { v[k+2]=u; v[k+3]=(o.c-A)/W; v[k+6]=u; v[k+7]=(o.c+B)/W; } }
    const p=this.pr; this.common(p); g.bindVertexArray(this.rv); g.bindBuffer(g.ARRAY_BUFFER,this.rb); g.bufferSubData(g.ARRAY_BUFFER,0,v); g.bindTexture(g.TEXTURE_2D,t.t); if(o.repeat&&!t.rep){ g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.MIRRORED_REPEAT); t.rep=1; }
    const c=o.color||[1,1,1]; g.uniform4f(p.u.uC,c[0],c[1],c[2],o.a==null?1:o.a); g.uniform4fv(p.u.uM,o.m||[0,0,0,0]); g.drawArrays(g.TRIANGLE_STRIP,0,n*2); }
}
