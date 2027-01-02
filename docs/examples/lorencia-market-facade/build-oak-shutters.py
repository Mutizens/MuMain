from pathlib import Path
import math, struct, sys
import bpy
import numpy as np
from mathutils import Vector
a=Path(sys.argv[sys.argv.index('--')+1]).resolve()
d=Path(sys.argv[sys.argv.index('--')+2]).resolve()
if d==a or d.is_relative_to(a) or a.is_relative_to(d):
    raise ValueError('Input and output directories must be separate')
out=d/'Data'/'Object1'
out.mkdir(parents=True,exist_ok=False)
names=('lcFacadeBeam.OZJ','lcHewnStone.OZJ')
for name in names: (out/name).write_bytes((a/name).read_bytes())
src=(a/'HouseWall04.bmd').read_bytes()
count,bones,actions=struct.unpack_from('<3h',src,36); assert (count,bones,actions)==(5,1,1)
p=42
for i in range(count):
    v,n,u,t,j=struct.unpack_from('<5h',src,p);p+=10+16*v+20*n+8*u+64*t+32
tr=[]
cx,cy=1.,14.
def tri(a,b,c,uv):
    v=[Vector(k) for k in (a,b,c)]
    n=(v[1]-v[0]).cross(v[2]-v[0])
    if n.length>1e-5: tr.append((v,tuple(n.normalized()),uv))
def rect(x0,y0,x1,y1,z,uv):
    a,b,c,d=(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)
    tri(a,b,c,uv[:3]);tri(a,c,d,[uv[0],uv[2],uv[3]])
def arch(t,rx,ry,z):
    return (cx+rx*math.cos(t),cy+ry*math.sin(t),z)
glass=0.0
UV=lambda p:(.029+.44*(p[0]-(cx-35))/70,.08+.84*(p[1]-(cy-39))/79)
for i in range(32):
    aa,bb=math.pi*i/32,math.pi*(i+1)/32
    u,v=arch(aa,35,39,29.3),arch(bb,35,39,29.3)
    c=(cx,cy,29.3)
    tri(c,u,v,[UV(c),UV(u),UV(v)])
a0,b0,c0,d0=(cx-35,cy-39,29.3),(cx+35,cy-39,29.3),(cx+35,cy,29.3),(cx-35,cy,29.3)
rect(cx-35,cy-39,cx+35,cy,29.3,[UV(i) for i in [a0,b0,c0,d0]])
glass=len(tr)
wood=[(.55,.14),(.76,.14),(.76,.85),(.55,.85)]
def rail(a,b,width):
    u=Vector(a);v=Vector(b);delta=v-u;delta.z=0;d0=delta.normalized();p=Vector((-d0.y,d0.x,0))*width/2
    pts=[u-p,v-p,v+p,u+p]
    tri(pts[0],pts[1],pts[2],wood[:3]);tri(pts[0],pts[2],pts[3],[wood[0],wood[2],wood[3]])
    for i in range(4):
      j=(i+1)%4; a,b=pts[i].copy(),pts[j].copy();a.z-=3;b.z-=3
      tri(a,b,pts[j],wood[:3]);tri(a,pts[j],pts[i],[wood[0],wood[2],wood[3]])
for i in range(24):
    rail(arch(math.pi*i/24,38,42,34.8),arch(math.pi*(i+1)/24,38,42,34.8),7)
for dx in (-38,38):
    rail((cx+dx,cy-41,34.8),(cx+dx,cy,34.8),7)
