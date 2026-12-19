import argparse,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def copy(src,dst,h):
    require(src.is_file() and sha(src)==h,f"Unrecognized input: {src}")
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)
def main():
    cli=argparse.ArgumentParser()
    for key in ["stock-data","fort","stone","blender","work"]:cli.add_argument("--"+key,type=Path,required=True)
    a=cli.parse_args()
    require(sys.flags.optimize==0,"Do not run with Python optimization.")
    c=json.loads((here/"pinned-inputs.json").read_text())
    root=a.work.resolve();root.mkdir()
    d=root/"Lorencia-From-Scratch-1508";d.mkdir()
    st=root/"MuMain-Lorencia-Paving-ExactAB-20261217"/"Data"
    for k,h in c["stock"].items():copy(a.stock_data/k,st/k,h)
    for k,h in c["fort"].items():copy(a.fort/k,d/"Samlet-PolyHaven-Fort-0139"/k,h)
    copy(a.stone,d/"Native-Bridge-Slate-0255"/"stone_tiles_02.jpg",c["stone"])
    env={**os.environ,"TEMP":str(root),"TMP":str(root),"PYTHONOPTIMIZE":""}
    for sub,name,tool,arg in c["steps"]:
        stage=d/sub;stage.mkdir(exist_ok=True)
        src=stage/name;shutil.copyfile(here/"steps"/sub/name,src)
        extra={"root":[str(root)],"stage":[str(stage)],"none":[]}[arg]
        cmd=([str(a.blender.resolve()),"-b","--factory-startup","--python-exit-code","1","--python",str(src),"--"] if tool=="blender" else [sys.executable,"-B",str(src)])+extra
        with (root/(sub+"-"+name+".log")).open("wb") as log:
            result=subprocess.run(cmd,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
        require(not result.returncode,"Failed: "+sub+"/"+name)
    rows=json.loads((d/"Native-Northgate-Dark-Stone-0610"/"manifest.json").read_text())
    require(len(rows)==len(c["output"]) and {row["key"] for row in rows}==set(c["output"]),"Unexpected manifest.")
    checked={}
    for row in rows:
        k=row["key"];src=Path(row["after"]).resolve()
        require(src.is_relative_to(root),"Invalid generated path.")
        check=sha(src);require(check==c["output"][k],f"Hash mismatch: {k}: {check}")
        checked[k]=check
    (root/"verified-output.json").write_text(json.dumps(checked,indent=2)+"\n")
    print(f"Verified {len(checked)} exact assets (proof only, not staged for installation).")
if __name__=="__main__":main()
