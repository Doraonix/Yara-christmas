"""棒针上木纹小孔的分布图（dash_00…dash_40.png）：和 strip 同一台相机、同一个位置，只画小孔有多深，不打光。
小孔近看像皮肤的毛孔，make_assets.py 用它把已经渲好的四十行织片里露出来的针面修匀，不必重渲。新渲的图直接用改过的材质（gift.py 里 PORES）。"""
from gift import *
import os
def dash_material():
    m=mat_bamboo(1.); t=m.node_tree; r=[n for n in t.nodes if n.type=='VALTORGB'][1]; e=t.nodes.new('ShaderNodeEmission'); t.links.new(r.outputs[0],e.inputs['Color'])
    o=[n for n in t.nodes if n.type=='OUTPUT_MATERIAL'][0]; t.links.new(e.outputs[0],o.inputs['Surface']); return m
def one(j):
    f=f'dash_{j:02d}.png'
    if os.path.exists(OUT+f): return
    reset(); nd=needle(needle_y(j)); nd.data.materials.clear(); nd.data.materials.append(dash_material()); cam(); s=bpy.context.scene; s.view_settings.view_transform='Raw'; s.view_settings.look='None'; s.cycles.use_denoising=False
    y=needle_y(j); shoot(f,(4.2,15.8,y-.62,y+.62) if j<40 else (-2.5,24.8,y-.62,y+.62),spp=16,transparent=True)
if __name__=='__main__':
    for j in range(0,41): one(j)
