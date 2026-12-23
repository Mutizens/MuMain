import bpy,sys,struct,math,json,hashlib
import numpy as np
from pathlib import Path
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(sys.argv[sys.argv.index('--')+1]); a=root/'Lorencia-From-Scratch-1508'/'NativeFort-Bank-0158'; src=a.parent/'Samlet-PolyHaven-Fort-0139'; stock=root/'MuMain-Lorencia-Paving-ExactAB-20261217'/'Data'/'Object1'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(src/'modular_fort_01_2k.gltf'));bpy.context.view_layer.update()
objs={o.name.removeprefix('modular_fort_01_'):o for o in bpy.context.scene.objects if o.type=='MESH'}
def normmesh(o):
 m=o.data; raw=[o.matrix_world@v.co for v in m.vertices]
 bx,by,bz=[(min(q),max(q)) for q in zip(*raw)]
 x0=sum(by)/2;y0=sum(bx)/2
 return m,[Vector((w.y-x0,-w.x+y0,w.z)) for w in raw], (by[1]-by[0],bx[1]-bx[0],bz[0],bz[1])
def read_bmd(p):
 raw=p.read_bytes(); cnt,bones,acts=struct.unpack_from('<3h',raw,36);o=42;chunks=[]
 for i in range(cnt):
  v,n,u,t,j=struct.unpack_from('<5h',raw,o);end=o+42+16*v+20*n+8*u+64*t;chunks.append(raw[o:end]);o=end
 return raw[:42],chunks,raw[o:],bones,acts
def encode(faces,tag,idx):
 v=[];n=[];u=[];t=[]
 for face in faces:
  a=len(v)
  for j,(pt,N,U) in enumerate(face):
   v.append(struct.pack('<h2x3f',0,*pt));n.append(struct.pack('<h2x3fh2x',0,*N,a+j));u.append(struct.pack('<2f',*U))
  ids=(a,a+1,a+2,0);t.append(struct.pack('<Bx12h2x8fh2x',3,*(ids*3),*([0.0]*8),0))
 assert len(v)<32767
 return struct.pack('<5h',len(v),len(n),len(u),len(t),idx)+b''.join(v+n+u+t)+(tag+'.jpg').encode().ljust(32,b'\0')
