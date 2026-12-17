"""Verify the two fixed assets and optionally create a fresh overlay."""
import argparse
import hashlib
from pathlib import Path

EXPECTED = {
    "TileGround02.OZJ": "5d4291500822b5874d8f24d414197820f09c4e48d659f722db9728d9a09cc672",
    "TileGround03.OZJ": "148ee737edf1b8c2277fa3f7c7e62f273632135437b7684266ebae9e9d9e087c",
}


def verified(root):
    files = {}
    for name, digest in EXPECTED.items():
        path = root / "Data" / "World1" / name
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch for {path}")
        files[name] = data
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", type=Path, metavar="NEW_DIRECTORY")
    target = parser.parse_args().install
    try:
        files = verified(Path(__file__).parent)
        if target is not None:
            target.mkdir()
            dest = target / "Data"
            dest.mkdir()
            dest /= "World1"
            dest.mkdir()
            for name, data in files.items():
                with (dest / name).open("xb") as stream:
                    stream.write(data)
            verified(target)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("Verified both SHA-256 hashes", target or "(package)")


if __name__ == "__main__":
    main()
