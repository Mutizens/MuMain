import bpy,sys,struct,math
from pathlib import Path
import numpy as np
from mathutils import Vector
p=Path(sys.argv[sys.argv.index('--')+1]).resolve()
d=Path(sys.argv[sys.argv.index('--')+2]).resolve()
origin=p
out=d/'Data'/'Object1'
if d==origin or d.is_relative_to(origin) or origin.is_relative_to(d):
    raise ValueError('Input and output directories must be separate')
for name in ('HouseWall01.bmd','HouseWall04.bmd','tile_wood01.OZJ'):
    if not (origin/name).is_file():
        raise FileNotFoundError(origin/name)
out.mkdir(parents=True,exist_ok=False)
for name,edges in [('HouseWall01',(120.1,320.2)),('HouseWall04',(-115.6,120.0))]:
 o=(origin/(name+'.bmd')).read_bytes(); assert struct.unpack_from('<3h',o,36)==(3,1,1)
 i=42; meshes=[]
 for idx in range(3):
  v,n,u,t,j=struct.unpack_from('<5h',o,i)
  end=i+10+16*v+20*n+8*u+64*t+32;meshes.append(o[i:end]);i=end
 rig=o[i:]
 assert meshes[0][-32:].split(b'\0')[0]==b'tile_wood01.jpg'
 authored=[meshes[0][:-32]+b'lcHewnStone.jpg'.ljust(32,b'\0'),*meshes[1:]]
 mn,mx=edges
 items=[]
 def triangle(p,uv):
  n=(p[1]-p[0]).cross(p[2]-p[0])
  if n.length<.0001:return
  items.append((p,tuple(n.normalized()),uv))
 def quad(P,a,b,c,d,uv):triangle([P[i] for i in [a,b,c]],uv[:3]);triangle([P[i] for i in [a,c,d]],[uv[0],uv[2],uv[3]])
 def timber(x0,y0,x1,y1,w,phase):
  A=Vector((x0,y0));B=Vector((x1,y1)); tangent=(B-A).normalized();d0=Vector((-tangent.y,tangent.x))
  L=(B-A).length
  P=[]
  for a in [A,B]:
   for w0,z in [(-.5,26.8),(.5,26.8),(.5,31.0),(.35,33.),(-.35,33.),(-.5,31.0)]:
    q=a+d0*(w*w0)
    P.append(Vector((q.x,q.y,z)))
  uv=[(.07,phase),(.29,phase),(.29,min(.98,phase+L/245)),(.07,min(.98,phase+L/245))]
  for k in range(6):
    j=(k+1)%6;quad(P,k,j,j+6,k+6,uv)
  for off in [0,6]:
    for j in range(1,5):
     ids=(off,off+j,off+j+1) if off else (off,off+j+1,off+j)
     triangle([P[k] for k in ids],[(.65,.42),(.76,.42),(.76,.55)])
 if name=='HouseWall01':
  timber(mn+3,102,mx-3,102,12,.04)
  timber(mn+5,-55,mx-5,-55,13,.08)
  timber(mn+10,-55,mn+10,102,14,.12)
  timber(mx-10,-55,mx-10,102,14,.04)
  timber(mn+14,9,mn+75,95,10,.12)
  timber(mx-16,9,mx-74,95,10,.23)
 else:
  # Corner bay: keep two solid studs and the low lintel out of the doorway.
  timber(-87,102,116,102,13,.05)
  timber(-87,-55,116,-55,13,.05)
  timber(-83,-55,-83,102,14,.12)
  timber(109,-55,109,102,14,.19)
  timber(-81,23,-20,96,10,.20)
  timber(104,23,46,96,10,.24)
 timber_count=len(items)
 # The stock base-board front covers local y=-137..-63.5 at z=37;
 # build the three stone courses on this solid forward face, not on the facade above it.
 for start,end in ([(mn+5,mx-5)] if name=='HouseWall01' else [(-124,117)]):
  for row in range(3):
   if row==0:
    # Thin mortar skin fills the joints behind the very shallow cut stones.
    uv=[(.005,.003),(.06,.003),(.06,.006),(.005,.006)]
    P=[Vector((start,-134,37.14)),Vector((end,-134,37.14)),Vector((end,-63.9,37.14)),Vector((start,-63.9,37.14))]
    quad(P,0,1,2,3,uv)
   count=max(1,round((end-start)/(36 if row==1 else 28)))
   for j in range(count):
    phase=(row%2)*.36; left=max(start,start+(end-start)*(j-phase)/count); lo=left+.37
    right=end if j+1==count else start+(end-start)*(j+1-phase)/count; hi=right-.37
    bottom=-132+row*22.2+0.36
    top=bottom+(21.0 if row<2 else 21.8)
    rim=[(lo+1,bottom),(hi-1,bottom),(hi,bottom+1),(hi,top-1),
         (hi-1,top),(lo+1,top),(lo,top-1),(lo,bottom+1)]
    center=Vector(((lo+hi)/2,(bottom+top)/2))
    back=[Vector((x,y,37.18)) for x,y in rim]
    front=[Vector((*(center+(Vector((x,y))-center)*.94),38.65+(j%3)*.14)) for x,y in rim]
    UV=[(.08+(j%4)*.21+(x-lo)*.0042,.06+(row%3)*.31+(y-bottom)*.0068) for x,y in rim]
    for k in range(8):
     p0=(k+1)%8
     triangle([back[k],back[p0],front[p0]],[UV[k],UV[p0],UV[p0]])
     triangle([back[k],front[p0],front[k]],[UV[k],UV[p0],UV[k]])
    for k in range(1,7):triangle([front[0],front[k],front[k+1]],[UV[0],UV[k],UV[k+1]])

 encoded=[]
 for batch,tex,tag in [(items[:timber_count],b"lcFacadeBeam.jpg",3),(items[timber_count:],b"lcHewnStone.jpg",4)]:
  V=[];N=[];U=[];P=[]
  for pts,nn,ts in batch:
   k=len(V);ids=(k,k+1,k+2,0)
   for j,((x,y,z),uv) in enumerate(zip(pts,ts)):
    assert ((mn-2<x<mx+2 and -64<y<109 and 26<z<34) if tag==3 else (mn-11<x<mx+2 and -135<y<-62 and 36<z<41))
    V.append(struct.pack('<h2x3f',0,x,y,z));N.append(struct.pack('<h2x3fh2x',0,*nn,k+j));U.append(struct.pack('<2f',*uv))
   P.append(struct.pack('<Bx12h2x8fh2x',3,*(ids*3),*([0.0]*8),0))
  encoded.append(struct.pack('<5h',len(V),len(N),len(U),len(P),tag)+b''.join(V+N+U+P)+tex.ljust(32,b'\0'))
 head=bytearray(o[:42]);struct.pack_into('<h',head,36,5)
 result=bytes(head)+b''.join(authored)+b''.join(encoded)+rig
 assert result.endswith(rig) and authored[1:]==meshes[1:] and authored[0][:-32]==meshes[0][:-32]
 (out/(name+'.bmd')).write_bytes(result)
 print(f'{name}: {len(items)} new timber and stone triangles; original structural geometry/openings/rig retained')
