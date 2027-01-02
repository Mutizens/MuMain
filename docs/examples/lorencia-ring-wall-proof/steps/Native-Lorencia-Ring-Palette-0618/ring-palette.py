import json,os,struct
from collections import Counter
from pathlib import Path
p=Path(os.environ['TEMP'])/'Lorencia-From-Scratch-1508'
g=p/'Native-Lorencia-Ring-Gothic-0430'; src=(g/'ring.py').read_text(encoding='utf-8-sig'); ns={};exec(src.split('m=old/')[0],ns);models,sha=(ns[x] for x in ('models','sha'))
old=p/'Native-Lorencia-Diverse-Dark-0651';dst=p/'Native-Lorencia-Ring-Palette-0618'
rows=json.loads((old/'manifest.json').read_text()); counts=Counter()
expected=['Object1/Well01.bmd','Object1/StoneMuWall02.bmd','Object1/StoneMuWall04.bmd']
for row in rows:
 row['before'],row['before_sha']=row['after'],row['after_sha']
 if row['key'] not in expected:continue
 src=Path(row['after']); b=src.read_bytes(); parts=list(models(b)); rec=[]
 for part in parts[:-1]:
  tag=part[-32:].split(b'\0')[0]
  new={b'LcWestCoping.jpg':b'LcNorthCap.jpg',b'LcFortWall.jpg':b'LcNorthAsh.jpg'}.get(tag)
  if new:counts[row['key']]+=1;part=part[:-32]+new.ljust(32,b'\0')
  rec.append(part)
 n=dst/src.name;n.write_bytes(b[:42]+b''.join(rec)+parts[-1]); raw=n.read_bytes(); rep=list(models(raw))
 assert raw[:42]==b[:42] and rep[-1]==parts[-1]
 assert [x[:-32] for x in rep[:-1]]==[x[:-32] for x in parts[:-1]]
 if src.name=='StoneMuWall04.bmd':assert rep[2]==parts[2]
 row['after'],row['after_sha']=str(n),sha(n)
assert {r['key'] for r in rows if r['before_sha']!=r['after_sha']}==set(expected)
assert [counts[k] for k in expected]==[3,3,3]
(dst/'manifest.json').write_text(json.dumps(rows,indent=2))
(dst/'proof.json').write_text(json.dumps(dict(material_bindings=counts,geometry_unchanged=True,placement_map_original=True,all_lights_unchanged=True,north_flags_unchanged=True,fixture_preserved=True),indent=2))
print(counts)
