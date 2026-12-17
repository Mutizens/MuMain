"""Generate or verify a standalone Lorencia forge overlay."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

HEADER = struct.Struct("<BBH")
OBJECT = struct.Struct("<h7f")
KEY = bytes.fromhex("D17352F6D29ACB273EAF593137B3E7A2")
INITIAL = 0x5E
STEP = 0x3D
SIDE = 256
LAYER = SIDE * SIDE
MAP_HEADER = bytes([0, 1])
MODEL = "Well01.bmd"
MESH = struct.Struct("<5h")
NAME_SIZE = 32
OZJ_HEADER = 24


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def transform(data, *, encode):
    previous = INITIAL
    result = bytearray()
    for i, value in enumerate(data):
        mask = KEY[i % len(KEY)]
        if encode:
            output = ((value + previous) & 255) ^ mask
        else:
            output = ((value ^ mask) - previous) & 255
        result.append(output)
        previous = STEP + (output if encode else value)
    return result


def terrain(data, recipe):
    require(data.startswith(MAP_HEADER) and len(data) == len(MAP_HEADER) + 3 * LAYER,
            "Unsupported terrain format")
    for x, y in recipe["suppressGrass"]:
        require(0 <= x < SIDE and 0 <= y < SIDE, "Tile outside terrain")
        tile = len(MAP_HEADER) + y * SIDE + x
        alpha = tile + 2 * LAYER
        require(data[alpha] == 0, "Tile already blended")
        data[tile + LAYER] = data[tile]
        data[alpha] = 1
    return data


def objects(data, recipe):
    version, world, count = HEADER.unpack_from(data)
    records = list(OBJECT.iter_unpack(data[HEADER.size:]))
    require((version, world, count) == (0, 1, len(records)), "Unsupported object list")
    require(all(row[0] != recipe["modelSlot"] for row in records), "Occupied model slot")
    removed = set(recipe["remove"])
    edits = recipe["replace"]
    output = [edits.get(str(i), row) for i, row in enumerate(records) if i not in removed]
    output.extend(recipe["append"])
    return HEADER.pack(version, world, len(output)) + b"".join(OBJECT.pack(*row) for row in output)


def maps(stock):
    recipe = json.loads(Path(__file__).with_name("placement.json").read_bytes())
    require(recipe["formatVersion"] == 1, "Unsupported placement version")
    result = {}
    for ext, patch in (("map", terrain), ("obj", objects)):
        path = Path("World1") / f"EncTerrain1.{ext}"
        source = (stock / path).read_bytes()
        require(digest(source) == recipe["stock"][ext], f"Wrong stock SHA-256 for {path}")
        plain = transform(source, encode=False)
        generated = transform(patch(plain, recipe), encode=True)
        require(digest(generated) == recipe["output"][ext], f"Unexpected result for {path}")
        result[path] = generated
    return result


def texture_names(model):
    # The pilot exporter writes unencrypted BMD v10 with one bone and one action.
    signature, count, bones, actions = struct.unpack_from("<4s32x3h", model)
    require((signature, bones, actions) == (b"BMD\n", 1, 1) and count > 0, "Unsupported BMD")
    offset = struct.calcsize("<4s32x3h")
    for index in range(count):
        vertices, normals, coords, triangles, material = MESH.unpack_from(model, offset)
        require(min(vertices, normals, coords, triangles) > 0 and material == index,
                f"Invalid mesh {index}")
        offset += MESH.size + vertices * 16 + normals * 20 + coords * 8 + triangles * 64
        name = model[offset:offset + NAME_SIZE].split(b"\0")[0].decode("ascii")
        require(name == f"lf{index:02}.jpg", f"Unexpected texture reference {name}")
        yield f"lf{index:02}.OZJ"
        offset += NAME_SIZE
    require(len(model) == offset + struct.calcsize("<hBB32sh6f"), "Invalid BMD trailer size")


MUX_2K = b"MUX\x02"
JPEG_FRAME = {0xC0, 0xC1, 0xC2}
JPEG_SCAN = 0xDA


def texture_size(name, data):
    jpeg = memoryview(data)[OZJ_HEADER:]
    require(jpeg[:2] == b"\xff\xd8" and jpeg[-2:] == b"\xff\xd9",
            f"Invalid OZJ envelope for {name}")
    offset = 2
    while offset + 4 <= len(jpeg):
        prefix, marker, length = struct.unpack_from(">BBH", jpeg, offset)
        end = offset + 2 + length
        require(prefix == 255 and length >= 2 and end <= len(jpeg), f"Bad JPEG segment in {name}")
        if marker == JPEG_SCAN:
            break
        if marker in JPEG_FRAME:
            require(length >= 8, f"Short JPEG frame in {name}")
            height, width = struct.unpack_from(">HH", jpeg, offset + 5)
            require(height == width and width in (1024, 2048), f"Unexpected dimensions in {name}")
            if width == 2048:
                require(data.startswith(MUX_2K), f"Expected MUX and raw byte 2 in {name}")
            else:
                require(not data.startswith(b"MUX"), f"Unexpected MUX in {name}")
            return str(width)
        offset = end
    raise ValueError(f"No JPEG frame in {name}")


def artwork(directory, manifest):
    lock = json.loads(manifest.read_bytes())
    require(lock["formatVersion"] == 1, "Unsupported asset manifest")
    model_path = Path("Object1") / MODEL
    result = {model_path: (directory / model_path).read_bytes()}
    sizes = Counter()
    for name in texture_names(result[model_path]):
        path = model_path.parent / name
        data = (directory / path).read_bytes()
        sizes[texture_size(name, data)] += 1
        result[path] = data
    if "textureCounts" in lock:
        require(dict(sizes) == lock["textureCounts"], "Unexpected texture counts")
    hashes = {path.name: digest(data) for path, data in result.items()}
    require(hashes == lock["files"], "Asset set differs from manifest")
    return result


def verify(root, expected):
    actual = {p.relative_to(root) for p in root.rglob("*") if p.is_file()}
    require(actual == expected.keys(), "Missing or extra overlay files")
    for path, data in expected.items():
        require((root / path).read_bytes() == data, f"Mismatch in {path}")


def run(stock, art, manifest, output, check=False):
    expected = maps(stock) | artwork(art, manifest)
    root = output / "Data"
    if not check:
        for source in (stock, art):
            require(not output.resolve().is_relative_to(source.resolve()), "Output inside input")
        output.mkdir()
        for path, data in expected.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
    verify(root, expected)
    return len(expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stock", "art", "manifest", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="Verify existing output read-only")
    args = parser.parse_args()
    try:
        print(f"Verified {run(**vars(args))} files")
    except (OSError, ValueError, KeyError, struct.error) as error:
        parser.error(str(error))