rail((cx-43,cy-42,36.4),(cx+43,cy-42,36.4),9)
rail((cx,cy-38,35.8),(cx,cy+35,35.8),5)
rail((cx-34,cy,35.8),(cx+34,cy,35.8),5)
# Planked oak shutters stand open; hinge sides sit against the timber jamb.
# A thinner brace on each side creates a readable highlight without filling the arch.
for side in (-1,1):
    for j in range(5):
      x0=cx+side*(42+10*j); x1=cx+side*(51+10*j)
      z0=33+(10*j)*.22; z1=33+(10*j+9)*.22
      w0=(x0,cy-38,z0);w1=(x1,cy-38,z1);w2=(x1,cy+35,z1);w3=(x0,cy+35,z0)
      su=[(.56+.037*j,.15),(.596+.037*j,.15),(.596+.037*j,.84),(.56+.037*j,.84)]
      ordered=[w0,w1,w2,w3] if side==1 else [w1,w0,w3,w2]
      tri(*ordered[:3],su[:3]);tri(ordered[0],ordered[2],ordered[3],[su[0],su[2],su[3]])
      ea,eb=Vector(w1),Vector(w2); ha,hb=ea.copy(),eb.copy();ha.z-=6;hb.z-=6
      tri(ha,hb,eb,su[:3]);tri(ha,eb,ea,[su[0],su[2],su[3]])
    for offset in (-22,23):
      rail((cx+side*42,cy+offset,35.6),(cx+side*94,cy+offset,47.0),5)
    rail((cx+side*48,cy-33,37.4),(cx+side*86,cy+26,45.3),6)
def pack(parts,idx):
    v=[];n=[];u=[];t=[]
    for pts,nn,ts in parts:
       k=len(v); ids=(k,k+1,k+2,0)
       for j,(pt,uv) in enumerate(zip(pts,ts)):
          assert -105<pt.x<107 and -43<pt.y<70 and 26<=pt.z<53
          v.append(struct.pack('<h2x3f',0,*pt)); n.append(struct.pack('<h2x3fh2x',0,*nn,k+j));u.append(struct.pack('<2f',*uv))
       t.append(struct.pack('<Bx12h2x8fh2x',3,*(ids*3),*([0.0]*8),0))
    return struct.pack('<5h',len(v),len(n),len(u),len(t),idx)+b''.join(v+n+u+t)+b'lcOakShutter.jpg'.ljust(32,b'\0')
head=bytearray(src[:42]);struct.pack_into('<h',head,36,6)
result=bytes(head)+src[42:p]+pack(tr,5)+src[p:]
assert result[42:p]==src[42:p] and result.endswith(src[p:])
(out/'HouseWall04.bmd').write_bytes(result)
m=2048
yy,xx=np.indices((m,m),np.float32)/m
rng=np.random.default_rng(59)
# The UV of the glass is in the left half, separate from aged frame timbers.
local_x=(xx-.029)/.44; local_y=(yy-.08)/.84
val=.68+.22*np.clip(1.-((local_x-.4)**2+(local_y-.4)**2)*2.,0,1)+.045*np.sin(52*xx+25*yy)+.019*np.sin(424*xx-573*yy)
l1=np.abs(((local_x*5+local_y*5+.05)%1)-.5)
l2=np.abs(((local_x*5-local_y*5+.05)%1)-.5)
lead=np.clip((np.minimum(l1,l2)-.018)*55,0,1)
light=val[:,:,None]*np.array([.78,.44,.17],np.float32)
dark=np.array([.095,.071,.04],np.float32)
glass_rgb=dark+lead[:,:,None]*(light-dark)
tim=.43+.038*np.cos(600*xx+7*np.sin(yy*11))+ .028*np.sin(48*yy+np.sin(29*xx))
wood_rgb=tim[:,:,None]*np.array([.94,.65,.39],np.float32)
grit=rng.standard_normal((m,m),dtype=np.float32)*.012
rgba=np.ones((m,m,4),np.float32)
rgba[:,:,:3]=np.clip(np.where((xx<.50)[:,:,None],glass_rgb,wood_rgb)+grit[:,:,None],0,1)
img=bpy.data.images.new('Lorencia amber lattice',m,m,alpha=False);img.colorspace_settings.name='Non-Color'
img.pixels.foreach_set(np.ascontiguousarray(rgba[::-1]).reshape(-1));img.file_format='JPEG'
jpg=d/'Lattice.jpg';img.filepath_raw=str(jpg);img.save()
prefix=bytearray((a/names[0]).read_bytes()[:24]);prefix[:4]=b'MUX\x02'
(out/'lcOakShutter.OZJ').write_bytes(bytes(prefix)+jpg.read_bytes())
print(f'Original structural/facade meshes and rig unchanged; {glass} amber glass triangles and {len(tr)-glass} carved frame triangles, 2048px texture; no dynamic light.')
