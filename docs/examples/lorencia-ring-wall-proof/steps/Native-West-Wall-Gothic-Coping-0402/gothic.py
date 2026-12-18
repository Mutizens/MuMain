from collections import defaultdict
from pathlib import Path
import bpy,hashlib,json,math,random,struct,sys
import numpy as np
from mathutils import Vector
t=Path(sys.argv[sys.argv.index('--')+1]); a=t/'Lorencia-From-Scratch-1508';s=a/'Native-West-Wall-0330';q=a/'Native-West-Wall-Gothic-Coping-0402'
b=(s/'Well01.bmd').read_bytes(); g=defaultdict(list); rng=random.Random(43496)
def parse(data):
 p=42
 for i in range(struct.unpack_from('<h',data,36)[0]):
  v,n,u,f,j=struct.unpack_from('<5h',data,p);z=p+42+16*v+20*n+8*u+64*f
  yield data[p:z];p=z
 yield data[p:]
trim,wall,rig=parse(b)
def uv(v,n,offset=0):
 x,y,z=v
 return ((y+offset)/155,z/146) if abs(n.x)>.55 else ((x+offset)/145,(y if abs(n.z)>.52 else z)/145)
def add(points,tag,off):
 n=(points[1]-points[0]).cross(points[2]-points[0])
 if n.length<.00001:return
 n.normalize();g[tag].append([(v,n,uv(v,n,off)) for v in points])
def ash(x,y,z,w,d,h,tag,off):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));o=bpy.context.object;o.scale=(w,d,h)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 for v in o.data.vertices:
  for i,s in enumerate((2.1,.60,1.1)):v.co[i]+=rng.uniform(-s,s)
 mod=o.modifiers.new('Chisel bevel','BEVEL');mod.width=2.8;mod.segments=2
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
 for f in m.loop_triangles:add([o.matrix_world@m.vertices[i].co for i in f.vertices],tag,off)
 e.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True)
# Flush chamfered plinth, then a short shoulder and a ridge of dressed stones.
def coping(x0,x1,section,off,distress):
 section=section[::-1]
 r=len(section)
 rings=[]
 for x in (x0,x1):
  ring=[]
  for j,(y,z) in enumerate(section):
   u=distress*(.47*math.sin(x*.139+j*2.7)+.33*math.sin(x*.033+j*1.1))
   ring.append(Vector((x,y+u,z+u)))
  rings.append(ring)
 l,h=rings
 for j in range(r):
  k=(j+1)%r
  add([l[j],l[k],h[k]],'LcWestCoping',off)
  add([l[j],h[k],h[j]],'LcWestCoping',off)
 for j in range(1,r-1):
  add([l[0],l[j+1],l[j]],'LcWestCoping',off)
  add([h[0],h[j],h[j+1]],'LcWestCoping',off)
coping(-150.4,149.4,[(-58,203.5),(-57,211),(-61,218),(-58,224),(16,224),(19,218),(15,211),(16,203.5)],7,.28)
edges=(-150.3,-113.5,-67.6,-22.0,12.0,65.0,106.8,149.3)
for i,(l,h) in enumerate(zip(edges,edges[1:])):
 g0=.9 if i else 0
 g1=1.0 if i<6 else 0
 coping(l+g0,h-g1,[(-55.5,222.5),(-57.9,228),(-51.5,232.3),(-26.5,239.3),(-19.1,240),(-13.0,238.7),(9.8,231.7),(15.1,227),(12.8,222.5)],34+i*82,1.3)
crown_count=len(g['LcWestCoping'])
# Keep all already-reviewed lower positions exact by advancing the old crack seed.
for repeat in range(3):
 for vertex in range(8):
  for spread in (2.1,.60,1.1):rng.uniform(-spread,spread)
for sign in (-1,1):
 for j in range(5):ash(-117+58*j,-56 if sign<0 else 41,14+(j%2)*2,54,12,22,'LcWestCoping',57+j*21)
 for j,(x,z,w) in enumerate(((-106,58,43),(-80,85,36),(-44,58,49),(15,111,49),(49,132,27),(93,58,35),(115,84,38))):
  ash(x,-55 if sign<0 else 39,z,w,11,20,'LcFortWall',17*j)

