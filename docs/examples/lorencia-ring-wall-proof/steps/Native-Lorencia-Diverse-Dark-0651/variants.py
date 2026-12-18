
import hashlib,json,math,os,struct,sys,random
from pathlib import Path
from collections import defaultdict
from mathutils import Vector
t=Path(os.environ['TEMP']); r=t/'Lorencia-From-Scratch-1508'; g=r/'Native-Lorencia-Ring-Gothic-0430'; src=r/'Native-Northgate-Dark-Stone-0610'; dst=r/'Native-Lorencia-Diverse-Dark-0651'
# Reuse deterministic data parsers and bevel mesh generator without staging the old variants.
ns={}; inp=(g/'ring.py').read_text(encoding='utf-8-sig'); exec(inp.split("m=old/")[0],ns); enc,models,model,sha=(ns[x] for x in ('enc','models','model','sha'))
art={}; inp=(r/'Native-West-Wall-Gothic-Coping-0402'/'gothic.py').read_text(encoding='utf-8-sig')
sys.argv.extend(['--',str(t)] if '--' not in sys.argv else [])
exec(inp.split('# Flush chamfered plinth')[0],art)
exec('def pack'+inp.split('def pack',1)[1].split('assert len(g',1)[0],art)
ash,add,pack=art['ash'],art['add'],art['pack']
def mat(c,name):return c[:-32]+(name+'.jpg').encode().ljust(32,b'\0')
def verts(c):
 v,n,u,f,j=struct.unpack_from('<5h',c)
 return [struct.unpack_from('<3f',c,14+16*i) for i in range(v)]
def crack(x):return max(0,1-abs(x-18)/98)**.72*(63 + 4*math.sin(x*.31) + 3*math.sin(x*.12))

def fracture(c):
 v,n,u,f,j=struct.unpack_from('<5h',c)
 P=[Vector(a) for a in verts(c)]; off=10+16*v+20*n
 U=[struct.unpack_from('<2f',c,off+8*i) for i in range(u)]
 knots=[(-155,0),(-102,0),(-81,18),(-66,22),(-55,47),(-41,45),(-25,58),(-13,50),(-2,70),(11,69),(21,89),(37,76),(48,83),(60,48),(72,49),(85,23),(95,17),(106,0),(155,0)]
 def clip(poly,wall,positive):
  out=[]
  for A,B in zip(poly,poly[1:]+poly[:1]):
   ga=(A[0].x-wall)*(1 if positive else -1);gb=(B[0].x-wall)*(1 if positive else -1)
   if ga>=-1.e-6:out.append(A)
   if (ga>1.e-6 and gb < -1.e-6) or (ga < -1.e-6 and gb>1.e-6):
    x=ga/(ga-gb)
    out.append((A[0].lerp(B[0],x),tuple(a+(b-a)*x for a,b in zip(A[1],B[1]))))
  return out
 F=[]
 for i in range(f):
  k=off+8*u+i*64
  vi=struct.unpack_from('<3h',c,k+2); ti=struct.unpack_from('<3h',c,k+18)
  pts=[(P[x],U[y]) for x,y in zip(vi,ti)]
  for (lo,zl),(hi,zh) in zip(knots,knots[1:]):
   if hi<min(p.x for p,_ in pts) or lo>max(p.x for p,_ in pts):continue
   pl=clip(clip(pts,lo,True),hi,False)
   if len(pl)<3:continue
   warped=[]
   for p,uv in pl:
    q=p.copy(); height=(p.x-lo)/(hi-lo)
    drop=zl+(zh-zl)*height
    q.z-=drop*max(0,min(1,(p.z-105)/95))
    warped.append((q,uv))
   for j in range(1,len(warped)-1):
    points=[warped[l] for l in (0,j,j+1)]
    a,b,d=[q[0] for q in points];nn=(b-a).cross(d-a)
    if nn.length>1.e-5: F.append([(p,nn.normalized(),uv) for p,uv in points])
 return pack(F,0,'LcNorthBase')
