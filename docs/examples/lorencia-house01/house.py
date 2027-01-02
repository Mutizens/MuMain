"""Build, check or try the optional Lorencia House01 art set."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OBJECTS = Path("Data/Object1")
MODEL = "House01.bmd"
STOCK = "6b8b9a4972ac3dab598f8fb079e93760d89e1220dae27d15878dc4fdb852a0d5"
EXPECTED = {
    "lh1_ashlar.OZJ": "7cc5663e0a01da2a1bdc8f7ef8e86161f721a82b6b3fab27f38ff7ee7682df0f",
    "lh1_door.OZJ": "2a753adb8ef7e64b3348a537572126128e3f4d4bef1db1e9139b1dbbd42842f0",
    "lh1_oak.OZJ": "4cac0d1a9063afcf3e13d6de304a0f66db520800c00d249d8526024350dcd779",
    "lh1_slate.OZJ": "d386f533459dbe01ed04e695c60d8348f9bae9b95a2f00f1c9f3cd18cf0fe2ed",
    MODEL: "1a9323b098caf73a89ef69d67bb549c74af117d309e13d380271abbe354968b1",
}


def checked(path, digest):
    content = path.read_bytes()
    if sha256(content).hexdigest() != digest:
        raise ValueError(f"Unexpected SHA-256 for {path}")
    return content


def check(root):
    return {name: checked(root / OBJECTS / name, digest)
            for name, digest in EXPECTED.items()}


def generate(root):
    from geometry import model
    from materials import paint

    stock = checked(REPO / "src/bin" / OBJECTS / MODEL, STOCK)
    root.mkdir()
    output = root / OBJECTS
    output.mkdir(parents=True)
    with TemporaryDirectory() as scratch:
        paint(Path(scratch))
        subprocess.run(["pwsh", "-NoProfile", "-File", str(HERE / "encode.ps1"), scratch],
                       check=True)
        for name in EXPECTED:
            if name != MODEL:
                (output / name).write_bytes(checked(Path(scratch) / name, EXPECTED[name]))
    (output / MODEL).write_bytes(model(stock))
    check(root)


def client_objects(root):
    directory = root / OBJECTS
    if directory.resolve() != directory or not directory.is_dir():
        raise ValueError("Use a private copy without directory links")
    for name in [*EXPECTED, MODEL + ".stock"]:
        path = directory / name
        if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
            raise ValueError(f"Linked file: {path}")
    return directory


def install(root):
    files = check(HERE)
    directory = client_objects(root)
    original = directory / MODEL
    checked(original, STOCK)
    backup = directory / (MODEL + ".stock")
    if backup.exists() or any((directory / n).exists() for n in files if n != MODEL):
        raise FileExistsError("Use a clean client copy")
    original.rename(backup)
    try:
        for name, content in files.items():
            with (directory / name).open("xb") as target:
                target.write(content)
        check(root)
    except Exception:
        print(f"Installation interrupted. Original saved in {backup}")
        raise


def restore(root):
    directory = client_objects(root)
    backup = directory / (MODEL + ".stock")
    checked(backup, STOCK)
    check(root)
    backup.replace(directory / MODEL)
    checked(directory / MODEL, STOCK)
    for name in EXPECTED:
        if name != MODEL:
            (directory / name).unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = {"check": check, "generate": generate, "install": install, "restore": restore}
    parser.add_argument("action", choices=actions)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    root = args.directory.resolve()
    if args.action != "check" and root.is_relative_to(REPO):
        parser.error("Choose a directory outside the checkout")
    actions[args.action](root)
    print(f"{args.action} passed for {root}")
