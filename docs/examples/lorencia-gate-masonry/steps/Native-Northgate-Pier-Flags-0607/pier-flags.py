import hashlib,json,math,os,struct
from pathlib import Path
from collections import defaultdict
t=Path(os.environ['TEMP']); r=t/'Lorencia-From-Scratch-1508'; src=r/'Native-Northgate-Gothic-0500'; dst=r/'Native-Northgate-Pier-Flags-0607'
ns={}; ring=(r/'Native-Lorencia-Ring-Gothic-0430'/'ring.py').read_text(encoding='utf-8-sig'); exec(ring.split("m=old/")[0],ns); enc,models,model,sha=(ns[x] for x in ('enc','models','model','sha'))
art=(src/'north.py').read_text(encoding='utf-8-sig')
work=defaultdict(list)
start=art.index('def cross('); end=art.index('# Weather-softened stone rooflet')
assert start<end
exec(art[start:art.index('for k,(z,w,d,y,h)',start)])
# A small recessed iron socket over the existing finial. Stone and masonry below it stay byte-identical.
masonry([(329,8,7,-20,4),(331,15,13,-20,5),(334,16,14,-20,5),(339,15,13,-20,5),(342,13,11,-20,4)],'LcBrIron',31)
pier0=src/'StoneWall05.bmd'; b=pier0.read_bytes(); chunks=list(models(b)); p=dst/'StoneWall05.bmd'
p.write_bytes(model(b,(*chunks[:-1],mesh('LcBrIron',len(chunks)-1)),chunks[-1]))
assert list(models(p.read_bytes()))[:len(chunks)-1]==chunks[:-1] and list(models(p.read_bytes()))[-1]==chunks[-1]
m0=src/'EncTerrain1.obj'; raw=m0.read_bytes(); a=enc(raw,False); b=bytearray(a)
assert sha(m0)=='7A2B524742350B3DA1CCD772819A3B4628A53516CE840C5CF0BB0C8127D9EDF0' and enc(a,True)==raw
records=list(struct.iter_unpack('<h7f',a[4:]))
for flag,pier in [(1784,1776),(1785,1777)]:
    fk,fx,fy,fz,frx,fry,frz,fs=records[flag]
    pk,x,y,z,rx,ry,rz,s=records[pier]
    assert (fk,pk)==(72,73) and abs(fx-x)<20 and abs(fy-y)<20 and abs(fs-1)<.01 and abs(s-1)<.01 and abs(rz%360-180)<.1
    # Gate pillar's cap center in model space is (0,-20); flag-stem base is (+10,~0) after stock root rotation.
    theta=math.radians(frz%360)
    struct.pack_into('<3f',b,4+flag*30+2,x-10*math.cos(theta),y+20-10*math.sin(theta),z+339.5)
assert {i//30 for i in range(len(a)-4) if a[4+i]!=b[4+i]}=={1784,1785}
out=dst/'EncTerrain1.obj'; out.write_bytes(enc(b,True)); assert enc(out.read_bytes(),False)==b
rows=json.loads((src/'manifest.json').read_text())
for row in rows:
    row['before'],row['before_sha']=row['after'],row['after_sha']
    if row['key']=='World1/EncTerrain1.obj':row['after'],row['after_sha']=str(out),sha(out)
    if row['key']=='Object1/StoneWall05.bmd':row['after'],row['after_sha']=str(p),sha(p)
assert [v['key'] for v in rows if v['after_sha']!=v['before_sha']]==['World1/EncTerrain1.obj','Object1/StoneWall05.bmd']
(dst/'manifest.json').write_text(json.dumps(rows,indent=2))
(dst/'proof.json').write_text(json.dumps(dict(flags=[1784,1785],unchanged_map_records=2868,gateway_untouched=True,materials_reused=True,sockets='small iron ferrules'),indent=2))
