from math import *
from random import Random
from pathlib import Path
from struct import pack as P,unpack_from as U
import os
import sys,hashlib
size=int(sys.argv[1])
assert size in (512,1024)
out=Path('Preview/Data/Object1')
out.mkdir(parents=True,exist_ok=True)
stock=Path(sys.argv[2]).read_bytes()
assert hashlib.sha256(stock).hexdigest()=='1b5649c5b2f49010ab4621a11ed322d8dbdc10d2cfd811b0e3129fd3ac8c92b8'
assert U('<3h',stock,36)==(1,1,1) and U('<hB',stock,-62)==(1,0)
R=Random(107)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def sub(a,b):return add(a,mul(b,-1))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def unit(a):return mul(a,1/sqrt(dot(a,a)))
def circle(r,t,z):return r*cos(t),r*sin(t),z
F=[]
def face(m,*p):
 for i in range(1,len(p)-1):
  F.append((m,[p[0],p[i],p[i+1]],[0,i,i+1],len(p)))
def loft(m,a,b,cap=True):
 for i in range(len(a)):face(m,a[i-1],a[i],b[i],b[i-1])
 if cap:face(m,*a[::-1]);face(m,*b)
def rod(m,a,b,r,n=4):
 d=unit(sub(b,a));u=unit(cross(d,(0,0,1) if abs(d[2])<.95 else (1,0,0)));v=cross(d,u)
 def ring(c):return [add(c,add(mul(u,r*cos(t)),mul(v,r*sin(t)))) for t in [(i+.5)*tau/n for i in range(n)]]
 loft(m,ring(a),ring(b))
def ring(r,z):return [circle(r,i*pi/4,z) for i in range(8)]
loft(15,ring(73,0),ring(73,91),False)
loft(15,ring(55,91),ring(55,0),False)
face(14,*ring(58,69))
for row,(bottom,top,r) in enumerate([(0,14,78.6),(14,37,75),(37,60,75),(60,83,75),(83,101,78.6)]):
 for k in range(8):
  def pt(rad,t):return add(mul(circle(rad,k*pi/4,0),1-t),mul(circle(rad,(k+1)*pi/4,0),t))
  for j in range(2 if row%2 else 1):
   l=.009+j*.5;h=l+(.482 if row%2 else .982)
   rad=r-R.random()*1.3
   p=[pt(rad,l),pt(rad,h),pt(54,h),pt(54,l)]
   c=mul(tuple(map(sum,zip(*p))),.25)
   def layer(z,f):return [add(add(c,mul(sub(x,c),f)),(0,0,z)) for x in p]
   a,b,d,e=layer(bottom+.15,.89),layer(bottom+2,1),layer(top-2-R.random(),1),layer(top-.2,.90)
   m=R.choice([3,3,3] if row==4 else [0,1,2])
   loft(m,a,b,False);loft(m,b,d,False);loft(m,d,e,False);face(3 if row==4 else m,*e)
