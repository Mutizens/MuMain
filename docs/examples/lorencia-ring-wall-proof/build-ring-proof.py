
import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def copy(src,dst,h):
    require(src.is_file() and sha(src)==h,f'Unrecognized input: {src}')
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)
def main():
    cli=argparse.ArgumentParser(description='Rebuild a local Lorencia visual proof; not an installation tool.')
    for key in ('stock-data','fort','stone','blender','powershell','work'):cli.add_argument('--'+key,type=Path,required=True)
    a=cli.parse_args();require(not sys.flags.optimize,'Do not run with Python optimization.')
    c=json.loads((HERE/'pinned-inputs.json').read_text(encoding='utf-8-sig'))
    root=a.work.resolve()
    require(not root.is_relative_to(a.stock_data.resolve()), 'Keep the proof workspace outside stock Data.')
    require(not root.is_relative_to(a.fort.resolve()), 'Keep the proof workspace outside the scan source.')
    root.mkdir()
    d=root/'Lorencia-From-Scratch-1508';d.mkdir()
    stock=root/'MuMain-Lorencia-Paving-ExactAB-20261217'/'Data'
    for k,h in c['stock'].items():copy(a.stock_data/k,stock/k,h)
    for k,h in c['fort'].items():copy(a.fort/k,d/'Samlet-PolyHaven-Fort-0139'/k,h)
    copy(a.stone,d/'Native-Bridge-Slate-0255'/'stone_tiles_02.jpg',c['stone'])
    env={**os.environ,'TEMP':str(root),'TMP':str(root),'PYTHONOPTIMIZE':''}
    for sub,name,tool,arg in c['steps']:
        stage=d/sub;stage.mkdir(exist_ok=True); script=stage/name
        shutil.copyfile(HERE/'steps'/sub/name,script)
        extra={'root':[str(root)],'stage':[str(stage)],'none':[]}[arg]
        cmd=([str(a.blender.resolve()),'-b','--factory-startup','-t','4','--python-exit-code','1','--python',str(script),'--'] if tool=='blender' else [sys.executable,'-B',str(script)])+extra
        with (root/(sub+'-'+name+'.log')).open('wb') as log:
            result=subprocess.run(cmd,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
        require(not result.returncode,'Failed: '+sub+'/'+name)
    rows=json.loads((d/'Native-Lorencia-Ring-Palette-0618'/'manifest.json').read_text())
    payload={row['key']:Path(row['after']).resolve() for row in rows}
    local_light=root/'light-bake'/'TerrainLight.OZB';local_light.parent.mkdir()
    command=[str(a.powershell.resolve()),'-NoProfile','-File',str(HERE/'steps'/'bake-local-light.ps1'),'-InputLight',str(stock/'World1/TerrainLight.OZJ'),'-OutputLight',str(local_light)]
    with (root/'light-bake.log').open('wb') as log:
        result=subprocess.run(command,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
    require(not result.returncode and b'changed=35' in (root/'light-bake.log').read_bytes(),'Localized lighting bake failed.')
    payload['World1/TerrainLight.OZB']=local_light
    checked={}
    for k,h in c['output'].items():
        f=payload[k];require(f.is_relative_to(root),'Generated path escapes the new workspace.')
        actual=sha(f);require(actual==h,f'Hash mismatch for {k}: {actual}')
        checked[k]=actual
    # This map intentionally excludes all separately handled north-pier/grille/flag edits.
    # It uses temporary developer slots and never stages an installable Data tree.
    f=payload['World1/EncTerrain1.obj']; require(f.is_relative_to(root),'Map path escapes work directory.')
    checked['World1/EncTerrain1.obj']=sha(f)
    if 'ring_only_map' in c:
        require(sha(f)==c['ring_only_map'], 'Unexpected ring-only placement map.')
    (root/'proof.json').write_text(json.dumps({'expected_outputs':checked,'not_installable_without_optional_model_registration':True,'excluded':['north flags','north piers and grilles','stock image or model distributions','global light filter'],'stock_OZJ_policy':'In a future validated isolated Data tree only, replace World1/TerrainLight.OZJ with the generated OZB. This proof builder does not touch an installed client.'},indent=2)+'\n')
    print(f'Verified {len(checked)} reconstructable files in {root}; no game installation changes.')
if __name__=='__main__':main()