def reidx(b,i): return b[:8]+struct.pack('<h',i)+b[10:]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
mat_map={name:f'LcFort{name.title()}' for name in ('trim','wall','plaster')}
alltags=set();manifest=[]
for k,part in enumerate(('wall_thin_gate_01','wall_thin_straight_03','wall_thin_straight_04','wall_thin_straight_04'),1):
 f=stock/f'StoneMuWall0{k}.bmd'; header,old,rig,bones,acts=read_bmd(f)
 bone=struct.unpack_from('<3f',rig,38)
 print('stock',k,bones,acts,bone,[x[-32:].split(b'\0')[0].decode('ascii','replace') for x in old],flush=True)
 o=objs[part];m,v,dim=normmesh(o);w,d,z0,z1=dim
 rawd=BVHTree.FromPolygons(v,[tuple(q.vertices) for q in m.polygons])
 def clear(x,z):
  return rawd.ray_cast(Vector((x,-d-1,z)),Vector((0,1,0)),2*d+2)[0] is None
 half=w/2
 if k==1:
  gaps=[]
  for i in range(-200,201):
   x=i*half/200
   if -half*.8<x<half*.8 and all(clear(x,z) for z in (.45,1.35,2.4)):gaps.append(x)
  assert gaps and min(gaps)<0<max(gaps),('gate clear',gaps[:10],dim)
  opening=min(-min(gaps),max(gaps))*.96
  assert .70<opening<half-0.1,(opening,dim)
  print('gate original half clearance',opening,flush=True)
  def across(x):
   if abs(x)<=opening:return x*193/opening
   return math.copysign(193+(abs(x)-opening)*(300.3-193)/(half-opening),x)
 else:
  width=100.25 if k==2 else 300.45
  across=lambda x:x*width/w
 def mappt(p):
  return Vector((across(p.x)-bone[0], p.y*(105 if k==1 else 120)/d-bone[1],(p.z-z0)*(307 if k==1 else 286)/(z1-z0)-30-bone[2]))
 m.calc_loop_triangles(); groups=defaultdict(list)
 for tri in m.loop_triangles:
  name=m.materials[tri.material_index].name.lower()
  tag=next((val for token,val in mat_map.items() if token in name),None)
  assert tag is not None,name
  fvs=[mappt(v[m.loops[l].vertex_index]) for l in tri.loops]
  n=(fvs[1]-fvs[0]).cross(fvs[2]-fvs[0])
  if n.length<.00001:continue
  uv=m.uv_layers.active.data
  groups[tag].append([(tuple(p),tuple(n.normalized()),tuple(uv[l].uv)) for p,l in zip(fvs,tri.loops)])
 # Add a continuous outer foundation beneath the masonry, never in the passage.
 # Keep identical endpoints on serial wall modules; vary the stones between.
 wmod={1:300.3,2:50.125,3:150.225,4:150.225}[k]
 profiles=[(-47,-9),(-79,-29),(-119,-82),(-160,-151),(-192,-230),(-204,-320)]
 spans=((-wmod,-201),(201,wmod)) if k==1 else ((-wmod,wmod),)
 for lo,hi in spans:
  seg=max(4,math.ceil((hi-lo)/25))
  def point(i,j):
   x=lo+(hi-lo)*i/seg; yy,zz=profiles[j]
   wobble=math.sin(math.pi*i/seg)*math.sin(1.7*i+.83*j)*min(9,3+1.4*j)
   return Vector((x-bone[0],yy+wobble-bone[1],zz+wobble*.64-bone[2]))
  for i in range(seg):
   for j in range(len(profiles)-1):
    for ids in (((i,j),(i,j+1),(i+1,j+1)),((i,j),(i+1,j+1),(i+1,j))):
     pts=[point(h,l) for h,l in ids];n=(pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
     if n.y>0:pts.reverse();n=-n
     groups['LcFortWall'].append([(tuple(p),tuple(n),((p.x+bone[0])/280,(p.z+bone[2]-.5*(p.y+bone[1]))/225)) for p in pts])
 meshes=[]
 for tag,faces in sorted(groups.items()):
  alltags.add(tag)
  for i in range(0,len(faces),8000):meshes.append(encode(faces[i:i+8000],tag,0))
 if k==4:meshes.insert(2,old[2])
 assert 0<len(meshes)<=50
 if k==4:assert meshes[2]==old[2]
 hdr=bytearray(header);struct.pack_into('<h',hdr,36,len(meshes));(a/f.name).write_bytes(bytes(hdr)+b''.join(reidx(x,i) for i,x in enumerate(meshes))+rig)
 _,out,rr,_,_=read_bmd(a/f.name);assert rr==rig and len(out)==len(meshes)
 if k==4:assert out[2][:8]+out[2][10:]==old[2][:8]+old[2][10:]
 manifest.append(dict(key='Object1/'+f.name,before=str(f),before_sha=sha(f),after=str(a/f.name),after_sha=sha(a/f.name)))
 print('staged',k,part,dim,len(meshes),{g:len(v) for g,v in groups.items()},flush=True)
prefix=bytearray((stock/'tile_ston04.OZJ').read_bytes()[:24]);prefix[:4]=b'MUX\x02'
for tag in sorted(alltags):
 token=tag.removeprefix('LcFort').lower()
 im=bpy.data.images.load(str(src/'textures'/f'modular_fort_01_{token}_diff_2k.jpg'),check_existing=False);im.colorspace_settings.name='Non-Color'
 assert tuple(im.size)==(2048,2048)
 px=np.empty(2048*2048*4,np.float32);im.pixels.foreach_get(px);px=px.reshape((2048,2048,4));px[:,:,:3]*=(.78,.78,.74);px[:,:,3]=1
 tex=bpy.data.images.new(tag,2048,2048,alpha=False);tex.colorspace_settings.name='Non-Color';tex.pixels.foreach_set(np.ascontiguousarray(px).reshape(-1));tex.file_format='JPEG'
 jpg=a/(tag+'.jpg');tex.filepath_raw=str(jpg);tex.save();q=a/(tag+'.OZJ');q.write_bytes(bytes(prefix)+jpg.read_bytes())
 manifest.append(dict(key='Object1/'+q.name,before=None,before_sha=None,after=str(q),after_sha=sha(q)))
(a/'manifest.json').write_text(json.dumps(manifest,indent=2))
