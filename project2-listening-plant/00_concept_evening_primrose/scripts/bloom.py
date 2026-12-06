import sys, numpy as np
from PIL import Image, ImageFilter
src, dst, strength = sys.argv[1], sys.argv[2], float(sys.argv[3])
im=Image.open(src).convert('RGB'); a=np.asarray(im).astype(np.float32)/255
lum=a.mean(axis=2,keepdims=True)
bright=np.clip((a-0.55)/0.45,0,1)*(lum>0.45)
b=Image.fromarray((bright*255).astype(np.uint8))
glow=np.zeros_like(a)
for r,w in ((6,0.6),(18,0.5),(45,0.45)):
    glow+=np.asarray(b.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)/255*w
out=1-(1-a)*(1-np.clip(glow*strength,0,1))   # screen blend
# soft vignette
h,w_=a.shape[:2]; yy,xx=np.mgrid[0:h,0:w_]; v=1-0.35*(((xx-w_/2)/(w_/2))**2+((yy-h/2)/(h/2))**2)
out=np.clip(out*v[...,None],0,1)
Image.fromarray((out*255).astype(np.uint8)).save(dst)
