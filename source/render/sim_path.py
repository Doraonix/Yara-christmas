"""拆下来的线最后躺着的位置（画面坐标），网页 web/knit.js 里用的是同一个公式"""
import numpy as np
def hang_x(Y):
    e=.5-np.asarray(Y,float); t=np.clip((e-.5)/5.5,0,1); return 10.04+.40*np.sin(.40*e)*t*t*(3-2*t)*np.exp(-np.clip(e,0,None)/30)
