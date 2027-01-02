import bpy,json,sys
from pathlib import Path
p=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(p/'brass_diya_lantern_2k.gltf'))
out={}
for o in bpy.context.scene.objects:
 if o.type!='MESH': continue
 m=o.data;m.calc_loop_triangles();uv=m.uv_layers.active.data
 for t in m.loop_triangles:
  name=m.materials[t.material_index].name
  out.setdefault(name,[]).append([[list(o.matrix_world@m.vertices[m.loops[l].vertex_index].co),list(uv[l].uv)] for l in t.loops])
(p/'mesh.json').write_text(json.dumps(out))
for n,ts in out.items():
 ps=[v[0] for t in ts for v in t];print('PART',n,len(ts),list(zip(map(min,zip(*ps)),map(max,zip(*ps)))))
