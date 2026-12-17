from pathlib import Path
import math, struct, sys, hashlib
import bpy
import numpy as np

source, dest = [Path(p) for p in sys.argv[sys.argv.index('--')+1:]]
out = dest/'Data'/'Object1'
out.mkdir(parents=True, exist_ok=True)
stock=(source/'StoneMuWall01.bmd').read_bytes()
assert hashlib.sha256(stock).hexdigest()=='b689bb0eea842b5c3fcbeecc02040c0091cedda1e83682da8669d56cb49a1037'
size=2048
yy,xx=np.indices((size,size),dtype=np.float32)/size
def tile_noise(rng,n,ny=None):
    a=rng.standard_normal((ny or n,n),dtype=np.float32)
    y=yy*a.shape[0]; x=xx*n
    i,j=y.astype(np.int32),x.astype(np.int32)
    y-=i; x-=j
    y=y*y*(3-2*y);x=x*x*(3-2*x)
    return sum(a[(i+k)%a.shape[0],(j+l)%n]*(y if k else (1-y))*(x if l else (1-x)) for k in range(2) for l in range(2))
def stone(name,seed,warmth,courses):
    rng=np.random.default_rng(seed)
    q=tile_noise(rng,5); f=tile_noise(rng,42); flake=tile_noise(rng,137)
    micro=tile_noise(rng,472)
    warp=.0083*tile_noise(rng,10,19)+.0018*f+.0005*flake
    U=(xx+warp)%1
    V=(yy+.0035*tile_noise(rng,13,12)+.0012*f+.0006*flake)%1
    shade=np.zeros_like(xx)
    details=np.zeros_like(xx)
    weights=rng.uniform(.75,1.30,courses); cuts=np.r_[0,np.cumsum(weights/weights.sum())];cuts[-1]=1
    for row,(lo,hi) in enumerate(zip(cuts[:-1],cuts[1:])):
        weights=rng.uniform(.51,1.7,4+(row%3==0)); cols=np.r_[0,np.cumsum(weights/weights.sum())];cols[-1]=1
        rotated=(U+(row*.173+rng.uniform(-.05,.05)))%1
        for a,b in zip(cols[:-1],cols[1:]):
            mask=(V>=lo)&(V<hi)&(rotated>=a)&(rotated<b)
            h=V[mask]-lo; w=rotated[mask]-a
            d1=np.minimum(w,b-a-w);d2=np.minimum(h,hi-lo-h)
            edge=np.minimum(np.minimum(d1,d2),(.58+rng.uniform(-.05,.05))*(d1+d2-.008))
            shoulder=np.clip((edge-.0012)/.0052,0,1)
            facing=np.where(d1<d2,np.where(w<(b-a)/2,1,-1),np.where(h<(hi-lo)/2,.72,-.82))
            seam=96+5*f[mask]+7*flake[mask]
            face=142+rng.uniform(-13,15)+6.7*q[mask]+6*f[mask]+5.5*flake[mask]+3.0*micro[mask]
            shade[mask]=seam+(face-seam)*shoulder+12*facing*np.exp(-((edge-.005)/.0045)**2)
            details[mask]=shoulder
    moisture=np.clip(-tile_noise(rng,8,7)-.45,0,1.4)*details
    shade-=14*moisture
    age=tile_noise(rng,9,7)
    veins=tile_noise(rng,31,11)
    specks=tile_noise(rng,101,96)
    pits=np.clip((-.7-specks)*1.6,0,1.5)*np.clip(-age+.7,0,1.0)*details
    buff=np.clip(age+.25,0,1.5)*details
    stains=np.clip(-age+.32+veins*.5,0,1.5)*details
    moss=np.clip((-age*.7-veins*.45-.38)*1.4,0,1.4)*details
    grain=10*age+5*veins+2.6*specks
    shade=shade+grain-10*pits-7*stains
    rgb=shade[:,:,None]*np.array([1.092+warmth,1.036,.883],dtype=np.float32)
    rgb+=buff[:,:,None]*np.array([12,7,0],dtype=np.float32)
    rgb+=stains[:,:,None]*np.array([-10,-12,-12],dtype=np.float32)
    rgb+=moss[:,:,None]*np.array([-8,-1,-13],dtype=np.float32)
    pix=np.ones((size,size,4),dtype=np.float32);pix[:,:,:3]=np.clip(rgb/255,0,1)
    pic=bpy.data.images.new(name,size,size,alpha=False);pic.colorspace_settings.name='Non-Color'
    pic.pixels.foreach_set(np.ascontiguousarray(pix[::-1]).reshape(-1))
    pic.file_format='JPEG'; jpeg=dest/(name+'.jpg');pic.filepath_raw=str(jpeg);pic.save()
    blob=jpeg.read_bytes()
    assert blob[:2]==b'\xff\xd8'
    header=bytearray((source/'c_wall04.OZJ').read_bytes()[:24]);header[:4]=b'MUX\x02'
    (out/(name+'.OZJ')).write_bytes(header+blob)
    bpy.data.images.remove(pic)

