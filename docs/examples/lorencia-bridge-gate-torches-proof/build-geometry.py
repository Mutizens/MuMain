"""Build the three exact approved preview files; never install into a game."""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest().upper()
def enc(data,e):
    state=0x5E;out=bytearray();key=bytes.fromhex('D17352F6D29ACB273EAF593137B3E7A2')
    for i,v in enumerate(data):
        z=(((v+state)&255)^key[i%16]) if e else (((v^key[i%16])-state)&255)
        out.append(z);state=(0x3D+(z if e else v))%256
    return bytes(out)
def models(data):
    off=42
    for i in range(struct.unpack_from('<h',data,36)[0]):
        v,n,u,f,j=struct.unpack_from('<5h',data,off); end=off+42+16*v+20*n+8*u+64*f
        yield data[off:end];off=end
    yield data[off:]
def reindex(c,i):return c[:8]+struct.pack('<h',i)+c[10:]
def model(data,meshes,rig):
    h=bytearray(data[:42]);struct.pack_into('<h',h,36,len(meshes));b=bytes(h)+b''.join(reindex(c,i) for i,c in enumerate(meshes))+rig
    assert list(models(b))[-1]==rig
    return b

def pack(fs,i,name):
 v=[];n=[];u=[];t=[]
 for f in fs:
  k=len(v);ids=(k,k+1,k+2,0)
  for j,(p,nn,uv) in enumerate(f):
   v.append(struct.pack('<h2x3f',0,*p));n.append(struct.pack('<h2x3fh2x',0,*nn,k+j));u.append(struct.pack('<2f',*uv))
  t.append(struct.pack('<Bx12h2x8fh2x',3,*(ids*3),*([0.0]*8),0))
 return struct.pack('<5h',len(v),len(n),len(u),len(t),i)+b''.join(v+n+u+t)+(name+'.jpg').encode().ljust(32,b'\0')

def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

args = arguments()
p, n = args.fixture.resolve(), args.output.resolve()
if n.exists() or n.is_relative_to(p) or (n.parent / "Main.exe").exists():
    raise ValueError("Output must be a new scratch directory outside the fixture and game.")
spec = json.loads(Path(__file__).with_name("pinned-inputs.json").read_text(encoding="utf-8"))
for name, signature in spec["geometryInputs"].items():
    if sha(p / name) != signature:
        raise ValueError(f"{name} does not match the paired preview fixture.")
n.mkdir()
# The three extra gateways already use the same arch mesh and skeleton as west.
west=(p/'Carriage03.bmd').read_bytes()
shared=(p/'StoneWall05.bmd').read_bytes()
*wc,wr=list(models(west)); *gc,gr=list(models(shared))
assert gr==wr
torches=[c for c in wc if c[-32:].startswith(b'LcWSTorch.jpg')]; assert torches
gout=n/'StoneWall05.bmd';gout.write_bytes(model(shared,[*gc,*torches],gr))
out=list(models(gout.read_bytes()));assert out[:len(gc)]==gc and out[-1]==gr
# Clone the approved positions in gate-local coordinates, then rotate to each gate's own axes.
a=enc((p/'EncTerrain1.obj').read_bytes(),False)
world=list(struct.iter_unpack('<h7f',a[4:]))
gates=[r for r in world if (r[0]==100 and abs(r[1]-11261)<.2 and abs(r[2]-12800)<.2) or r[0]==73]
assert len(gates)==4
anchors=[r for r in world if r[0]==130 and abs(r[-1]-.83)<.001]
assert len(anchors)==2
_,gx,gy,gz,_,_,angle,gs=next(r for r in gates if r[0]==100)
rad=math.radians(angle)
rel=[]
for _,x,y,z,*_ in anchors:
 x,y=x-gx,y-gy
 rel.append(((x*math.cos(rad)+y*math.sin(rad))/gs,(-x*math.sin(rad)+y*math.cos(rad))/gs,(z-gz)/gs))
new=[]
for _,x,y,z,rx,ry,r,scale in [r for r in gates if r[0]==73]:
 assert abs(rx)+abs(ry)<.001
 b=math.radians(r)
 for X,Y,Z in rel:
  new.append((130,x+scale*(X*math.cos(b)-Y*math.sin(b)),y+scale*(X*math.sin(b)+Y*math.cos(b)),z+Z*scale,0.,0.,0.,.83))
