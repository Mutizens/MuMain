"""Reproduce the two optional market facades without modifying game data."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "hashes.json").read_text(encoding="utf-8"))

def verify(directory, expected):
    for name, digest in expected.items():
        path = directory / name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Missing file or hash mismatch: {path}")

def run(blender, script, source, output):
    subprocess.run(
        [str(blender), "--background", "--factory-startup", "--python-exit-code", "1",
         "--python", str(HERE / script), "--", str(source), str(output)],
        check=True,
    )

def build(blender, stock, output):
    if output.exists() or stock.is_relative_to(output) or output.is_relative_to(stock):
        raise ValueError("Use a new output directory separate from stock Data/Object1.")
    verify(stock, PINS["input"])
    with TemporaryDirectory(prefix="lorencia-facade-") as directory:
        work = Path(directory)
        masonry = work / "masonry" / "Data" / "Object1"
        window = work / "window" / "Data" / "Object1"
        shutter = work / "shutter" / "Data" / "Object1"
        run(blender, "build-masonry.py", stock, work / "masonry")
        run(blender, "build-amber-window.py", masonry, work / "window")
        run(blender, "build-oak-shutters.py", masonry, work / "shutter")
        sources = {
            "HouseWall01.bmd": window, "HouseWall04.bmd": shutter,
            "lcWindowLattice.OZJ": window, "lcOakShutter.OZJ": shutter,
            "lcFacadeBeam.OZJ": masonry, "lcHewnStone.OZJ": masonry,
        }
        staged = work / "stage"
        staged.mkdir()
        for name, source in sources.items():
            shutil.copyfile(source / name, staged / name)
        verify(staged, PINS["output"])
        output.mkdir(parents=False, exist_ok=False)
        dest = output / "Data" / "Object1"
        dest.mkdir(parents=True)
        for name in sorted(sources):
            shutil.copyfile(staged / name, dest / name)
    verify(dest, PINS["output"])
    print(f"Verified the six native-tested facade files in {dest}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blender", type=Path)
    parser.add_argument("stock_object1", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.blender.resolve(strict=True), args.stock_object1.resolve(strict=True),
          args.output.resolve())

if __name__ == "__main__":
    main()
