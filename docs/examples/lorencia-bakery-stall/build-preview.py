"""Reproduce the approved orientation from the local Lorencia stall study."""

import argparse
import hashlib
import math
from pathlib import Path
import struct

START_SHA = "A74F65E595D3B074DD4C2E3C686F9B3221463FED9BD5DB4865E3634293B02827"
FINAL_SHA = "F2A8288968FA432EC6B4142977A6F056BAB14AFE7299930CE5EDC2B1C734F711"
MESHES = {2: b"MuStallWeave.jpg", 24: b"LhztOak.jpg", 34: b"MuStallGoods.jpg"}
HEADER_SIZE = 42
VERTEX_SIZE = 16
NORMAL_SIZE = 20

def sha(data):
    return hashlib.sha256(data).hexdigest().upper()

def mesh_spans(data):
    if data[:4] != b"BMD\x0a" or struct.unpack_from("<h", data, 36)[0] != 35:
        raise ValueError("Unexpected local House03 model layout")
    offset = HEADER_SIZE
    for index in range(35):
        vertices, normals, uv, faces, _ = struct.unpack_from("<5h", data, offset)
        start = offset + 10
        end = start + VERTEX_SIZE * vertices + NORMAL_SIZE * normals + 8 * uv + 64 * faces + 32
        if min(vertices, normals, uv, faces) < 0 or end > len(data):
            raise ValueError("Invalid mesh span")
        yield index, offset, start, end, vertices, normals, uv, faces
        offset = end

def rotate_group(data, angle, pivot_x, pivot_y, shift_x=0, shift_y=0):
    result = bytearray(data)
    sine, cosine = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    for index, _, start, end, vertices, normals, uv, faces in mesh_spans(data):
        if index not in MESHES:
            continue
        texture = data[end - 32:end].split(b"\0", 1)[0]
        if texture != MESHES[index] or vertices != normals or vertices != uv or vertices != 3 * faces:
            raise ValueError("Unexpected stall mesh")
        for j in range(vertices):
            pos = start + VERTEX_SIZE * j + 4
            x, y = struct.unpack_from("<ff", data, pos)
            x, y = x - pivot_x, y - pivot_y
            struct.pack_into(
                "<ff", result, pos,
                cosine * x - sine * y + pivot_x + shift_x,
                sine * x + cosine * y + pivot_y + shift_y,
            )
        start_normals = start + VERTEX_SIZE * vertices
        for j in range(normals):
            pos = start_normals + NORMAL_SIZE * j + 4
            x, y = struct.unpack_from("<ff", data, pos)
            # Match the preview exporter's positive representation of zero.
            struct.pack_into(
                "<ff", result, pos,
                cosine * x - sine * y + 0.0, sine * x + cosine * y + 0.0,
            )
    return bytes(result)

def build_model(original):
    if sha(original) != START_SHA:
        raise ValueError("Input must be the exact local open-canopy preview, not stock House03.bmd")
    sine, cosine = math.sin(math.radians(-14)), math.cos(math.radians(-14))
    px, py = -313 * cosine + 212 * sine, -313 * sine - 212 * cosine
    facing = rotate_group(original, 24, px, py)
    right = rotate_group(facing, -8, px, py, 575, -213)
    approved = rotate_group(right, 180, px + 575, py - 213)
    if sha(approved) != FINAL_SHA:
        raise ValueError("Output does not match the reviewed model")
    last = HEADER_SIZE
    for index, offset, _, end, *_ in mesh_spans(original):
        if index not in MESHES and approved[offset:end] != original[offset:end]:
            raise ValueError("A non-stall mesh changed")
        last = end
    if approved[:HEADER_SIZE] != original[:HEADER_SIZE] or approved[last:] != original[last:]:
        raise ValueError("The model header or rig changed")
    return approved

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local open-canopy House03.bmd")
    parser.add_argument("output", type=Path, help="New preview file; must not exist")
    args = parser.parse_args()
    try:
        model = build_model(args.input.read_bytes())
        with args.output.open("xb") as handle:
            handle.write(model)
    except (OSError, ValueError, struct.error) as error:
        parser.exit(1, f"{error}\n")
    print(f"{sha(model)}  {args.output.name}")

if __name__ == "__main__":
    main()