end=a[:2]+struct.pack('<H',len(world)+len(new))+a[4:]+b''.join(struct.pack('<h7f',*r) for r in new)
out=n/'EncTerrain1.obj';out.write_bytes(enc(end,True))
assert end[4:len(a)]==a[4:] and enc(out.read_bytes(),False)==end
# The stock bridge has two independent 64-triangle lamp baskets in its first mesh.
bridge=p/'Bridge01.bmd'
assert sha(bridge)=='B8872827CA63771B79E77CC91F9027D1AE3732B9FF903379FCCBE9E8BF82ADCC'
base=bridge.read_bytes();c,s,r=list(models(base))
bone=Vector(struct.unpack_from('<3f',r,38))
v,N,u,q,k=struct.unpack_from('<5h',c)
assert q==194
Q=10+16*v+20*N+8*u
verts=[Vector(struct.unpack_from('<3f',c,14+16*i))+bone for i in range(v)]
faces=[]
for i in range(66):
 j=Q+64*i
 faces.append(struct.unpack_from('<4h',c,j+2)[:c[j]])
wood=BVHTree.FromPolygons(verts,faces)
rail=struct.pack('<5h',v,N,u,66,k)+c[10:Q+66*64]+c[-32:]
print('rail outside',[[tuple(round(f,2) for f in hit) if hit else None
  for z in (16,26,38,50) if True for hit in [wood.ray_cast(Vector((140,y,z)),Vector((-1,0,0)),140)[0]]] for y in (-200,200)])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(p/'Torch.glb'))
torch=next(o for o in bpy.context.scene.objects if o.type=='MESH')
world_matrix=torch.matrix_world.copy()
# Remove the example masonry backer geometrically; the wall-torch bracket is kept.
bm=bmesh.new();bm.from_mesh(torch.data)
bad=[v for v in bm.verts if (world_matrix@v.co).y>.145]
bmesh.ops.delete(bm,geom=bad,context='VERTS')
bm.to_mesh(torch.data);bm.free()
dec=torch.modifiers.new('Bridge distance simplification','DECIMATE');dec.ratio=.42
deps=bpy.context.evaluated_depsgraph_get(); e=torch.evaluated_get(deps)
me=e.to_mesh();me.calc_loop_triangles();uv=me.uv_layers.active
all_faces=[];coords=[]
for Y in (-200,200):
 hits=[wood.ray_cast(Vector((140,Y,z)),Vector((-1,0,0)),140)[0] for z in (24,35,46)]
 assert all(h is not None for h in hits),hits
 plane=max(h.x for h in hits)
 tr=Matrix.Translation(Vector((plane+5.,Y,35.)))@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Scale(37.,4)@world_matrix
 trn=tr.to_3x3().inverted().transposed()
 top=[]
 for t in me.loop_triangles:
  face=[]
  for j,i in zip(t.loops,t.vertices):
   a=tr@me.vertices[i].co; normal=trn@me.corner_normals[j].vector;normal.normalize()
   U=uv.data[j].uv;face.append((a-bone,normal,(U.x,1-U.y)));top.append(a)
  if (face[1][0]-face[0][0]).cross(face[2][0]-face[0][0]).length>1e-5:all_faces.append(face)
  assert min(v[0].x+bone.x for v in face)>plane-2.0
 # The flame is rooted in the broad dark crown. Leave room for the common sprite's lift.
 peak=max(x.z for x in top)
 tip=[x for x in top if x.z>peak-3.0]
 coords.append([sum(x.x for x in tip)/len(tip),sum(x.y for x in tip)/len(tip),peak-1.6])
e.to_mesh_clear()
chunks=[pack(all_faces[i:i+10000],2+j,'LcWSTorch') for j,i in enumerate(range(0,len(all_faces),10000))]
f=n/'Bridge01.bmd';f.write_bytes(model(base,[rail,s,*chunks],r))
verified=list(models(f.read_bytes()));assert verified[0]==rail and verified[1]==s and verified[-1]==r
assert sum(x[0]==80 for x in world)==16
(n/'torch-tips.json').write_text(json.dumps(dict(bridge=coords,newGateLights=new),indent=2))
print('two old bridge bowls removed; paired torches added',len(all_faces),'triangles; flame tips',coords)
print('six gate emitters added; prior map records, rigs, deck and shadow unchanged')


for name, signature in spec["geometryOutputs"].items():
    if sha(n / name) != signature:
        raise RuntimeError(f"{name} does not match the tested asset.")
    print(name, signature)
