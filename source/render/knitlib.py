"""Fibre-level yarn / knit geometry (numpy only). Units: stitch width W = 1."""
import numpy as np

def smooth_noise(rng, n_curves, n_pts, knots):
    """(n_curves,n_pts) smooth random in ~[-1,1], cubic-interpolated from random knots."""
    k=max(4,int(knots)); v=rng.normal(0,.55,(n_curves,k+3)).astype(np.float32)
    u=np.linspace(0,k-1e-4,n_pts,dtype=np.float32); i=u.astype(int); f=u-i
    a,b,c,d=v[:,i],v[:,np.minimum(i+1,k+2)],v[:,np.minimum(i+2,k+2)],v[:,np.minimum(i+3,k+2)]
    w0=(1-f)**3/6; w1=(3*f**3-6*f**2+4)/6; w2=(-3*f**3+3*f**2+3*f+1)/6; w3=f**3/6
    return (a*w0+b*w1+c*w2+d*w3)*1.6

def frames(P):
    """parallel-transport frames for polyline P (M,3)"""
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9
    N=np.zeros_like(P); n=np.array([0.,0.,1.]); n-=T[0]*n.dot(T[0])
    if np.linalg.norm(n)<1e-3: n=np.array([0.,1.,0.])-T[0]*T[0][1]
    N[0]=n/np.linalg.norm(n)
    for i in range(1,len(P)):
        n=N[i-1]-T[i]*N[i-1].dot(T[i]); N[i]=n/(np.linalg.norm(n)+1e-9)
    return T,N,np.cross(T,N)

def yarnify(P, r, rng, plies=3, fibres=36, twist=0.95, fuzz=70, fibre_r=0.011, color=None, rad_scale=None,
            ply_fill=0.60, fuzz_len=(0.25,0.8), loose=1.0):
    """Turn centre polyline into fibre curves. returns list of (pos (n,m,3), rad (n,m), col (n,m,3))"""
    P=np.asarray(P,dtype=np.float64); M=len(P)
    T,N,B=frames(P)
    seg=np.linalg.norm(np.diff(P,axis=0),axis=1); s=np.concatenate([[0],np.cumsum(seg)]); L=s[-1]
    if color is None: color=np.ones((M,3))
    rs=np.ones(M) if rad_scale is None else rad_scale
    n=plies*fibres
    ply=np.repeat(np.arange(plies),fibres)
    ply_c=r*(1-ply_fill) if plies>1 else 0.0; ply_r=r*ply_fill if plies>1 else r
    th=2*np.pi*ply[:,None]/plies+2*np.pi*twist*s[None,:]+0.25*smooth_noise(rng,1,M,L/3)
    # fibre inside ply
    rho=np.sqrt(rng.uniform(0.02,1,n))[:,None]*(1+0.22*loose*smooth_noise(rng,n,M,L/0.9))
    psi=rng.uniform(0,2*np.pi,n)[:,None]-2*np.pi*twist*1.7*s[None,:]+0.9*loose*smooth_noise(rng,n,M,L/1.1)
    a=ply_c*np.cos(th)+ply_r*rho*np.cos(psi+th); b=ply_c*np.sin(th)+ply_r*rho*np.sin(psi+th)
    a=a*rs; b=b*rs
    pos=P[None]+a[...,None]*N[None]+b[...,None]*B[None]
    rad=np.full((n,M),fibre_r)*rng.uniform(.7,1.25,n)[:,None]
    shade=rng.uniform(.93,1.05,n)[:,None,None]
    col=np.clip(color[None]*shade,0,1)*np.ones((n,1,1))
    out=[(pos.astype(np.float32),rad.astype(np.float32),col.astype(np.float32))]
    if fuzz>0:
        nf=int(L*fuzz); K=9
        idx=rng.uniform(1,M-2,nf); i0=idx.astype(int)
        ang=rng.uniform(0,2*np.pi,nf)
        out_dir=np.cos(ang)[:,None]*N[i0]+np.sin(ang)[:,None]*B[i0]
        rr=r*rs[i0]*rng.uniform(.72,1.0,nf)
        p=P[i0]+out_dir*rr[:,None]
        sg=rng.choice([-1,1],nf)
        d=T[i0]*(sg*rng.uniform(.5,1.2,nf))[:,None]+out_dir*rng.uniform(.05,.75,nf)[:,None]+rng.normal(0,.28,(nf,3))
        d/=np.linalg.norm(d,axis=1,keepdims=True)
        ln=rng.uniform(fuzz_len[0],fuzz_len[1],nf)*rng.uniform(.5,1,nf); st=(ln/(K-1))[:,None]
        curl=rng.normal(0,.42,(nf,3)); q=np.zeros((nf,K,3)); q[:,0]=p
        for k in range(1,K):
            curl=curl*.75+rng.normal(0,.24,(nf,3)); d=d+curl*.55
            # pull back toward yarn a little so fuzz hugs the surface
            d-=out_dir*.05*k
            d/=np.linalg.norm(d,axis=1,keepdims=True); q[:,k]=q[:,k-1]+d*st
        tp=np.linspace(1,.25,K)[None]
        fr=fibre_r*.62*rng.uniform(.6,1.1,nf)[:,None]*tp
        fc=np.repeat((color[i0]*rng.uniform(.95,1.08,nf)[:,None])[:,None],K,axis=1)
        out.append((q.astype(np.float32),fr.astype(np.float32),np.clip(fc,0,1).astype(np.float32)))
    return out

