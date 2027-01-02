import bpy, numpy as np,sys
from pathlib import Path
p=Path(sys.argv[-2])
src=Path(sys.argv[-1]).read_bytes()
assert src[24:26]==b'\xff\xd8'
(p/'well-source.jpg').write_bytes(src[24:])
def convert(source,dest,fn):
 im=bpy.data.images.load(str(source))
 w,h=im.size
 a=np.zeros(w*h*4,dtype=np.float32);im.pixels.foreach_get(a)
 a=a.reshape(h,w,4);fn(a);im.pixels.foreach_set(a.ravel())
 im.filepath_raw=str(dest);im.file_format='JPEG';im.save()
 out=dest.read_bytes();assert out[:2]==b'\xff\xd8'
 (p/'Preview/Data/Object1'/(dest.stem+'.OZJ')).write_bytes(src[:24]+out)
def brass(a):
 # Keep patina but knock down bright brass; spare corner assigned to the small wick flame.
 a[:,:,:3]*=(0.80,0.68,0.58)
 h,w,_=a.shape
 a[2:17,2:17,:3]=(1.0,0.61,0.21)
 a[2:17,21:36,:3]=(1.0,0.87,0.45)
def warm(a):
 a[:,:,0]=np.minimum(1,a[:,:,0]*1.17+.045)
 a[:,:,1]=np.minimum(1,a[:,:,1]*1.06+.018)
 a[:,:,2]*=.84
convert(p/'textures/brass_diya_lantern_diff_2k.jpg',p/'AgOilLit.jpg',brass)
convert(p/'well-source.jpg',p/'AgWellWarm.jpg',warm)