def strip(c,x_min,x_max,limit):
 ts=[]
 v,n,u,f,j=struct.unpack_from('<5h',c); pts=verts(c)
 for i in range(f):
  k=10+16*v+20*n+8*u+i*64
  ids=struct.unpack_from('<3h',c,k+2);tri=[Vector(pts[i]) for i in ids]
  if all(p.z>limit for p in tri) and (all(p.x<=x_min for p in tri) or all(p.x>=x_max for p in tri)):ts.append(tri)
 return ts
def polygon(points,name,off,flip=False):
 if flip:points=points[::-1]
 for i in range(1,len(points)-1):add([points[0],points[i],points[i+1]],name,off)
def slit(cx,side):
 yy=46 if side>0 else -66
 def q(u,v,d=0):return Vector((cx+u,yy+side*d,v))
 border=[(-8,77),(8,77),(8,152),(0,170),(-8,152)]
 dark=[q(x,z,-.75) for x,z in border]
 polygon(dark,'LcWestRecess',cx,side<0)
 for s in (-1,1):
  for i,z in enumerate((84,103,122,142)):
   ash(cx+s*13,yy-side*.8,z,11,14,17,'LcNorthAsh',34*i+cx)
 ash(cx,yy,74,35,16,9,'LcNorthCap',cx)
 a,b,c,d=q(-12,153,-2),q(0,177,-2),q(0,168,7),q(-8,151,7)
 e,f=q(12,153,-2),q(8,151,7)
 polygon([a,b,c,d],'LcNorthAsh',cx,side<0)
 polygon([b,e,f,c],'LcNorthAsh',cx,side<0)
def footing(seed,heavy=False):
 rng=random.Random(seed)
 for row,zz in enumerate((-66.,-37.,-7.,14.)):
  if not heavy and row==3:continue
  start=-139+rng.uniform(-1,15);end=130
  while start<end:
   w=min(rng.uniform(29,66),end-start)
   if w>16:
    center=start+w/2
    # Lower rows remain against the retaining slope and never on the walkable side.
    exterior=(-90,-75,-64,-61)[row]
    ash(center,exterior,zz+rng.uniform(-3.1,3.7),w-2,16+rng.random()*5,18+rng.random()*4,'LcNorthBase',29*row+start)
   start+=w+2.6
def buttress(cx,side):
 # Four battered, stepped stone courses, rounded at the arrises, tighter at the top.
 f=1 if side>0 else -1
 outer=40 if side>0 else -54
 for n,(z,w,d,h) in enumerate([(16,52,29,25),(41,47,26,25),(67,42,24,24),(93,39,22,25),(119,36,19,23),(144,32,17,25),(171,28,14,25),(195,23,11,17)]):
  ash(cx,outer+f*d*.12,z,w,d,h,'LcNorthAsh' if n<6 else 'LcNorthCap',cx+31*n)
  if n in (1,4,6):ash(cx,outer+f*d*.12,z-10,w+4,d+2,6,'LcNorthCap',cx+31*n)
rows=json.loads((src/'manifest.json').read_text()); by={r['key']:r for r in rows}
for v in rows: v['before']=v['after'];v['before_sha']=v['after_sha']
def row(key,path,base=None):return dict(key=key,before=str(base) if base else None,before_sha=sha(base) if base else None,after=str(path),after_sha=sha(path))
start=Path(by['World1/EncTerrain1.obj']['after']); raw=start.read_bytes(); a=enc(raw,False); b=bytearray(a)
assert sha(start)=='46FE496E64B506C142D01334F97B4C597193FCB544C2D4A905FE3FAC2503C85F'
rec=list(struct.iter_unpack('<h7f',a[4:]))
assert not any(rec[0] in (135,136,137) for rec in rec)
selection={135:[1344,1409,1477,1513,1674,1916,1957,2005],136:[1345,1517,1889,1958,2004],137:[1348,1407,1478,1514,1673,1886,1915,2003,2006]}
assert len(set(sum(selection.values(),[])))==sum(map(len,selection.values()))
for slot,items in selection.items():
 for i in items:
  assert rec[i][0]==106 and rec[i][4]==rec[i][5]==0 and rec[i][7]==1
  struct.pack_into('<h',b,4+30*i,slot)
