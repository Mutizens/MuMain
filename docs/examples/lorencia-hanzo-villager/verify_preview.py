"""Check the exact Hanzo preview files before installing them in a test copy."""

import argparse
import hashlib
from pathlib import Path

EXPECTED = {
    "Smith01.bmd": "4df32006907eae5ba6ca9fb050a4ed52d396396dabd8ebb1d51b9c81985e2daa",
    "fvbody.OZJ": "95da6721f6a7d8299f6aa98b2e50ea92787d6e89f244d444587a9b58ba511e4c",
    "fvprops.OZJ": "524f98b97c8aee9ca6e4e3ccb3bcc948ef69daeec3d1012ddccbe4a3b826c2d2",
}


def verify(npc_dir: Path) -> None:
    for name, expected in EXPECTED.items():
        path = npc_dir / name
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"{name}: does not match the reviewed Hanzo preview")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "npc_dir",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parent / "Data" / "NPC",
        help="optional Data/NPC directory of a disposable runtime copy",
    )
    args = parser.parse_args()
    try:
        verify(args.npc_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print("All three Hanzo preview files match the tested assets.")


if __name__ == "__main__":
    main()
