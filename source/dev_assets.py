"""开发时用：把已经渲染好的图先转出来"""
import sys; sys.path.insert(0,'.'); from make_assets import *
S=shots(); up={}
def put(n,name=None,alpha=False,mip=0,q=82):
    if n not in S or not os.path.exists(OUT+n+'.png'): return
    rgb,a=load(n); 
    if alpha: rgb=grade(np.where(a[...,None]>0,rgb,0)); save(name or n,rgb,a,q=88)
    else: save(name or n,grade(rgb),q=q)
    up[name or n]={'r':[round(v,4) for v in S[n]],'a':int(alpha),'m':mip}
for n in sys.argv[1:]:
    if n in('tip_r','tip_l','strand_h','strand_v'): put(n,alpha=True)
    elif n=='full_0': put(n,'full')
    elif n=='linen_hi':
        rgb,_=load(n); g=grade(rgb); r=S[n]; h=g.shape[0]; m=h//2; ym=r[3]-(r[3]-r[1])*m/h
        for k,(a,b,y0,y1) in {'linen_a':(0,m,ym,r[3]),'linen_b':(m,h,r[1],ym)}.items(): save(k,g[a:b],q=78); up[k]={'r':[round(r[0],4),round(y0,4),round(r[2],4),round(y1,4)],'a':0,'m':0}
    else: put(n)
manifest(up); print({k:os.path.getsize(DST+k+'.webp')//1000 for k in up})