class Knit:
    def __init__(s, cols, rows, sign_fn, color_fn, C=0.74, H=0.60, A=0.185, D=0.235, r=0.235, relief=0.20,
                 ppst=26, seed=1, jitter=1.0, colw=None):
        s.cols,s.rows=cols,rows; s.sign_fn,s.color_fn=sign_fn,color_fn
        s.C,s.H,s.A,s.D,s.r,s.relief,s.pp=C,H,A,D,r,relief,ppst
        s.rng=np.random.default_rng(seed); s.j=jitter
        g=s.rng.normal(0,1,(rows+3,cols+2,6)); s.g=g
        w=np.ones(cols) if colw is None else np.asarray(colw,float)
        s.edges=np.concatenate([[0],np.cumsum(w)]); s.width=s.edges[-1]
        # smooth relief per column
        base=np.array([sign_fn(None,c) for c in range(cols)],float)
        xs=np.linspace(0,cols,cols*24+1); bb=np.array([base[min(int(x),cols-1)] for x in xs])
        ker=np.hanning(27); ker/=ker.sum(); s.rx=xs; s.rv=np.convolve(np.pad(bb,13,mode='edge'),ker,'valid')
        s.lf=s.rng.uniform(0,6.28,8)
    def warp(s,x,y):
        """low frequency hand-made irregularity"""
        f=s.lf
        dx=.10*np.sin(y*.21+f[0])+.06*np.sin(y*.47+f[1]+x*.13)
        dy=.09*np.sin(x*.27+f[2])+.05*np.sin(x*.61+f[3]+y*.17)
        dz=.10*np.sin(x*.23+f[4]+y*.11)+.08*np.sin(y*.29+f[5]-x*.16)
        return dx*s.j,dy*s.j,dz*s.j
    def row_curve(s,j,top_needle=None):
        """centre polyline of row j (1-based). returns P, color, stitch index, phase"""
        cols,pp=s.cols,s.pp
        u=np.linspace(0,cols,cols*pp+1); i=np.minimum(u.astype(int),cols-1); f=u-i; ph=2*np.pi*f
        g=s.g[j]
        S=np.array([s.sign_fn(j,c) for c in range(cols)],float)
        Sup=np.array([s.sign_fn(min(j+1,s.rows),c) for c in range(cols)],float)
        L=np.concatenate([[S[0]],S]); R=np.concatenate([S,[S[-1]]])
        foot=np.where(f<.5,(L[i]+S[i])/2,(S[i]+R[i+1])/2)
        up=.5-.5*np.cos(ph)              # 0 foot ..1 head
        k1=np.clip(up/.30,0,1); k1=k1*k1*(3-2*k1)
        k2=np.clip((up-.45)/.45,0,1); k2=k2*k2*(3-2*k2)
        se=foot*(1-k1)+S[i]*k1; se=se*(1-k2)+Sup[i]*k2
        # per stitch jitter
        hj=1+.045*s.j*g[i,0]; aj=1+.10*s.j*g[i,1]; xj=.030*s.j*g[i,2]*np.sin(ph/2)**2; yj=.028*s.j*g[i,3]*np.sin(ph/2)**2
        w=s.edges[i+1]-s.edges[i]; x=s.edges[i]+w*f+s.A*aj*np.sin(2*ph)*w**.5+xj
        yb=(j-1)*s.C
        y=yb-s.H*hj*np.cos(ph)+yj
        z=-s.D*np.cos(2*ph)*se
        zr=s.relief*np.interp(u,s.rx,s.rv); z=z+zr
        if top_needle is not None:
            yn,zn,Rn=top_needle   # live loops: explicit spline per stitch (back leg behind needle, front leg over it)
            from bl_common import spline
            D=s.D; q=[]
            for c in range(cols):
                sg=S[c]; gg=g[c]; jx=.05*gg[0]*s.j; lean=.045*gg[1]*s.j; e0,e1=s.edges[c],s.edges[c+1]; w=e1-e0
                rz=s.relief*np.interp(c+.5,s.rx,s.rv); lz=(foot[c*pp]*-D, foot[min((c+1)*pp-1,len(foot)-1)]*-D)
                hgt=yn-Rn-yb
                pts=[(e0,yb-s.H,lz[0]+rz),(e0+.235*w,yb-s.H*.45,sg*D*.6+rz),(e0+.27*w,yb+.02,sg*D*.95+rz),
                     (e0+(.33+jx*.4)*w,yb+hgt*.62,(-.10+sg*.10)+rz*.6),(e0+(.38+jx)*w,yn-Rn*.62,zn-Rn*.80),(e0+(.43+jx)*w,yn+Rn*.10,zn-Rn),
                     (e0+(.50+jx+lean)*w,yn+Rn*.80,zn-Rn*.55),(e0+(.555+jx+lean)*w,yn+Rn,zn+Rn*.05),(e0+(.60+jx)*w,yn+Rn*.74,zn+Rn*.66),
                     (e0+(.65+jx)*w,yn-Rn*.05,zn+Rn),(e0+(.69+jx)*w,yn-Rn*.70,zn+Rn*.70),(e0+(.715+jx*.4)*w,yb+hgt*.55,(.24+sg*.10)+rz*.6),
                     (e0+.735*w,yb+.0,sg*D*.95+rz),(e0+.765*w,yb-s.H*.45,sg*D*.6+rz),(e1,yb-s.H,lz[1]+rz)]
                q.append(spline(pts,pp+1)[:-1] if c<cols-1 else spline(pts,pp+1))
            q=np.concatenate(q); x,y,z=q[:,0],q[:,1],q[:,2]
        dx,dy,dz=s.warp(x,y); 
        if top_needle is not None:
            q=np.clip((y-(yn-1.4))/1.0,0,1); dx*=1-q; dy*=1-q; dz*=1-q
        P=np.stack([x+dx,y+dy,z+dz],1)
        # colour with slightly irregular switch at the feet
        colr=np.array([s.color_fn(j,c) for c in range(cols)],float)[i]
        return P,colr,i,f