def arco(cx,side):
 y=50 if side>0 else -66
 def pt(x,z,dep):return Vector((cx+x,y+side*dep,z))
 def curve(t,outer):
  r=85.0
  z=r*math.sin(t*.92)
  return (r*math.cos(t*.92)-46.5+(13*(1-t**4) if outer else 0),119+z+(12*t**1.25 if outer else 0))
 def face(pts,tag,off,flip=False):
  if flip:pts=pts[::-1]
  for i in range(1,len(pts)-1):add([pts[0],pts[i],pts[i+1]],tag,off)
 for flank in (1,-1):
  for i in range(7):
   tt=[(i+.041)/7,(i+.959)/7]
   ring=[curve(tt[0],False),curve(tt[1],False),curve(tt[1],True),curve(tt[0],True)]
   base=[pt(flank*x,z,-7) for x,z in ring]
   mid=[pt(flank*x,z,1.8) for x,z in ring]
   c=sum(mid,Vector((0,0,0)))/4
   tip=[p+(c-p).normalized()*min(1.7,(c-p).length*.3)+Vector((0,side*2.7,0)) for p in mid]
   flip=(tip[1]-tip[0]).cross(tip[2]-tip[0]).y*side<0
   face(tip,'LcWestCoping',31*i+cx,flip)
   for k in range(4):
    j=(k+1)%4
    face([mid[k],mid[j],tip[j],tip[k]],'LcWestCoping',31*i+cx,not flip)
    face([base[k],base[j],mid[j],mid[k]],'LcWestCoping',31*i+cx,not flip)
  for i,z in enumerate((68.,84.,101.,117.)):
   ash(cx+flank*44,y,z,13.2,12.5,15.1,'LcWestCoping',cx+i*22)
 contour=[(38.5,64),(-38.5,64)]+[(-x,z) for x,z in [curve(i/8,False) for i in range(9)]]+[(x,z) for x,z in [curve(i/8,False) for i in reversed(range(8))]]
 p=[pt(x,z,-3) for x,z in contour]
 c=pt(0,115,-3)
 for i in range(len(p)):
  tri=[c,p[i],p[(i+1)%len(p)]]
  if (tri[1]-c).cross(tri[2]-c).y*side<0:tri.reverse()
  add(tri,'LcWestRecess',114)
 ash(cx,y,61,103,13,9,'LcWestCoping',cx)
 ash(cx,y,190.5,13,13.,21.,'LcWestCoping',cx)
for side in (-1,1):
 for x in (-65,65):arco(x,side)

def pack(fs,i,name):
 v=[];n=[];u=[];t=[]
 for f in fs:
  k=len(v);ids=(k,k+1,k+2,0)
  for j,(p,nn,uv) in enumerate(f):
   v.append(struct.pack('<h2x3f',0,*p));n.append(struct.pack('<h2x3fh2x',0,*nn,k+j));u.append(struct.pack('<2f',*uv))
  t.append(struct.pack('<Bx12h2x8fh2x',3,*(ids*3),*([0.0]*8),0))
 return struct.pack('<5h',len(v),len(n),len(u),len(t),i)+b''.join(v+n+u+t)+(name+'.jpg').encode().ljust(32,b'\0')
assert len(g['LcWestCoping'])>200
chunks=(pack(g['LcWestCoping'],0,'LcWestCoping'),wall,pack(g['LcFortWall'],2,'LcFortWall'),pack(g['LcWestRecess'],3,'LcWestRecess'))
hdr=bytearray(b[:42]);struct.pack_into('<h',hdr,36,4)
dest=q/'Well01.bmd';dest.write_bytes(bytes(hdr)+b''.join(chunks)+rig)
assert tuple(parse(dest.read_bytes()))==(*chunks,rig)
p=[v for ts in g.values() for tri in ts for v,n,u in tri];bounds=[(min(v),max(v)) for v in zip(*p)]
assert bounds[0][0]>-153 and bounds[0][1]<153 and bounds[2][1]<269,bounds
im0=a/'Native-Bridge-Slate-0255'/'stone_tiles_02.jpg';assert hashlib.md5(im0.read_bytes()).hexdigest()=='2e724b32ab8dd4db86f829cda244e567'
im=bpy.data.images.load(str(im0),check_existing=False);im.colorspace_settings.name='Non-Color'
h,w=im.size;assert (w,h)==(2048,2048)
p=np.empty(w*h*4,np.float32);im.pixels.foreach_get(p);p=p.reshape((h,w,4));gray=p[:,:,0]*.30+p[:,:,1]*.59+p[:,:,2]*.11
p[:,:,:3]=(p[:,:,:3]*.49+gray[:,:,None]*.51)*(.78,.76,.72);p[:,:,3]=1
m=bpy.data.images.new('West wall limestone cap',w,h,alpha=False);m.colorspace_settings.name='Non-Color'
m.pixels.foreach_set(np.ascontiguousarray(p).reshape(-1));m.file_format='JPEG'
img=q/'LcWestCoping.jpg';m.filepath_raw=str(img);m.save()
f=q/'LcWestCoping.OZJ';f.write_bytes((s/'LcFortWall.OZJ').read_bytes()[:24]+img.read_bytes())
p[:,:,:3]*=(.41,.41,.42)
m.pixels.foreach_set(np.ascontiguousarray(p).reshape(-1)); m.filepath_raw=str(q/'LcWestRecess.jpg');m.save()
dark=q/'LcWestRecess.OZJ';dark.write_bytes(f.read_bytes()[:24]+(q/'LcWestRecess.jpg').read_bytes())
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest().upper()
rows=[r for r in json.loads((s/'manifest.json').read_text()) if r['key']!='Object1/LcFortTrim.OZJ']
r=next(r for r in rows if r['key']=='Object1/Well01.bmd');r['after']=str(dest);r['after_sha']=sha(dest)
rows.append(dict(key='Object1/LcWestCoping.OZJ',before=None,before_sha=None,after=str(f),after_sha=sha(f)))
rows.append(dict(key='Object1/LcWestRecess.OZJ',before=None,before_sha=None,after=str(dark),after_sha=sha(dark)))
(q/'manifest.json').write_text(json.dumps(rows,indent=2))
(q/'art-proof.json').write_text(json.dumps(dict(bounds=bounds,added_coping_and_relief={k:len(v) for k,v in g.items()}, original_body_and_rig_exact=True,existing_placement='Native-West-Wall-0330',stone_source='https://polyhaven.com/a/stone_tiles_02'),indent=2))
print('New planar cap UV and real relief',bounds,{k:len(v) for k,v in g.items()})
