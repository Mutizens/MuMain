import bpy, numpy as np, os
from pathlib import Path
r=Path(os.environ['TEMP'])
q=r/'Lorencia-From-Scratch-1508'/'Native-StoneBridge-0237'
pfx=bytearray((r/'MuMain-Lorencia-Paving-ExactAB-20261217'/'Data'/'Object1'/'tile_ston04.OZJ').read_bytes()[:24]);pfx[:4]=b'MUX\x02'
for label,color in (('LcBrIron',(.27,.22,.187)),):
 n=512; rng=np.random.default_rng(358121)
 y,x=np.ogrid[0:n,0:n]
 sheen=np.sin(x*.194+y*.076)*.075+np.sin(x*.822-y*.061)*.028+rng.normal(0,.034,(n,n))
 coarse=(.11*np.sin(x*.062+.9*np.sin(y*.08)))*np.sin(y*.060-x*.041)
 p=np.ones((n,n,4),np.float32)
 p[:,:,:3]=np.clip(np.array(color)[None,None,:]*(1+sheen+coarse)[:,:,None],.025,.95)
 m=bpy.data.images.new(label,n,n,alpha=False);m.colorspace_settings.name='Non-Color';m.pixels.foreach_set(np.ascontiguousarray(p).reshape(-1));m.file_format='JPEG'
 jpg=q/(label+'.jpg');m.filepath_raw=str(jpg);m.save();(q/(label+'.OZJ')).write_bytes(bytes(pfx)+jpg.read_bytes())
