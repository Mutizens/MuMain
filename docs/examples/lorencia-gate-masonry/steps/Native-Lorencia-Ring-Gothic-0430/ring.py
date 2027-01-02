from collections import Counter
import hashlib,json,math,os,struct
from pathlib import Path
t=Path(os.environ['TEMP']); r=t/'Lorencia-From-Scratch-1508'; p=r/'Native-Lorencia-Ring-Gothic-0430'; src=r/'Native-West-Wall-Gothic-Coping-0402'; old=t/'MuMain-Lorencia-Paving-ExactAB-20261217'/'Data'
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
m=old/'World1/EncTerrain1.obj'; raw=m.read_bytes(); a=enc(raw,False); b=bytearray(a)
assert sha(m)=='78B6C1446556C0ED7E12A4ED9EEB7F3E4A074E92D8BD5327C2C31B21A89FBEC6'
assert struct.unpack_from('<BBH',a)==(0,1,2870) and enc(a,True)==raw
records=list(struct.iter_unpack('<h7f',a[4:]))
def ring(rec):
 k,x,y,z,rx,ry,rz,s=rec
 return abs(z-165)<.2 and abs(rx)+abs(ry)<.1 and abs(s-1)<.01 and abs(rz-round(rz/90)*90)<.1 and ((round(x) in (11250,15550) and 10649.9<=y<=14950.1) or (round(y) in (10650,14950) and 11249.9<=x<=15550.1))
assert sum(x[0]==106 for x in records)==0
hits={k:[i for i,v in enumerate(records) if v[0]==k and ring(v)] for k in (76,77,78)}
print({k:len(v) for k,v in hits.items()},{k:sum(v[0]==k for v in records) for k in hits})
assert [len(x) for x in hits.values()]==[32,37,3] and all(sum(v[0]==k for v in records)==len(hits[k]) for k in (76,78))
for i in hits[77]:struct.pack_into('<h',b,4+30*i,106)
assert {i for i,(l,r) in enumerate(zip(a,b)) if l!=r}=={4+30*i for i in hits[77]}
assert all(ring(records[i]) for h in hits.values() for i in h)
out=p/'EncTerrain1.obj';out.write_bytes(enc(b,True));assert enc(out.read_bytes(),False)==b
def row(k,f,base=None):return dict(key=k,before=str(base) if base else None,before_sha=sha(base) if base else None,after=str(f),after_sha=sha(f))
rows=json.loads((src/'manifest.json').read_text())
rows[0]=row('World1/EncTerrain1.obj',out,m)
geometry=(src/'Well01.bmd').read_bytes(); assert sha(src/'Well01.bmd')=='D34BF187D64A7A3C2A1B1563B8A792A86A43A7624166229B20DCEFCA4164F030'
cap,body,detail,recess,rig=list(models(geometry))
def stock(name):
 f=old/'Object1'/name; return f,f.read_bytes()
def uv_pier(c,tag):
    v,n,u,f,j=struct.unpack_from('<5h',c)
    pts=[struct.unpack_from('<3f',c,14+i*16) for i in range(v)]
    outv=[];outn=[];outu=[];outf=[]
    for i in range(f):
        off=10+16*v+20*n+8*u+64*i
        assert c[off] in (3,4)
        ids=struct.unpack_from('<4h',c,off+2)
        for corners in [(0,1,2)]+([(0,2,3)] if c[off]==4 else []):
            xyz=[pts[ids[o]] for o in corners]; e=[tuple(b-a for a,b in zip(xyz[0],x)) for x in xyz[1:]]
            A,B=e; N=(A[1]*B[2]-A[2]*B[1],A[2]*B[0]-A[0]*B[2],A[0]*B[1]-A[1]*B[0]); nrm=math.sqrt(sum(a*a for a in N))
            if nrm==0:continue
            N=[a/nrm for a in N]; idx=len(outv); ids2=(idx,idx+1,idx+2,0)
            for k,(x,y,z) in enumerate(xyz):
                outv.append(struct.pack('<h2x3f',0,x,y,z))
                outn.append(struct.pack('<h2x3fh2x',0,*N,idx+k))
                U=(x/156,y/151) if abs(N[2])>.44 else ((y if abs(N[0])>abs(N[1]) else x)/152,z/146)
                outu.append(struct.pack('<2f',*U))
            outf.append(struct.pack('<Bx12h2x8fh2x',3,*(ids2*3),*([0.0]*8),0))
    return struct.pack('<5h',len(outv),len(outn),len(outu),len(outf),0)+b''.join(outv+outn+outu+outf)+(tag+'.jpg').encode().ljust(32,b'\0')
f,d=stock('StoneMuWall02.bmd'); c0,c1,c2,srig=list(models(d))
v=tuple(uv_pier(c,tag) for c,tag in [(c0,'LcWestCoping'),(c1,'LcWestCoping'),(c2,'LcFortWall')])
p2=p/f.name;p2.write_bytes(model(d,v,srig))
rows.append(row('Object1/'+f.name,p2,f))
f,d=stock('StoneMuWall04.bmd'); c0,c1,fixture,srig=list(models(d))
p4=p/f.name;p4.write_bytes(model(d,(cap,body,fixture,detail,recess),srig))
assert list(models(p4.read_bytes()))[2]==fixture
rows.append(row('Object1/'+f.name,p4,f))
(p/'manifest.json').write_text(json.dumps(rows,indent=2))
(p/'proof.json').write_text(json.dumps(dict(placements=hits,outside_type77_preserved=[i for i,v in enumerate(records) if v[0]==77 and i not in hits[77]], gate_indices=[i for i,v in enumerate(records) if v[0]==75],bridge_indices=[i for i,v in enumerate(records) if v[0]==80], approved_model_source=sha(src/'Well01.bmd'),special_wall_fixture_exact=True,pier_outline_native=True,original_collision_and_terrain_unchanged=True, licensed_sources=['https://polyhaven.com/a/modular_fort_01','https://polyhaven.com/a/stone_tiles_02']),indent=2))
print({k:len(v) for k,v in hits.items()})
