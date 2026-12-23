
import bpy,hashlib,json,sys
import numpy as np
from pathlib import Path
q=Path(sys.argv[sys.argv.index('--')+1]); a=q.parent/'NativeFort-Bank-0158'; raw=a/'LcFortWall.jpg'
im=bpy.data.images.load(str(raw),check_existing=False);im.colorspace_settings.name='Non-Color'
w,h=im.size;assert (w,h)==(2048,2048)
p=np.empty(w*h*4,np.float32);im.pixels.foreach_get(p);p=p.reshape((h,w,4))
U,V=np.meshgrid(np.linspace(-1,1,w),np.linspace(-1,1,h))
blend=np.exp(-((U-.12)**2+(V+.02)**2)/.48)*.55
p[:,:,:3]*=(.78,.76,.76)
p[:,:,0]+=.047*blend;p[:,:,1]+=.019*blend;p[:,:,2]+=.009*blend;p[:,:,3]=1
m=bpy.data.images.new('North pier damp masonry',w,h,alpha=False);m.colorspace_settings.name='Non-Color'
m.pixels.foreach_set(np.ascontiguousarray(p).reshape(-1));m.file_format='JPEG'
img=q/'LcNorthPier.jpg';m.filepath_raw=str(img);m.save()
f=q/'LcNorthPier.OZJ';f.write_bytes((a/'LcFortWall.OZJ').read_bytes()[:24]+img.read_bytes())
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest().upper()
mf=q/'manifest.json';rows=[r for r in json.loads(mf.read_text()) if r['key']!='Object1/LcNorthPier.OZJ'];rows.append(dict(key='Object1/LcNorthPier.OZJ',before=None,before_sha=None,after=str(f),after_sha=sha(f)))
mf.write_text(json.dumps(rows,indent=2))
