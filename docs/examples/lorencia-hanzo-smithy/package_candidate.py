"""Package only verified artwork, manifest and offline tools."""
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

import forge

TOOLS = ("forge.py", "placement.json", "README.md", "test_forge.py", "package_candidate.py")


def archive(files):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as output:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, data)
    with ZipFile(buffer) as check:
        forge.require(set(check.namelist()) == set(files), "Archive file list differs")
        for name, data in files.items():
            forge.require(check.read(name) == data, f"Archive mismatch in {name}")
    return buffer.getvalue()


if __name__ == "__main__":
    art, manifest, destination = map(Path, sys.argv[1:])
    assets = forge.artwork(art, manifest)
    files = {"Data/" + path.as_posix(): data for path, data in assets.items()}
    files["v13.json"] = manifest.read_bytes()
    for name in TOOLS:
        files["tools/LorenciaForge/" + name] = Path(__file__).with_name(name).read_bytes()
    result = archive(files)
    forge.require(result == archive(files), "Archive differs on second pass")
    with destination.open("xb") as target:
        target.write(result)
    forge.require(destination.read_bytes() == result, "Archive write failed")
    print(len(files), len(result), forge.digest(result))
