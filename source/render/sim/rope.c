/* 位置动力学绳子：拉伸、最小弯曲半径、自碰撞（胶囊对胶囊）、摩擦、圆角方块（包裹）和桌面 */
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef double R;
double self_scale=1;  /* 1: strands cannot pass through each other */
static inline R cl(R x,R a,R b){return x<a?a:x>b?b:x;}
static void segseg(const R*p1,const R*q1,const R*p2,const R*q2,R*s,R*t){
  R d1[3],d2[3],r[3];for(int k=0;k<3;k++){d1[k]=q1[k]-p1[k];d2[k]=q2[k]-p2[k];r[k]=p1[k]-p2[k];}
  R a=d1[0]*d1[0]+d1[1]*d1[1]+d1[2]*d1[2],e=d2[0]*d2[0]+d2[1]*d2[1]+d2[2]*d2[2],f=d2[0]*r[0]+d2[1]*r[1]+d2[2]*r[2];
  R c=d1[0]*r[0]+d1[1]*r[1]+d1[2]*r[2],b=d1[0]*d2[0]+d1[1]*d2[1]+d1[2]*d2[2],den=a*e-b*b;
  *s=den>1e-9?cl((b*f-c*e)/den,0,1):.5; *t=(b*(*s)+f)/e; if(*t<0){*t=0;*s=cl(-c/a,0,1);} else if(*t>1){*t=1;*s=cl((b-c)/a,0,1);} }
/* box: hx,hy half extents (with rounding rad), top z=0, bottom z=-2*rad ; table at ztab */
static void collide_box(R*p,R r,const R*box){
  R hx=box[0]-box[2],hy=box[1]-box[2],rad=box[2],zc=-rad; R qx=cl(p[0],-hx,hx),qy=cl(p[1],-hy,hy); R dx=p[0]-qx,dy=p[1]-qy,dz=p[2]-zc; 
  R d=sqrt(dx*dx+dy*dy+dz*dz),m=rad+r; if(d<m){ if(d<1e-6){p[2]=zc+m;return;} R k=m/d; p[0]=qx+dx*k;p[1]=qy+dy*k;p[2]=zc+dz*k; }
  if(p[2]<box[3]+r) p[2]=box[3]+r; }
