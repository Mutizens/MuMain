"""Reproduce the approved ring-wall infill from the pinned integrated art fixture."""
import argparse
import hashlib
import random
import struct
import sys
from collections import defaultdict
from pathlib import Path

import bpy
from mathutils import Vector

def digest(data):
    return hashlib.sha256(data).hexdigest().upper()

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

def pack(fs,i,name):
 v=[];n=[];u=[];t=[]
 for f in fs:
  k=len(v);ids=(k,k+1,k+2,0)
  for j,(p,nn,uv) in enumerate(f):
   v.append(struct.pack('<h2x3f',0,*p));n.append(struct.pack('<h2x3fh2x',0,*nn,k+j));u.append(struct.pack('<2f',*uv))
  t.append(struct.pack('<Bx12h2x8fh2x',3,*(ids*3),*([0.0]*8),0))
 return struct.pack('<5h',len(v),len(n),len(u),len(t),i)+b''.join(v+n+u+t)+(name+'.jpg').encode().ljust(32,b'\0')

def arrays(c):
 v,n,u,q,j=struct.unpack_from('<5h',c)
 off=10+16*v+20*n+8*u
 P=[Vector(struct.unpack_from('<3f',c,14+16*i)) for i in range(v)]
 return v,n,u,q,j,off,P
def trim(c,shift):
 v,n,u,q,j,off,P=arrays(c)
 fs=[]
 for i in range(q):
  at=off+64*i
  f=struct.unpack_from('<4h',c,at+2)[:c[at]]
  z=[(P[x]-shift).z for x in f]
  # Angular arch-edge course only; preserve the crown, base and structural wall body.
  if min(z)>48 and max(z)<202:continue
  fs.append(c[at:at+64])
 assert len(fs)<q-180 and len(fs)>1000,(q,len(fs))
 return struct.pack('<5h',v,n,u,len(fs),j)+c[10:off]+b''.join(fs)+c[-32:]
def infill(shift,seed):
 global g, rng
 g=defaultdict(list);rng=random.Random(seed)
 rnd=random.Random(seed)
 for side in (-1,1):
  y=-59 if side==-1 else 40
  for row,(lo,hi) in enumerate(((45,64),(64,83),(83,103),(103,123),(123,143),(143,163),(163,181),(181,197))):
   x=-126+rnd.uniform(1,9)
   count=0
   while x<113:
    w=min(rnd.uniform(40,61),125-x)
    if w<14:break
    ash(x+w*.5,y+rnd.uniform(-1.6,1.6),(lo+hi)*.5+rnd.uniform(-.6,.6),w-2,rnd.uniform(4.0,9.0),hi-lo-1.6,
        'LcNorthBase' if (row+count)%7==0 else 'LcNorthAsh',row*27+count*32)
    x+=w;count+=1
 return {tag:[[(v+shift,n,u) for v,n,u in tri] for tri in group] for tag,group in g.items()}


# name, wall mesh, first trim mesh, before and after SHA-256
FIXTURES = (
    ('Well01.bmd', 0, 2,
     'E40C3AD29FC1AD11759E8F8003B631ACBDAA8E22FD118791DA790C267A41B09A',
     'FA2E4BF3574FBC183159C4C8E785BE86A09B255F9F0ED72FC59DC691809F73B8'),
    ('StoneMuWall04.bmd', 0, 3,
     '6ABB6333A945F0B7D7BC2D9F0716635D6F45FBCFC61A264E29577506150771D0',
     '8C9E61F2F69B1E79384561C7954A1F5B5F98E25ED8FEBDCEC17F143811FAF16B'),
    ('Carriage03.bmd', 13, 16,
     'E16B944448B86C39D93BCE8A9248DD75E49F7BC345DEC3BA08FDD34E087397A7',
     'CC4F5953C7E28458408F80B146CFDA46F8791C5ADE17EBD3E94299F040A27630'),
)

def infill_model(raw, wall, first_trim, origin):
    *chunks, rig = models(raw)
    shift = arrays(chunks[wall])[-1][0] - origin
    assert arrays(chunks[first_trim])[3] == 1512
    assert chunks[first_trim + 1][-32:].startswith(b'LcWestRecess')
    output, untouched = [], []
    for i, chunk in enumerate(chunks):
        if i in (first_trim, first_trim + 1):
            continue
        if i == wall:
            output.append(trim(chunk, shift))
        else:
            untouched.append((len(output), chunk))
            output.append(chunk)
    for tag, faces in infill(shift, 18592 + wall).items():
        output.append(pack(faces, len(output), tag))
    result = model(raw, output, rig)
    reread = list(models(result))
    assert reread[-1] == rig
    for i, chunk in untouched:
        assert reread[i][:8] == chunk[:8] and reread[i][10:] == chunk[10:]
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path, help='Directory with the three reference fixture BMDs')
    parser.add_argument('output', type=Path, help='New directory for generated files')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    fixture, output = args.fixture.resolve(), args.output.resolve()
    if output.exists() or output.is_relative_to(fixture):
        parser.error('Output must be a new directory outside the input fixture')
    inputs = []
    for name, wall, first_trim, before_sha, after_sha in FIXTURES:
        raw = (fixture / name).read_bytes()
        if digest(raw) != before_sha:
            parser.error(f'{name} does not match the integrated before fixture')
        inputs.append((name, raw, wall, first_trim, after_sha))
    origin = arrays(next(models(inputs[0][1])))[-1][0]
    generated = {}
    for name, raw, wall, first_trim, after_sha in inputs:
        result = infill_model(raw, wall, first_trim, origin)
        if digest(result) != after_sha:
            raise RuntimeError(f'{name} differs from the approved after fixture')
        generated[name] = result
    output.mkdir()
    for name, result in generated.items():
        (output / name).write_bytes(result)
        print(f'{name}: {digest(result)}')

if __name__ == '__main__':
    main()