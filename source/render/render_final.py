"""揭晓和结尾用的全景：base_day 是织完 40 行、还没填颜色的样子（和方案样图同一布光）；night 是填成树以后、灯慢慢暗下来的样子。
针都还在、线都没剪。用法：python render_final.py [base_day night] ，或 python render_final.py test '{"fw":360,...}'"""
from gift import *
import os
def scene(tree,q=.8,fine=0.):                 # q=.8, fine=0 is exactly the yarn of the approved sample
    reset(); K=knit(tree); kw=yarn_kw(q,fine); p=rows_parts(K,range(1,ROWS+1),ROWS,kw); cast_on(K,kw,p); tail_parts(K,kw,p)
    add_hair('knit',p,mat_wool(transl=.45)); needle(needle_y(ROWS)); add_cloth()
def night_lights(key=.05,env=.66,fill=.5,pool=9.5,px=12.,py=26.,pz=14.5,tx=15.6,ty=17.2,size=4.5,spread=102,col=(1,.66,.36),kcol=(1,.74,.50)):
    """the same lamp turned down and warmer, with what is left of it gathered around the tree"""
    lights(key,env,fill); k=bpy.data.objects['key']; k.data.color=kcol
    if pool>0: area('pool',(px,py,pz),(tx,ty,0),size,150*pool,col,spread=spread)
SIDE=100                                      # 左右各多渲这么多像素的布：矮一点的屏幕上镜头可以稍微退后，织片、毛线和字都放得下
def pano(name,spp,noise=.02,fw=1440,side=SIDE):
    """the whole picture plus some more cloth on both sides; same place, same direction, same scale as every other picture"""
    fh=int(round(fw*2676/1236)); w=fw+2*side; c=cam(); c.data.lens=36*118/(FW*w/fw); s=bpy.context.scene
    s.render.film_transparent=False; s.cycles.adaptive_threshold=noise; s.cycles.samples=spp; s.render.use_border=False
    s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=w,fh,100
    im=s.render.image_settings; im.file_format='PNG'; im.color_mode='RGB'; im.color_depth='16'; s.render.filepath=OUT+name; t0=time.time(); bpy.ops.render.render(write_still=True)
    print(f'SHOT {name} px=({-side},0,{fw+side},{fh}) size={w}x{fh} {time.time()-t0:.1f}s',flush=True)
def day():
    if not os.path.exists(OUT+'base_day.png'):
        scene(False); lights(); pano('base_day.png',48)
    if not os.path.exists(OUT+'tree_day.png'):                 # only the part that gets filled in
        scene(True); lights(); cam(); shoot('tree_day.png',(12.0,19.0,3.2,24.2),fw=1440,spp=56)
def night(**k):
    if os.path.exists(OUT+'night.png'): return
    scene(True); night_lights(**k); pano('night.png',64,.012)
if __name__=='__main__':
    if sys.argv[1:2]==['test']:
        scene(True,.35); 
        for i,o in enumerate(json.loads(sys.argv[2])):
            for l in [x for x in bpy.data.objects if x.type=='LIGHT']: bpy.data.objects.remove(l)
            night_lights(**o); cam(); shoot(f'n{i}.png',(CX-FW/2,CX+FW/2,CY-40,CY+40),fw=330,spp=20)
    else:
        for n in sys.argv[1:] or ['base_day','night']: {'base_day':day,'night':night}[n]()
