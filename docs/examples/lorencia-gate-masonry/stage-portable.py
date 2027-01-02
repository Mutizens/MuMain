import argparse,hashlib,json,shutil,struct
from pathlib import Path
KEY=bytes.fromhex("D17352F6D29ACB273EAF593137B3E7A2")
def cipher(data,encrypt=False):
    state=94
    out=bytearray()
    for i,b in enumerate(data):
        z=((b+state)&255)^KEY[i%16] if encrypt else ((b^KEY[i%16])-state)&255
        out.append(z);state=(61+(z if encrypt else b))&255
    return bytes(out)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("completed_work",type=Path)
    a=cli.parse_args()
    root=a.completed_work.resolve()
    c=json.loads(Path(__file__).with_name("pinned-inputs.json").read_text())
    require(json.loads((root/"verified-output.json").read_text())==c["output"],"Exact approved build not verified.")
    stock=root/"MuMain-Lorencia-Paving-ExactAB-20261217"/"Data"
    key="World1/EncTerrain1.obj"
    require(sha(stock/key)==c["stock"][key],"Unexpected stock map.")
    rows=json.loads((root/"Lorencia-From-Scratch-1508"/"Native-Northgate-Dark-Stone-0610"/"manifest.json").read_text())
    srcs={row["key"]:Path(row["after"]).resolve() for row in rows}
    require(set(srcs)==set(c["output"]),"Unexpected manifest paths.")
    for k,src in srcs.items():require(src.is_relative_to(root) and sha(src)==c["output"][k],f"Unverified output: {k}")
    vanilla=cipher((stock/key).read_bytes()); exact=cipher(srcs[key].read_bytes())
    require(vanilla[:4]==exact[:4]==struct.pack("<BBH",0,1,2870),"Unexpected placement format.")
    def indexes(data,t): return [r for r in range(2870) if struct.unpack_from("<h",data,4+30*r)[0]==t]
    require(not indexes(vanilla,100) and not indexes(vanilla,106),"Stock slots no longer unused.")
    require(not indexes(exact,100),"Portable grille slot already used.")
    allowed = (1776,1777,1778,1780,1784,1785)
    changed=bytearray(vanilla)
    for r in allowed:
        off=4+30*r
        changed[off:off+30]=exact[off:off+30]
        if r in (1778,1780):
            require(struct.unpack_from("<h",changed,off)[0]==134,"Unexpected approved grille.")
            struct.pack_into("<h",changed,off,100)
    actual=[r for r in range(2870) if vanilla[4+30*r:34+30*r]!=changed[4+30*r:34+30*r]]
    require(actual==list(allowed) and indexes(changed,100)==[1778,1780],"Unexpected north-gate scope.")
    require(indexes(vanilla,106)==indexes(changed,106),"The well slot is not part of this overlay.")
    result=cipher(changed,True);require(cipher(result)==changed,"Cipher roundtrip failed.")
    stage=root/"portable-preview"/"Data"
    stage.mkdir(parents=True)
    art = {"Object1/InnRoof1469.bmd","Object1/StoneWall05.bmd","Object1/LcBrIron.OZJ",
           "Object1/LcWestRecess.OZJ","Object1/LcNorthAsh.OZJ","Object1/LcNorthBase.OZJ","Object1/LcNorthCap.OZJ"}
    require(art <= set(srcs),"Missing north gate art.")
    for k in sorted(art):
        src=srcs[k]
        output=stage/("Object1/Carriage03.bmd" if k=="Object1/InnRoof1469.bmd" else k)
        output.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,output)
        require(sha(output)==c["output"][k],f"Copy failed: {k}")
    (stage/key).parent.mkdir()
    (stage/key).write_bytes(result)
    (root/"portable-output.json").write_text(json.dumps({f.relative_to(stage).as_posix():sha(f) for f in sorted(stage.rglob("*")) if f.is_file()},indent=2)+"\n")
    print("North gate staged: six records; no ring-wide placements or lighting; grilles use unused stock type 100.")
if __name__=="__main__":main()