N=2048;y,x=np.indices((N,N),np.float32)/N;r=np.random.default_rng(6324)
def field(h,w):
 a=r.standard_normal((h,w),dtype=np.float32);fy,fx=y*h,x*w;i,j=fy.astype(np.int32),fx.astype(np.int32);fy-=i;fx-=j
 fy=fy*fy*(3-2*fy);fx=fx*fx*(3-2*fx)
 return sum(a[(i+k)%h,(j+l)%w]*(fy if k else (1-fy))*(fx if l else (1-fx)) for k in range(2) for l in range(2))
large,mid,fine=field(8,9),field(61,74),field(240,302)
row=np.floor(y*6).astype(int); colgate=(x*4+row%2*.5); column=np.floor(colgate).astype(int)%4
u=colgate%1;v=(y*6)%1;vv=np.minimum(v,1-v);uu=np.minimum(u,1-u)
edge=np.minimum(vv,uu)+.013*mid
stoneI=r.uniform(-14,14,(6,4))[row,column];bevel=np.clip((edge-.008)/.05,0,1.0)
light=np.clip((.083-v)*11,0,1)*8
stone=75+10*large+14*mid+9*fine+bevel*(19+stoneI)+light
moss=np.clip(.5*large+.72*mid-.85,0,1.65)*np.clip(.31-v,0,.2)
stoneRgb=stone[:,:,None]*np.array([1.13,1.026,.883],np.float32)+moss[:,:,None]*np.array([-18,-4,-27],np.float32)
warp=field(32,251); old=field(11,38)
wood=67+9*old+4*fine+6*warp+8*np.sin(2*math.pi*(x*47+.53*large+.065*mid))
woodRgb=wood[:,:,None]*np.array([1.36,1.02,.715],np.float32)
for name,rgb in [('lcHewnStone',stoneRgb),('lcFacadeBeam',woodRgb)]:
 rgba=np.ones((N,N,4),np.float32);rgba[:,:,:3]=np.clip(rgb/255.,0,1)
 image=bpy.data.images.new(name,N,N,alpha=False); image.colorspace_settings.name='Non-Color'
 image.pixels.foreach_set(np.ascontiguousarray(rgba).reshape(-1));image.file_format='JPEG'
 img=d/(name+'.jpg');image.filepath_raw=str(img);image.save()
 h=bytearray((origin/'tile_wood01.OZJ').read_bytes()[:24]);h[:4]=b'MUX\x02'
 (out/(name+'.OZJ')).write_bytes(bytes(h)+img.read_bytes())
