import bpy, hashlib, json, os, struct, sys
import numpy as np
from pathlib import Path
t=Path(os.environ['TEMP']); r=t/'Lorencia-From-Scratch-1508'; src=r/'Native-Northgate-Pier-Flags-0607'; dst=r/'Native-Northgate-Dark-Stone-0610'
ns={}; s=(r/'Native-Lorencia-Ring-Gothic-0430'/'ring.py').read_text(encoding='utf-8-sig'); exec(s.split("m=old/")[0],ns); models,sha=(ns[x] for x in ('models','sha'))
rows=json.loads((src/'manifest.json').read_text())
for row in rows: row['before'],row['before_sha']=row['after'],row['after_sha']
by={v['key']:v for v in rows}
translations={'LcFortWall':('LcNorthAsh',.82,.42), 'LcWestCoping':('LcNorthCap',.68,.22), 'LcNorthPier':('LcNorthBase',.78,.42)}
for original,(tag,scale,sat) in translations.items():
    inp=Path(by['Object1/'+original+'.OZJ']['after'])
    data=inp.read_bytes()
    assert data[24:27]==b'\xff\xd8\xff'
    raw=dst/(original+'-source.jpg');raw.write_bytes(data[24:])
    im=bpy.data.images.load(str(raw),check_existing=False);im.colorspace_settings.name='Non-Color'
    w,h=im.size
    px=np.empty(w*h*4,np.float32);im.pixels.foreach_get(px);px=px.reshape((h,w,4))
    lum=px[:,:,:3]@np.array([.2126,.7152,.0722],dtype=np.float32)
    rgb=sat*px[:,:,:3]+(1-sat)*lum[:,:,None]*np.array([1.028,.998,.944],np.float32)
    # Retain the source scan's pores and joints; use a broad mild mottling on stone, with periodic edges.
    u=np.arange(w,dtype=np.float32)[None,:]*np.pi*2/w
    v=np.arange(h,dtype=np.float32)[:,None]*np.pi*2/h
    m=(1+.09*np.cos(2*u+3*v)+.06*np.cos(5*u-3*v)+.035*np.cos(12*u+9*v))
    px[:,:,:3]=np.clip(rgb*m[:,:,None]*scale,0,1);px[:,:,3]=1
    out=bpy.data.images.new(tag,w,h,alpha=False);out.colorspace_settings.name='Non-Color';out.pixels.foreach_set(np.ascontiguousarray(px).reshape(-1));out.file_format='JPEG'
    jpg=dst/(tag+'.jpg');out.filepath_raw=str(jpg);out.save()
    ozj=dst/(tag+'.OZJ');ozj.write_bytes(data[:24]+jpg.read_bytes())
    rows.append(dict(key='Object1/'+ozj.name,before=None,before_sha=None,after=str(ozj),after_sha=sha(ozj)))
for name in ['StoneWall05.bmd','InnRoof1469.bmd']:
    key='Object1/'+name; orig=Path(by[key]['after']).read_bytes();chunks=list(models(orig)); patched=[]
    for ch in chunks[:-1]:
        tname=ch[-32:].split(b'\0')[0].decode('ascii')
        tag=tname.removesuffix('.jpg')
        patched.append(ch[:-32]+(translations[tag][0]+'.jpg').encode().ljust(32,b'\0') if tag in translations else ch)
    dest=dst/name;dest.write_bytes(orig[:42]+b''.join(patched)+chunks[-1])
    assert [c[:-32] for c in list(models(dest.read_bytes()))[:-1]]==[c[:-32] for c in chunks[:-1]]
    assert list(models(dest.read_bytes()))[-1]==chunks[-1]
    by[key]['after'],by[key]['after_sha']=str(dest),sha(dest)
assert [e['key'] for e in rows if e['before_sha']!=e['after_sha'] and e['key'].startswith('World1/')]==[]
(dst/'manifest.json').write_text(json.dumps(rows,indent=2))
(dst/'proof.json').write_text(json.dumps(dict(edit='Two north-only meshes: exact geometry, rig and coordinates. New local stone textures only.',existing_lights_unchanged=True,other_assets_unchanged=True),indent=2))