for s in [-1,1]:
 y=65*s
 rod(4,(0,y,99),(0,y,255),10)
 for z in [105,171,211]:rod(10,(0,y,z),(0,y,z+6),11)
 for q in [-1,1]:
  rod(5,(0,y,183),(q*43,y,222),5)
  rod(4,(0,y,253),(q*66,y,205),7)
 rod(5,(-55,y,215),(55,y,215),6)
 for i in range(4):
  for j in range(9):
   y0=-79+j*17.55;y1=y0+17.2
   x0=i*17+2;x1=x0+18+R.random()*1.5
   def tile(z):
    p=[(s*x,y,265-.78*x+z-i*.45) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
    return p[::s]
   loft(R.choice([6,7,7,8,9]),tile(-5),tile(0))
 rod(4,(s*64,-79,207),(s*64,79,207),6)
 rod(5,(0,s*76,258),(s*67,s*76,205),6)
rod(5,(0,-80,263),(0,80,263),7,8)
rod(5,(0,-88,174),(0,80,174),8,10)
for y in range(-23,25,4):rod(11,(0,y,174),(0,y+3.8,174),12,12)
rod(11,(10,1,68),(10,1,177),1.6,6)
rod(10,(0,-85,174),(12,-85,150),3)
rod(5,(12,-84,150),(12,-92,150),4)
def bucket(r,z):return [add((44,-36,0),circle(1.11*r,i*tau/12,100+1.17*(z-100))) for i in range(12)]
loft(12,bucket(10,100),bucket(13,126),False)
loft(4,bucket(11,126),bucket(8,101),False)
face(15,*bucket(9,106))
for z,r in [(103,11.3),(120,13.4),(125,13.9)]:loft(13,bucket(r,z),bucket(r,z+2),False)
for i in range(12):face(13,bucket(13.9,127)[i-1],bucket(13.9,127)[i],bucket(11,126)[i],bucket(11,126)[i-1])
for i in range(8):
 def handle(j):return (44+11*cos(j*pi/8),-36+9*cos(j*pi/8),126+16*sin(j*pi/8))
 rod(10,handle(i),handle(i+1),1.65,5)
# Keep the original plinth, lower posts and bucket. Narrow the two eaves
# and lift the canopy gently from the top of the timber bracing.
def camera_clearance(v):
 x,y,z=v
 f=min(1.,max(0.,(z-183.)/22.))
 return (x*(1.-.24*f),y,z+9.*f)
F=[(m,[camera_clearance(v) for v in ps],ids,count) for m,ps,ids,count in F]

import json
from itertools import groupby
# A short chain rises into the front eave; the small lamp rests inside the plinth footprint.
X,Y,Z=-39,-53,160
pos=(X,Y,Z+17)
def regular(m,p,ids,count):
 uvs=([(0,0),(1,0),(1,1),(0,1)][i] if count<=4 else (.5+.5*cos(i*tau/count),.5+.5*sin(i*tau/count)) for i in ids)
 uvs=[((m%4+.04+.92*u)/4,(m//4+.04+.92*v)/4) for u,v in uvs]
 c=tuple(sum(v[i] for v in p)/3 for i in range(3))
 delta=sub(pos,c)
 warm=hypot(*delta)<69 and 70<c[2]<222 and dot(delta,cross(sub(p[1],p[0]),sub(p[2],p[0])))>0
 return ('AgWellWarm.jpg' if warm else 'AgWell107B.jpg',p,uvs)
allfaces=[regular(*t) for t in F]
model_parts=json.loads(Path('mesh.json').read_text())
for name,ts in model_parts.items():
 if 'glass' in name or 'flame' in name: continue
 for tri in ts:
  p=[];uv=[]
  for (x,y,z),(u,v) in tri:
   zz=z*270 if z<=.135 else .135*270+(z-.135)*59
   p.append((X+270*(x-.005),Y+270*(y-.005),Z+zz))
   uv.append((u,1-v))
  allfaces.append(('AgOilLit.jpg',p,uv))
def field(n):return n.encode().ljust(32,b'\0')
meshes=[]
for name,group in groupby(sorted(allfaces,key=lambda f:f[0]),key=lambda f:f[0]):
 group=list(group)
 for start in range(0,len(group),2048):
  V=[];N=[];T=[];A=[]
  for _,p,uv in group[start:start+2048]:
   crossp=cross(sub(p[1],p[0]),sub(p[2],p[0]))
   if hypot(*crossp)<1e-8:continue
   normal=unit(crossp);a=len(V)
   for point,v in zip(p,uv):
    N.append(P('<h2x3fh2x',0,*normal,len(V)));V.append(P('<h2x3f',0,*point));T.append(P('<2f',*v))
   A.append(P('<Bx12h38x',3,*([a,a+1,a+2,0]*3)))
  if V:meshes.append(P('<5h',len(V),len(N),len(T),len(A),len(meshes))+b''.join(V+N+T+A)+field(name))
assert len(meshes)<32
(out/'Well02.bmd').write_bytes(b'BMD\x0a'+field('AgWell107B.smd')+P('<3h',len(meshes),1,1)+b''.join(meshes)+stock[-62:])
print(len(allfaces),len(meshes))
