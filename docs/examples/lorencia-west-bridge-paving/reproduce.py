"""Stage the tested Lorencia west bridge deck in a new directory."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile

import bpy
import numpy as np


SIDE = 256
CELLS = SIDE * SIDE
MAP_LENGTH = 2 + 3 * CELLS
LAYER_START = 2
LOR_EMBEDDED_MAP_NUMBER = 1
OLD_STONE_SLOT = 3
NEW_STONE_SLOT = 14
WEST_CELLS = tuple((x, y) for y in range(126, 130) for x in range(96, 112))
HEADER_BYTES = 24
ATLAS_SIZE = 1024
PIXELS_PER_CELL = 64
MAP_KEY = bytes.fromhex("D17352F6D29ACB273EAF593137B3E7A2")
ATTRIBUTE_XOR = (252, 207, 171)
ROLL_START, ROLL_OFFSET = 94, 61
BLOB_HASHES = {
    "EncTerrain1.map": "0a41f3349c3b50efcbfc7559bf389b611668ad4cba315dfee13310c00af81a54",
    "EncTerrain1.att": "d294c19748c69ee6b0a1a3d2811329c410ecad1a380059474c9a769c38fe6306",
}
OUTPUTS = {
    "EncTerrain1.map": "04f15567a56db2a8fb27b4c24f1a5231f6bdc6ab6630c4169c753e34cba08011",
    "ExtTile01.OZJ": "2c50dd54811fa23952fa0ff69ab46ce1d6a5215ab3dec1b4c4afbe2d307655a6",
}
SCAN_BYTES = 2104557
SCAN_MD5 = "6cffb23576480d8de7feccea69fdcfd8"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def cipher(blob, encode=False):
    """Match MapFileCipher for the untagged stock mapping."""
    key_index = len(MAP_KEY)
    rolling = ROLL_START
    result = bytearray()
    for i, value in enumerate(blob):
        key = MAP_KEY[i % key_index]
        output = ((value + rolling) & 255) ^ key if encode else ((value ^ key) - rolling) & 255
        result.append(output)
        rolling = (ROLL_OFFSET + (output if encode else value)) & 255
    return result


def read_checked(path, expected):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, f"Unexpected {path.name} checksum")
    return data


def write_west_mapping(world, target):
    raw = read_checked(world / "EncTerrain1.map", BLOB_HASHES["EncTerrain1.map"])
    painted = cipher(raw)
    require(len(painted) == MAP_LENGTH and painted[:2] == bytes((0, LOR_EMBEDDED_MAP_NUMBER)),
            "Unexpected Lorencia mapping header")
    require(cipher(painted, encode=True) == raw, "Mapping input did not round trip")
    require(NEW_STONE_SLOT not in painted[LAYER_START:LAYER_START + 2 * CELLS] and
            not any(path.stem.lower() == "exttile01" for path in world.iterdir()),
            "The local Lorencia ExtTile01 slot is in use")
    attrs = cipher(read_checked(world / "EncTerrain1.att", BLOB_HASHES["EncTerrain1.att"]))
    decoded_attrs = bytes(value ^ ATTRIBUTE_XOR[i % len(ATTRIBUTE_XOR)] for i, value in enumerate(attrs))
    require(decoded_attrs[:4] == bytes((0, LOR_EMBEDDED_MAP_NUMBER, 255, 255)),
            "Unexpected Lorencia attribute header")
    flags = struct.unpack_from("<65536H", decoded_attrs, 4)
    changed = set()
    original = bytes(painted)
    for x, y in WEST_CELLS:
        i = x + SIDE * y
        first = LAYER_START + i
        second = first + CELLS
        require(flags[i] == 1 and painted[first] == OLD_STONE_SLOT and painted[second] in (0, 1, 2, 3, 255),
                f"Unexpected deck cell ({x}, {y})")
        painted[first] = painted[second] = NEW_STONE_SLOT
        changed.update((first, second))
    actual = {i for i, (old, new) in enumerate(zip(original, painted)) if old != new}
    require(actual == changed, "Unexpected non-deck mapping modification")
    target.write_bytes(cipher(painted, encode=True))


def read_pixels(path):
    img = bpy.data.images.load(str(path), check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    width, height = map(int, img.size)
    values = np.empty(width * height * 4, np.float32)
    img.pixels.foreach_get(values)
    bpy.data.images.remove(img)
    return values.reshape(height, width, 4)[:, :, :3]


def stock_atlas(world, name, scratch):
    jpg = scratch / f"{name}.jpg"
    payload = (world / f"{name}.OZJ").read_bytes()[HEADER_BYTES:]
    require(payload.startswith(bytes.fromhex("ffd8")), f"Expected an original JPG payload in {name}")
    jpg.write_bytes(payload)
    pixels = read_pixels(jpg)
    y, x = np.ogrid[0:ATLAS_SIZE, 0:ATLAS_SIZE]
    return pixels[y % pixels.shape[0], x % pixels.shape[1]]


def smooth(values):
    t = np.clip(values, 0, 1)
    return t * t * (3 - 2 * t)


def scanned_atlas(source):
    signed = source.read_bytes()
    require(len(signed) == SCAN_BYTES and hashlib.md5(signed).hexdigest() == SCAN_MD5,
            "The Poly Haven 2K JPEG does not match the pinned CC0 source")
    original = read_pixels(source)
    require(original.shape == (2048, 2048, 3), "Expected a square 2K diffuse scan")
    basis = original.reshape(512, 4, 512, 4, 3).mean(axis=(1, 3))
    gray = (basis[:, :, 0] * .30 + basis[:, :, 1] * .59 + basis[:, :, 2] * .11)[:, :, None]
    basis = (basis * .76 + gray * .24) * np.array([.88, .86, .84], np.float32)
    pixels = np.tile(basis, (2, 2, 1))
    y, x = np.ogrid[0:ATLAS_SIZE, 0:ATLAS_SIZE]
    broad = (.96 + .06 * np.sin(2 * np.pi * x / ATLAS_SIZE) * np.cos(2 * np.pi * y / ATLAS_SIZE)
             + .035 * np.cos(2 * np.pi * (y * 2 + x) / ATLAS_SIZE))
    pixels *= broad[:, :, None]
    weathering = np.tile((gray.mean(axis=2) - gray.mean()) * .55, (2, 2))
    return pixels, weathering


def landings(pixels, weathering, outer_track, town_paving):
    y, x = np.ogrid[0:ATLAS_SIZE, 0:ATLAS_SIZE]
    taper_width = 87
    seam_inset = 8
    drift = weathering * 43
    left = smooth((x - seam_inset + drift) / taper_width)
    right = smooth((ATLAS_SIZE - 1 - x - seam_inset + drift) / taper_width)
    pixels = pixels * left[:, :, None] + outer_track * (1 - left[:, :, None])
    pixels = pixels * right[:, :, None] + town_paving * (1 - right[:, :, None])
    for column in (PIXELS_PER_CELL, ATLAS_SIZE - PIXELS_PER_CELL):
        strip = np.abs(x - column + (np.sin(y * .19) + np.sin(y * .066)) * 1.2)
        cap = smooth((8.5 - strip) / 3.3) * .63
        edging = (np.repeat(pixels[:, column:column + 1, :], ATLAS_SIZE, axis=1) * .86
                  + np.array((.046, .043, .039), dtype=np.float32))
        pixels = pixels * (1 - cap[:, :, None]) + edging * cap[:, :, None]
    return np.clip(pixels, 0, 1)


def write_texture(world, source, target, scratch):
    pixels, weathering = scanned_atlas(source)
    pixels = landings(pixels, weathering, stock_atlas(world, "TileGrass02", scratch),
                      stock_atlas(world, "TileGround02", scratch))
    rgba = np.ones((ATLAS_SIZE, ATLAS_SIZE, 4), np.float32)
    rgba[:, :, :3] = pixels
    img = bpy.data.images.new("West Lorencia bridge - scanned weathered flagstone",
                              ATLAS_SIZE, ATLAS_SIZE, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.ascontiguousarray(rgba).reshape(-1))
    img.file_format = "JPEG"
    jpeg = scratch / "West-Bridge-Scan-Atlas.jpg"
    img.filepath_raw = str(jpeg)
    img.save()
    bpy.data.images.remove(img)
    raw = jpeg.read_bytes()
    require(raw.startswith(bytes.fromhex("ffd8")), "Generated atlas is not a JPEG")
    target.write_bytes(bytes(HEADER_BYTES) + raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Pristine MuMain Data directory")
    parser.add_argument("--scan", type=Path, required=True, help="Pinned Poly Haven 2K diffuse JPEG")
    parser.add_argument("--output", type=Path, required=True, help="New staging directory outside the client")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    data, output = args.data.resolve(strict=True), args.output.resolve()
    require(not output.exists() and not output.is_relative_to(data),
            "Use a new staging directory outside the supplied Data directory")
    maps = json.loads((data / "Maps" / "Maps.json").read_text(encoding="utf-8-sig"))
    lorencia = next((entry for entry in maps["maps"] if 0 in entry["maps"]), None)
    require(lorencia and lorencia["maps"] == [0] and lorencia.get("tileLayout", "classic") == "classic"
            and lorencia.get("extTiles", 16) >= 1, "Expected the classic Lorencia ExtTile layout")
    world = data / "World1"
    with tempfile.TemporaryDirectory() as work:
        scratch = Path(work)
        write_west_mapping(world, scratch / "EncTerrain1.map")
        write_texture(world, args.scan.resolve(strict=True), scratch / "ExtTile01.OZJ", scratch)
        verified = {name: read_checked(scratch / name, digest) for name, digest in OUTPUTS.items()}
        output.mkdir()
        target = output / "World1"
        target.mkdir()
        for name, blob in verified.items():
            with (target / name).open("xb") as file:
                file.write(blob)
    print("Staged two verified west bridge visual files. No input files were modified.")


if __name__ == "__main__":
    main()
