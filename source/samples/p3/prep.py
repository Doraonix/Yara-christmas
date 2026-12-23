import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, zoom
a=np.load('out/city.npy').astype(np.float32); H,W=a.shape[:2]; MAXL=4.5
rng=np.random.default_rng(0)
def enc(x): return np.clip((np.clip(x,0,MAXL)/MAXL)**(1/2.4)*255+rng.uniform(-.5,.5,x.shape),0,255).astype(np.uint8)
Image.fromarray(enc(a)).save('p3/city.webp',quality=93,method=6)
s=a[:H//8*8,:W//8*8].reshape(H//8,8,W//8,8,3).mean((1,3))
def blur(sg): return np.stack([gf(s[...,c],sg,mode='nearest') for c in range(3)],-1)
Image.fromarray(enc(blur(4.2)*.62+blur(13)*.38)).save('p3/blur.png')
print(H,W)
