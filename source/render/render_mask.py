"""线圈遮罩：第 1~40 行挂在针上时，哪些像素是「挡在针前面的毛线」。网页里两根针尖就靠它从线圈后面穿过去。
输出 out/mask_XX.png（只用透明通道）。每行的纤维和 render_knit.py 完全相同（同一个随机种子）。"""
from gift import *
import os
def flat():
    m=bpy.data.materials.new('flat'); t=NT(m); t.out(t.n('ShaderNodeEmission',{'Color':(1,1,1,1),'Strength':1.}).outputs[0]); return m
def mask(j,th=2):
    f=f'mask_{j:02d}.png'
    if os.path.exists(OUT+f): return
    reset(); s=bpy.context.scene; s.render.threads_mode='FIXED'; s.render.threads=th; K=knit(); p=rows_parts(K,range(max(1,j-2),j+1),j,yarn_kw(.8,1.))
    if j<3: cast_on(K,yarn_kw(.8,1.),p)
    add_hair('knit',p,flat()); needle(needle_y(j)).is_holdout=True; world((0,0,0),0.); cam(); s.cycles.use_denoising=False; s.cycles.max_bounces=0; y=needle_y(j)
    shoot(f,(4.4,15.6,y-.58,y+.58),spp=20,transparent=True,noise=0.)
if __name__=='__main__':
    for j in range(1,41): mask(j)
    print('MASKS DONE',flush=True)