/* N points; rope[i]=id ; w inverse mass */
void step(int N,const int*rope,R*x,R*v,const R*w,const R*target,const int*drv,R l0,R rad,R dt,int sub,int iters,R grav,R damp,R mu,R bend,const R*box,R mu_box){
  R*p=malloc(sizeof(R)*3*N),*x0=malloc(sizeof(R)*3*N); int cap=N*40; int*pi=malloc(sizeof(int)*cap),*pj=malloc(sizeof(int)*cap); R h=dt/sub; memcpy(x0,x,sizeof(R)*3*N);
  int skip=(int)ceil(2*rad/l0)+1;
  for(int s=0;s<sub;s++){
    R al=(R)(s+1)/sub;
    for(int i=0;i<N;i++) for(int k=0;k<3;k++){ if(drv[i]) p[3*i+k]=x0[3*i+k]+(target[3*i+k]-x0[3*i+k])*al; else { v[3*i+k]*=damp; if(k==2) v[3*i+k]-=grav*h; p[3*i+k]=x[3*i+k]+v[3*i+k]*h; } }
    int np=0; R lim=2*rad+.12+l0; lim*=lim;
    for(int i=0;i<N-1;i++){ if(rope[i]!=rope[i+1]) continue; for(int j=i+1;j<N-1;j++){ if(rope[j]!=rope[j+1]) continue; if(rope[i]==rope[j]&&j-i<=skip) continue; R dx=p[3*i]-p[3*j],dy=p[3*i+1]-p[3*j+1],dz=p[3*i+2]-p[3*j+2]; if(dx*dx+dy*dy+dz*dz<lim&&np<cap){pi[np]=i;pj[np++]=j;} } }
    for(int it=0;it<iters;it++){
      for(int o=0;o<2;o++) for(int i=o;i<N-1;i+=2){ if(rope[i]!=rope[i+1]) continue; R*a=p+3*i,*b=p+3*i+3; R wa=drv[i]?0:w[i],wb=drv[i+1]?0:w[i+1]; if(wa+wb==0) continue; R d[3]={b[0]-a[0],b[1]-a[1],b[2]-a[2]}; R L=sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9; R c=(L-l0)/L/(wa+wb); for(int k=0;k<3;k++){a[k]+=wa*c*d[k];b[k]-=wb*c*d[k];} }
      for(int g=2;g<=4;g+=2){ R mn=g==2?1.86*l0:3.35*l0; for(int i=0;i+g<N;i++){ if(rope[i]!=rope[i+g]) continue; R*a=p+3*i,*b=p+3*(i+g); R wa=drv[i]?0:w[i],wb=drv[i+g]?0:w[i+g]; if(wa+wb==0) continue; R d[3]={b[0]-a[0],b[1]-a[1],b[2]-a[2]}; R L=sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9; R full=g*l0; R c=0; if(L<mn) c=.6*(L-mn)/L/(wa+wb); else c=bend*(L-full)/L/(wa+wb); for(int k=0;k<3;k++){a[k]+=wa*c*d[k];b[k]-=wb*c*d[k];} } }
      for(int q=0;q<np;q++){ int i=pi[q],j=pj[q]; R*a=p+3*i,*b=a+3,*c=p+3*j,*e=c+3; R S,T; segseg(a,b,c,e,&S,&T); R n[3],L=0; for(int k=0;k<3;k++){ n[k]=(a[k]+(b[k]-a[k])*S)-(c[k]+(e[k]-c[k])*T); L+=n[k]*n[k]; } L=sqrt(L); R D=2*rad*self_scale; if(L>=D||L<1e-7) continue;
        R wa=drv[i]?0:w[i],wb=drv[i+1]?0:w[i+1],wc=drv[j]?0:w[j],we=drv[j+1]?0:w[j+1]; R W=wa*(1-S)*(1-S)+wb*S*S+wc*(1-T)*(1-T)+we*T*T; if(W<1e-9) continue; R lam=(D-L)/W/L*.9;
        R fr[3]; { R dd=0; for(int k=0;k<3;k++){ R va=(a[k]-x[3*i+k])*(1-S)+(b[k]-x[3*i+3+k])*S, vb=(c[k]-x[3*j+k])*(1-T)+(e[k]-x[3*j+3+k])*T; fr[k]=va-vb; dd+=fr[k]*n[k]/L; } for(int k=0;k<3;k++) fr[k]=(fr[k]-dd*n[k]/L)*mu/W; }
        for(int k=0;k<3;k++){ R u=lam*n[k]-fr[k]; a[k]+=wa*(1-S)*u; b[k]+=wb*S*u; c[k]-=wc*(1-T)*u; e[k]-=we*T*u; } }
      for(int i=0;i<N;i++) if(!drv[i]){ R z=p[3*i+2],qx=p[3*i],qy=p[3*i+1]; collide_box(p+3*i,rad,box); if(it==iters-1&&(p[3*i+2]!=z||p[3*i]!=qx||p[3*i+1]!=qy)){ p[3*i]-= (p[3*i]-x[3*i])*mu_box; p[3*i+1]-=(p[3*i+1]-x[3*i+1])*mu_box; } }
    }
    for(int i=0;i<3*N;i++){ v[i]=(p[i]-x[i])/h; x[i]=p[i]; }
    R vm=260; for(int i=0;i<N;i++){ R L=sqrt(v[3*i]*v[3*i]+v[3*i+1]*v[3*i+1]+v[3*i+2]*v[3*i+2]); if(L>vm) for(int k=0;k<3;k++) v[3*i+k]*=vm/L; }
  }
  free(p);free(x0);free(pi);free(pj);
}