assert {i for i,(l,r) in enumerate(zip(a,b)) if l!=r}=={4+30*i for i in sum(selection.values(),[])}
out=dst/'EncTerrain1.obj';out.write_bytes(enc(b,True)); assert enc(out.read_bytes(),False)==b
by['World1/EncTerrain1.obj'].update(row('World1/EncTerrain1.obj',out,start))
orig=Path(by['Object1/Well01.bmd']['after']).read_bytes();cap,body,detail,recess,rig=list(models(orig))
layout={135:1470,136:1482,137:1483}
proof={}
for mode in layout:
 groups=defaultdict(list);art['g']=groups;art['rng']=random.Random(38381+mode)
 if mode==136:
  # Weathered crest: lower body actually cut down in silhouette, but sealed geometry and collisions remain.
  for tri in strip(cap,-88,105,206):add(tri,'LcNorthCap',68)
  for x,s in [(-93,217),(-78,195),(-65,187),(104,216),(86,185),(73,173)]:
   ash(x,-18,s,19,66,15,'LcNorthCap',x)
  for x,y,z,w in ((-43,-31,163,14),(-15,-21,156,15),(13,-29,133,18),(41,-28,137,19)):
   ash(x,y,z,w,33,12,'LcNorthAsh',x)
  footing(388,True)
  for i,(x,y,z,s) in enumerate([(-110,-121,-89,26),(-83,-121,-71,19),(-9,-115,-65,31),(6,-123,-85,24),(44,-101,-59,18),(94,-114,-82,30)]):ash(x,y,z,s,s*.8,s*.44,'LcNorthBase',i*33)
  bx=fracture(body)
 else:
  for tri in strip(cap,200,200,202):add(tri,'LcNorthCap',25)
  bx=body
  if mode==135:
   for side in (-1,1):
    for x in (-72,64):slit(x,side)
    for x,w,z in ((-103,40,32),(-41,64,27),(37,44,31),(99,53,30)):
     ash(x,39 if side>0 else -55,z,w,13,16,'LcNorthAsh',x+65)
   footing(204,False)
  else:
   for side in (-1,1):
    for x in (-100,100):buttress(x,side)
    for i,(x,z) in enumerate(((-16,31),(24,49),(-25,68),(17,92),(-5,113),(-22,138))):ash(x,39 if side>0 else -55,z,49+(i*11)%23,15,19,'LcNorthAsh',x+37*i)
   footing(513,True)
 chunks=[mat(bx,'LcNorthBase' if mode==136 else 'LcNorthAsh')]
 for name,triangles in groups.items():
  if triangles:chunks.append(pack(triangles,len(chunks),name))
 f=dst/f'InnRoof{layout[mode]}.bmd';f.write_bytes(model(orig,chunks,rig))
 for c in list(models(f.read_bytes()))[:-1]:
  P=verts(c);assert min(p[0] for p in P)>-155 and max(p[0] for p in P)<155
 rows.append(row('Object1/'+f.name,f));proof[mode]={'file':f.name,'sha256':sha(f),'faces':[struct.unpack_from('<5h',c)[3] for c in chunks],'record_ids':selection[mode]}
(dst/'manifest.json').write_text(json.dumps(rows,indent=2))
(dst/'proof.json').write_text(json.dumps(dict(baseline=sha(start),map=sha(out),variants=proof,equal_unselected_records=2870-len(sum(selection.values(),[])),north_pier_flags_and_grilles_not_in_package=True,terrain_attributes_and_lights_unchanged=True,variants_preview_only=True),indent=2))
print('Staged',proof)
