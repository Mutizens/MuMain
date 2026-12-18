from pathlib import Path
import struct,hashlib,sys,json,shutil
t=Path(sys.argv[1]);a=t/'Lorencia-From-Scratch-1508';q=a/'Native-West-Wall-0330';src=a/'NativeFort-Bank-0158';old=t/'MuMain-Lorencia-Paving-ExactAB-20261217'/'Data'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def enc(data,e):
    state=0x5E;out=bytearray();key=bytes.fromhex('D17352F6D29ACB273EAF593137B3E7A2')
    for i,v in enumerate(data):
        z=(((v+state)&255)^key[i%16]) if e else (((v^key[i%16])-state)&255)
        out.append(z);state=(0x3D+(z if e else v))%256
    return bytes(out)
def parse(data):
    off=42
    n,b,a=struct.unpack_from('<3h',data,36)
    for i in range(n):
        v,no,u,f,j=struct.unpack_from('<5h',data,off)
        end=off+42+16*v+20*no+8*u+64*f
        yield data[off:end]
        off=end
    yield data[off:]
before=old/'World1/EncTerrain1.obj'
raw=before.read_bytes();m=bytearray(enc(raw,False)); pristine=bytes(m)
assert sha(before)=='78B6C1446556C0ED7E12A4ED9EEB7F3E4A074E92D8BD5327C2C31B21A89FBEC6'
assert struct.unpack_from('<BBH',m)==(0,1,2870) and enc(m,True)==raw
target=((1480,13350.0),(1479,13650.0))
slots=[struct.unpack_from('<h',m,4+30*i)[0] for i in range(2870)]
assert slots.count(106)==0
for ix,y in target:
    p=4+30*ix
    assert struct.unpack_from('<hff',m,p)==(77,11250.,y)
    struct.pack_into('<h',m,p,106)
assert {i for i,(l,r) in enumerate(zip(pristine,m)) if l!=r}=={4+30*i for i,y in target}
assert all(m[4+30*i+2:4+30*i+30]==pristine[4+30*i+2:4+30*i+30] for i,y in target)
obj=q/'EncTerrain1.obj';obj.write_bytes(enc(m,True));assert enc(obj.read_bytes(),False)==m
source=src/'StoneMuWall03.bmd';binary=source.read_bytes()
assert sha(source)=='EE29E78CE23BB1D75EA5C61F1F926A6ED057AA35F5048C849A1ECD3F8D0E49F0'
rebuilt=list(parse(binary)); stock=list(parse((old/'Object1/StoneMuWall03.bmd').read_bytes()))
assert rebuilt[-1]==stock[-1]
tex={p[-32:].split(b'\0')[0].decode('ascii') for p in rebuilt[:-1]}
assert tex=={'LcFortTrim.jpg','LcFortWall.jpg'}
well=q/'Well01.bmd';well.write_bytes(binary)
def row(key,path,prior=None):
    return {'key':key,'before':str(prior) if prior else None,'before_sha':sha(prior) if prior else None,
            'after':str(path),'after_sha':sha(path)}
rows=[row('World1/EncTerrain1.obj',obj,before),row('Object1/Well01.bmd',well,old/'Object1/Well01.bmd')]
for i in ('LcFortTrim.OZJ','LcFortWall.OZJ'):
    f=q/i;shutil.copy2(src/i,f);rows.append(row('Object1/'+i,f))
# This old isolated runtime occasionally had a stale house fixture. Use exact stock bytes for both runs.
house=old/'Object1/HouseWall04.bmd';rows.append(row('Object1/HouseWall04.bmd',house,house))
(q/'manifest.json').write_text(json.dumps(rows,indent=2))
(q/'static-proof.json').write_text(json.dumps({'positions_xy':[list(i) for i in target],'logical_map':'Lorencia',
    'diff_bytes':[{ 'index':i, 'old_visual_type':77, 'new_visual_type':106} for i,y in target],
    'other_records_unchanged':2868,'stock_rig_preserved':hashlib.sha256(stock[-1]).hexdigest(),
    'slot_scope':'Previously unreferenced Lorencia type 106, restored after A/B',
    'data_not_changed':['EncTerrain1.att','TerrainHeight.OZB','EncTerrain1.map','Maps.json','Bridge01.bmd','Stock gate and wall model slots'],
    'licensed_material':'https://polyhaven.com/a/modular_fort_01'},indent=2))
print('Prepared exactly two adjoining west wall instances, original transforms and BMD rig, with 2868 placement records untouched.')
