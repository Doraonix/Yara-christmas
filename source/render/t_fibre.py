from gift import *
fine=float(sys.argv[1]); name=sys.argv[2]; t0=time.time()
reset(); wool=mat_wool(transl=.45); K=knit(); kw=yarn_kw(.8,fine)
add_hair('knit',rows_parts(K,range(35,41),40,kw),wool); needle(needle_y(40)); add_cloth(); lights(); cam()
print('build',time.time()-t0); shoot(name,(9.2,14.2,26.6,31.2),spp=32)
