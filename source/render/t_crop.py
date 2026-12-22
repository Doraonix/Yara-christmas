import sys; sys.argv=[sys.argv[0]]+sys.argv[1:]
from render_intro import *
k=float(sys.argv[1]); base(2); add_hair('bow',yarn_from_sim(chain_at(k),KW),mat_wool(transl=.45)); add_parcel(mat_linen_uv(),tie=1.); shoot(sys.argv[2],tuple(float(x) for x in sys.argv[3].split(',')),fw=1236,spp=14)
