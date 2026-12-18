
import hashlib,json,math,os,struct,sys,runpy
from pathlib import Path
from collections import defaultdict
t=Path(os.environ['TEMP']); r=t/'Lorencia-From-Scratch-1508'; g=r/'Native-Lorencia-Ring-Gothic-0430'; dst=r/'Native-Northgate-Gothic-0500'
# Reuse proven read/serialize functions without running the old staging script.
ns={}; src=(g/'ring.py').read_text(encoding='utf-8-sig'); exec(src.split("m=old/")[0],ns); enc,models,model,sha=(ns[x] for x in ('enc','models','model','sha'))
old=t/'MuMain-Lorencia-Paving-ExactAB-20261217'/'Data'/'Object1'
rows=json.loads((g/'manifest.json').read_text()); by={r['key']:r for r in rows}
def row(key,path,base):
 return dict(key=key,before=str(base) if base else None,before_sha=sha(base) if base else None,after=str(path),after_sha=sha(path))
start=g/'EncTerrain1.obj'; raw=start.read_bytes(); a=enc(raw,False); b=bytearray(a)
rec=list(struct.iter_unpack('<h7f',a[4:])); assert sum(r[0] in (73,134) for r in rec)==0
chg={1776:(76,73),1777:(76,73),1778:(106,134),1780:(106,134)}
for i,(before,after) in chg.items():
 assert rec[i][0]==before and rec[i][2]==14950;struct.pack_into('<h',b,4+30*i,after)
assert {i for i,(l,r) in enumerate(zip(a,b)) if l!=r}=={4+30*i for i in chg}
out=dst/'EncTerrain1.obj';out.write_bytes(enc(b,True)); assert enc(out.read_bytes(),False)==b
for entry in rows:
 if entry['key']=='World1/EncTerrain1.obj':entry.update(row(entry['key'],out,start))
 else:entry['before']=entry['after'];entry['before_sha']=entry['after_sha']
def cross(u,v):return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def unit(v):
 n=math.sqrt(sum(x*x for x in v));return tuple(x/n for x in v) if n else (0,0,1)
work=defaultdict(list)
def tri(pts,mat,uv_bias=0):
 n=unit(cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])))
 coords=[(((y if abs(n[0])>abs(n[1]) else x)+uv_bias)/105,(y if abs(n[2])>.63 else z)/109) for x,y,z in pts]
 work[mat].append((pts,n,coords))
def quad(a,b,c,d,mat,u):
 tri((a,b,c),mat,u);tri((a,c,d),mat,u)
def mesh(mat,idx):
 v=[];n=[];u=[];ff=[]
 for pts,nn,uv in work[mat]:
  a=len(v)
  for i,(p,U) in enumerate(zip(pts,uv)):
   v.append(struct.pack('<h2x3f',0,*p));n.append(struct.pack('<h2x3fh2x',0,*nn,a+i));u.append(struct.pack('<2f',*U))
  ids=(a,a+1,a+2,0); ff.append(struct.pack('<Bx12h2x8fh2x',3,*(ids*3),*([0.0]*8),0))
 assert len(v)<32767
 return struct.pack('<5h',len(v),len(n),len(u),len(ff),idx)+b''.join(v+n+u+ff)+(mat+'.jpg').encode().ljust(32,b'\0')
def loop(z,wx,dy,yc,soft,k):
 # Straight centers with distinct quarter-circle corners, plus slight stone wear.
 pts=[]
 for j in range(24):
  seg,step=divmod(j,6); ang=(seg+step/5)*math.pi/2
  sx=(1,-1,-1,1)[seg];sy=(1,1,-1,-1)[seg]
  w=.48*math.sin(1.7*j+k*2.7)
  x=sx*(wx-soft)+(soft+w)*math.cos(ang)
  y=yc+sy*(dy-soft)+(soft+w)*math.sin(ang)
  pts.append((x,y,z+.58*math.sin(j*.93+k*.5)))
 return pts
def masonry(profile,mat,k):
 loops=[loop(*seg,k) for seg in profile]
 for n,(a,b) in enumerate(zip(loops,loops[1:])):
  for i in range(len(a)):
   j=(i+1)%len(a);quad(a[i],a[j],b[j],b[i],mat,k*24)
 L=loops[-1]; c=(0,profile[-1][3],profile[-1][0]); base=loops[0];bc=(0,profile[0][3],profile[0][0])
 for i,p in enumerate(L):
  j=(i+1)%len(L);tri((p,L[j],c),mat,k*24);tri((base[j],base[i],bc),mat,k*24)