names=['gateAsh1','gateAsh2','gateAsh3']
for label,seed,tint,rows in zip(names,[942604,383060,883082],[.012,.025,.001],[7,7,6]):
    stone(label,seed,tint,rows)

# Stock positions, normals, mesh and triangle topology, rig, bridge, paving
# and trigger-relevant geometry are left unchanged; remap just the wall UVs.
model=bytearray(stock[:42])
n=42
for i in range(struct.unpack_from('<h',stock,36)[0]):
    v,a,u,t,m=struct.unpack_from('<5h',stock,n)
    start=n+10
    uv=start+16*v+20*a
    tri=uv+8*u
    tex=tri+64*t
    end=tex+32
    if i>=3:
       model+=stock[n:end]
    else:
       model+=struct.pack('<5h',v,a,t*3,t,m)+stock[start:uv]
       triangles=bytearray(stock[tri:tex])
       for face in range(t):
          j=face*64
          assert triangles[j]==3
          ids=struct.unpack_from('<3h',triangles,j+2)
          p=np.array([struct.unpack_from('<3f',stock,start+16*k+4) for k in ids])
          axis=np.argmax(np.abs(np.cross(p[1]-p[0],p[2]-p[0])))
          for x,y,z in p:
             uvx=(x if axis!=0 else y)/350+.13*i
             uvy=-(z if axis!=2 else y)/350+.07*i
             model+=struct.pack('<ff',uvx,uvy)
          struct.pack_into('<3h',triangles,j+18,face*3,face*3+1,face*3+2)
       model+=triangles+(names[i]+'.jpg').encode().ljust(32,b'\0')
    n=end
model+=stock[n:]
(out/'StoneMuWall01.bmd').write_bytes(model)
def signature(b):
   n=42; mesh=[]
   for _ in range(struct.unpack_from('<h',b,36)[0]):
      v,a,u,t,m=struct.unpack_from('<5h',b,n)
      pos=n+10; uv=pos+16*v+20*a; tri=uv+8*u; tex=tri+64*t; end=tex+32
      topology=tuple(b[k:k+18]+b[k+24:k+64] for k in range(tri,tex,64))
      mesh.append((b[pos:uv],topology,b[n:end],b[tex:end]))
      n=end
   return mesh,b[n:]
first,a=signature(stock); second,b=signature(model)
assert len(first)==len(second)==5 and a==b
for i,(orig,new) in enumerate(zip(first,second)):
   assert orig[:2]==new[:2]
   if i>=3: assert orig==new
assert sorted(p.name for p in out.iterdir())==sorted(['StoneMuWall01.bmd']+[n+'.OZJ' for n in names])
for p in sorted(out.iterdir()): print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
print("Verified 5 unchanged geometry payloads, rig, original bridge and paving.")
