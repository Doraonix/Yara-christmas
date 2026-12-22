"""渲染队列：第 1~39 行挂在针上的状态、整块织片、填成树的部分、近景亚麻布。已有的文件会跳过，可以随时中断再继续。"""
from gift import *
import os
SX=(4.4,15.6)                      # width of the strips the close-up can see
def strip(j):
    f=f'strip_{j:02d}.png'
    if os.path.exists(OUT+f): return
    reset(); K=knit(); kw=yarn_kw(.8,1.); p=rows_parts(K,range(max(1,j-5),j+1),j,kw)
    if j<5: cast_on(K,kw,p)
    add_hair('knit',p,mat_wool(transl=.45)); needle(needle_y(j)); add_cloth(); lights(); cam(); yb=(j-1)*C_
    shoot(f,(*SX,yb-(1.15 if j>2 else 2.6),yb+2.9),spp=22)
Y0,Y1,NB=-2.4,31.2,6; EDGE=.16
def band(b,tree=False,box=None,name=None,spp=24):
    f=name or f'full_{b}.png'
    if os.path.exists(OUT+f): return
    h=(Y1-Y0)/NB; a0,a1=Y0+b*h-EDGE,Y0+(b+1)*h+EDGE
    if box: a0,a1=box[2],box[3]
    r0,r1=max(1,int(a0/C_)-4),min(ROWS,int(a1/C_)+6)
    reset(); K=knit(tree); kw=yarn_kw(.8,1.); live=ROWS if r1==ROWS else None
    p=rows_parts(K,range(r0,r1+1),live,kw)
    if r0==1: cast_on(K,kw,p)
    if live is None: K.live_curve=K.row_curve(ROWS,top_needle=(needle_y(ROWS),ZN,RN+K.r*.88))[0]
    tail_parts(K,kw,p); add_hair('knit',p,mat_wool(transl=.45)); needle(needle_y(ROWS)); add_cloth(); lights(); cam()
    shoot(f,box or (CX-FW/2,CX+FW/2,a0,a1),spp=spp)
def linen_hi():
    if os.path.exists(OUT+'linen_hi.png'): return
    reset(); add_cloth(); lights(); cam(); shoot('linen_hi.png',(4.2,15.8,-13.4,37.03),spp=40)
if __name__=='__main__':
    jobs=[(strip,5),(strip,6),(strip,7),(band,0),(linen_hi,),(strip,8),(band,1)]+[(strip,j) for j in range(1,40) if j not in (5,6,7,8)]+[(band,b) for b in range(2,NB)]
    jobs+=[(lambda b: band(3,True,(12.4,18.6,3.7,23.7),'tree.png'),0)]
    for f,*a in jobs:
        try: f(*a)
        except Exception as e: print('FAILED',f,a,e,flush=True)
    print('ALL DONE',flush=True)