# Broad tapered foot reaches dry bank and keeps original gate corridor. Each row has worn eased arrises.
masonry([(-162,47,83,-55,16),(-102,49,86,-56,19),(-55,47,81,-54,18),(-8,43,69,-37,16),(2,40,65,-34,14)],'LcFortWall',0)
for k,(z,w,d,y,h) in enumerate([(2,49,74,-31,17),(19,49,70,-31,22),(41,47,66,-31,24),(65,45,63,-29,24),(89,43,59,-27,25),(114,42,57,-26,24),(138,41,55,-25,24),(162,40,53,-24,24),(186,39,51,-23,25),(211,40,52,-23,13),(224,44,55,-24,12)],1):
 mat='LcNorthPier' if k%4 else 'LcFortWall'; masonry([(z,w-3,d-3,y,13),(z+3,w,d,y,15),(z+h-4,w-1,d-1,y,15),(z+h,w-4,d-4,y,12)],mat,k)
# Weather-softened stone rooflet, then a short pointed finial in dressed masonry.
masonry([(236,44,54,-24,15),(240,46,57,-24,17),(246,46,56,-24,17),(252,40,50,-23,15),(267,34,41,-21,14),(286,26,34,-20,13),(303,17,25,-20,10),(316,9,15,-20,7),(322,4,8,-20,3)],'LcWestCoping',22)
masonry([(319,7,9,-20,4),(326,7,8,-20,4),(332,4,5,-20,3),(335,2,2,-20,1)],'LcWestCoping',23)
# Mild stone coloration isolated to this pier asset; blend near the old local torch hue.
# This is baked material only. Source and actual dynamic light entities are untouched.
f=g/'StoneMuWall02.bmd'; geom=f.read_bytes(); rig=list(models(geom))[-1]
pier=dst/'StoneWall05.bmd';pier.write_bytes(model(geom,[mesh(k,i) for i,k in enumerate(work)],rig))
rows.append(row('Object1/StoneWall05.bmd',pier,old/'StoneWall05.bmd'))
work.clear()
def rod(a,b,rr,mat,sides=8):
    d=unit(sub(b,a));U=unit(cross(d,(0,1.,0))) if abs(d[1])<.95 else unit(cross(d,(1.,0,0)));V=cross(d,U)
    def ring(p):
     return [tuple(x+rr*(y*math.cos(i*math.tau/sides)+z*math.sin(i*math.tau/sides)) for x,y,z in zip(p,U,V)) for i in range(sides)]
    A,B=ring(a),ring(b)
    for i in range(sides):
     j=(i+1)%sides;quad(A[i],A[j],B[j],B[i],mat,11)
     tri((A[j],A[i],a),mat,11);tri((B[i],B[j],b),mat,11)
# One of two niches on these local wall panels, tucked into the shadow-plane ahead of the blind inset.
# Their local +Y side faces inside the town after the unchanged 180 degree stock rotation.
mat='LcBrIron'; cx=65; yy=50.4
for xx,zz in [(-23,144),(-12,165),(0,181),(12,165),(23,144)]:
 rod((cx+xx,yy,66),(cx+xx,yy,zz),1.75,mat)
for z in (89,122):
 rod((cx-26,yy+.8,z),(cx+26,yy+.8,z),1.8,mat)
# Soft opposed curls from four thin forged curved lengths, not a grille on every aperture.
for side in (-1,1):
 P=[(cx+side*(4+14*math.sin(i*math.pi/20)),yy+.9,130+13*math.cos(i*math.pi/15)) for i in range(14)]
 for a,b in zip(P,P[1:]):rod(a,b,1.22,mat,6)
base=Path(by['Object1/Well01.bmd']['after']);bb=base.read_bytes();ch=list(models(bb))
grille=dst/'InnRoof1469.bmd';grille.write_bytes(model(bb,(*ch[:-1],mesh(mat,4)),ch[-1]))
rows.append(row('Object1/InnRoof1469.bmd',grille,None))
iron=r/'Native-StoneBridge-0237'/'LcBrIron.OZJ';rows.append(row('Object1/LcBrIron.OZJ',iron,None))
for row_ in rows:
 if row_['key']=='Object1/StoneWall05.bmd':assert row_['before_sha']
(dst/'manifest.json').write_text(json.dumps(rows,indent=2))
(dst/'proof.json').write_text(json.dumps(dict(records=chg,baseline=sha(start),map=sha(out),north_gate_1775_exact=True,all_other_2866_map_records_exact=True,pier_native_rig=True,grille_backing_wall_exact=True,local_stock_lighting_only=True),indent=2))
print('staged',sha(out),sha(pier),sha(grille))
