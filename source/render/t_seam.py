from gift import *
mode=sys.argv[1]; j=20
reset(); s=bpy.context.scene; s.render.threads=2
wool=mat_wool(transl=.45); K=knit(); kw=yarn_kw(.8,1.)
yb=(j-1)*C_; box=(6.6,9.6,yb-2.0,yb+2.4)
if mode=='live': add_hair('knit',rows_parts(K,range(j-4,j+1),j,kw),wool); needle(needle_y(j))
else: add_hair('knit',rows_parts(K,range(j-4,j+7),None,kw),wool)
add_cloth(); lights(); cam(); shoot(f'seam_{mode}.png',box,spp=20)
