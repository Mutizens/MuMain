"""Rebuild or check the optional Lorencia well. No client installation is modified."""

import argparse
import hashlib
import subprocess
import tempfile
from math import cos, hypot, pi, sin, sqrt, tau
from pathlib import Path
from random import Random
from struct import pack

HERE = Path(__file__).resolve().parent
SEED = 107
STATIC_RIG_BYTES = 62
MESH_TRIANGLES = 330
STOCK_HASH = "1b5649c5b2f49010ab4621a11ed322d8dbdc10d2cfd811b0e3129fd3ac8c92b8"
EXPECTED = {
    "Well02.bmd": "09feef4759e03fc426d5fb5102066fc373bfe19e19af3ad2d468d08458e7e167",
    "AgWell107B.OZJ": "7ce83030f093ae6a2e9112bdf26a5e8f4df119b1e9dc829a8b0a35c9d0e19d4c",
}


rng = Random(SEED)


def add(a, b):
    return tuple((x + y for x, y in zip(a, b)))


def mul(a, t):
    return tuple((x * t for x in a))


def sub(a, b):
    return add(a, mul(b, -1))


def dot(a, b):
    return sum((x * y for x, y in zip(a, b)))


def cross(a, b):
    return tuple((a[i - 2] * b[i - 1] - a[i - 1] * b[i - 2] for i in range(3)))


def unit(a):
    return mul(a, 1 / sqrt(dot(a, a)))


def circle(r, t, z):
    return (r * cos(t), r * sin(t), z)
faces = []


def face(m, *p):
    for i in range(1, len(p) - 1):
        faces.append((m, [p[0], p[i], p[i + 1]], [0, i, i + 1], len(p)))


def loft(m, a, b, cap=True):
    for i in range(len(a)):
        face(m, a[i - 1], a[i], b[i], b[i - 1])
    if cap:
        face(m, *a[::-1])
        face(m, *b)


def rod(m, a, b, r, n=4):
    d = unit(sub(b, a))
    u = unit(cross(d, (0, 0, 1) if abs(d[2]) < 0.95 else (1, 0, 0)))
    v = cross(d, u)

    def ring(c):
        return [add(c, add(mul(u, r * cos(t)), mul(v, r * sin(t)))) for t in [(i + 0.5) * tau / n for i in range(n)]]
    loft(m, ring(a), ring(b))


def ring(r, z):
    return [circle(r, i * pi / 4, z) for i in range(8)]


def stonework():
    loft(15, ring(73, 0), ring(73, 91), False)
    loft(15, ring(55, 91), ring(55, 0), False)
    face(14, *ring(58, 69))
    for row, (bottom, top, r) in enumerate([(0, 14, 78.6), (14, 37, 75), (37, 60, 75), (60, 83, 75), (83, 101, 78.6)]):
        for k in range(8):

            def pt(rad, t):
                return add(mul(circle(rad, k * pi / 4, 0), 1 - t), mul(circle(rad, (k + 1) * pi / 4, 0), t))
            for j in range(2 if row % 2 else 1):
                l = 0.009 + j * 0.5
                h = l + (0.482 if row % 2 else 0.982)
                rad = r - rng.random() * 1.3
                p = [pt(rad, l), pt(rad, h), pt(54, h), pt(54, l)]
                c = mul(tuple(map(sum, zip(*p))), 0.25)

                def layer(z, f):
                    return [add(add(c, mul(sub(x, c), f)), (0, 0, z)) for x in p]
                a, b, d, e = (layer(bottom + 0.15, 0.89), layer(bottom + 2, 1), layer(top - 2 - rng.random(), 1), layer(top - 0.2, 0.9))
                m = rng.choice([3, 3, 3] if row == 4 else [0, 1, 2])
                loft(m, a, b, False)
                loft(m, b, d, False)
                loft(m, d, e, False)
                face(3 if row == 4 else m, *e)


def roof_and_winch():
    for s in [-1, 1]:
        y = 65 * s
        rod(4, (0, y, 99), (0, y, 255), 10)
        for z in [105, 171, 211]:
            rod(10, (0, y, z), (0, y, z + 6), 11)
        for q in [-1, 1]:
            rod(5, (0, y, 183), (q * 43, y, 222), 5)
            rod(4, (0, y, 253), (q * 66, y, 205), 7)
        rod(5, (-55, y, 215), (55, y, 215), 6)
        for i in range(4):
            for j in range(9):
                y0 = -79 + j * 17.55
                y1 = y0 + 17.2
                x0 = i * 17 + 2
                x1 = x0 + 18 + rng.random() * 1.5

                def tile(z):
                    p = [(s * x, y, 265 - 0.78 * x + z - i * 0.45) for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
                    return p[::s]
                loft(rng.choice([6, 7, 7, 8, 9]), tile(-5), tile(0))
        rod(4, (s * 64, -79, 207), (s * 64, 79, 207), 6)
        rod(5, (0, s * 76, 258), (s * 67, s * 76, 205), 6)
    rod(5, (0, -80, 263), (0, 80, 263), 7, 8)
    rod(5, (0, -88, 174), (0, 80, 174), 8, 10)
    for y in range(-23, 25, 4):
        rod(11, (0, y, 174), (0, y + 3.8, 174), 12, 12)
    rod(11, (10, 1, 68), (10, 1, 177), 1.6, 6)
    rod(10, (0, -85, 174), (12, -85, 150), 3)
    rod(5, (12, -84, 150), (12, -92, 150), 4)


def pail():

    def bucket(r, z):
        return [add((44, -36, 0), circle(1.11 * r, i * tau / 12, 100 + 1.17 * (z - 100))) for i in range(12)]
    loft(12, bucket(10, 100), bucket(13, 126), False)
    loft(4, bucket(11, 126), bucket(8, 101), False)
    face(15, *bucket(9, 106))
    for z, r in [(103, 11.3), (120, 13.4), (125, 13.9)]:
        loft(13, bucket(r, z), bucket(r, z + 2), False)
    for i in range(12):
        face(13, bucket(13.9, 127)[i - 1], bucket(13.9, 127)[i], bucket(11, 126)[i], bucket(11, 126)[i - 1])
    for i in range(8):

        def handle(j):
            return (44 + 11 * cos(j * pi / 8), -36 + 9 * cos(j * pi / 8), 126 + 16 * sin(j * pi / 8))
        rod(10, handle(i), handle(i + 1), 1.65, 5)


def field(n):
    return n.encode().ljust(32, b'\x00')


def write_model(out, stock):
    # Each triangle has independent vertices, normals and texture coordinates.
    meshes = []
    for start in range(0, len(faces), MESH_TRIANGLES):
        vertices = []
        normals = []
        uvs = []
        triangles = []
        for m, p, ids, count in faces[start:start + MESH_TRIANGLES]:
            normal = unit(cross(sub(p[1], p[0]), sub(p[2], p[0])))
            a = len(vertices)
            for point, i in zip(p, ids):
                normals.append(pack('<h2x3fh2x', 0, *normal, len(vertices)))
                vertices.append(pack('<h2x3f', 0, *point))
                u, v = [(0, 0), (1, 0), (1, 1), (0, 1)][i] if count <= 4 else (0.5 + 0.5 * cos(i * tau / count), 0.5 + 0.5 * sin(i * tau / count))
                uvs.append(pack('<2f', (m % 4 + 0.04 + 0.92 * u) / 4, (m // 4 + 0.04 + 0.92 * v) / 4))
            triangles.append(pack('<Bx12h38x', 3, *[a, a + 1, a + 2, 0] * 3))
        meshes.append(pack('<5h', len(vertices), len(normals), len(uvs), len(triangles), len(meshes)) + b''.join(vertices + normals + uvs + triangles) + field('AgWell107B.jpg'))
    model = out / 'Well02.bmd'
    model.write_bytes(b'BMD\x0a' + field('AgWell107B.smd') + pack('<3h', len(meshes), 1, 1) + b''.join(meshes) + stock[-STATIC_RIG_BYTES:])


# Atlas rows: stone, oak and slate, slate and fittings, pail and water.
PALETTE = ['918679', 'a89b89', 'b7aa97', 'e3d5bf', '674f3e', '96785b', '504f54', '646368', '757477', '82796c', '584f43', 'bca17a', 'c7a57b', '796d5b', '385d67', '352d27']


def color(c, f):
    return bytes((min(255, max(0, int(x * f))) for x in c))


def bmp(name, w, h, b):
    Path(str(name) + '.bmp').write_bytes(pack('<2sI4xIIiiHHI20x', b'BM', 54 + len(b), 54, 40, w, -h, 1, 24, 0) + b)


def base_grain():
    tex = []
    noise = [[rng.uniform(-1, 1) for i in range(512)] for j in range(512)]

    def noise_at(x, y, k):
        i, j = (x // k, y // k)
        a, b = (x % k / k, y % k / k)
        return sum((noise[j + v][i + u] * w for u, v, w in [(0, 0, (1 - a) * (1 - b)), (1, 0, a * (1 - b)), (0, 1, (1 - a) * b), (1, 1, a * b)]))
    for y in range(512):
        for x in range(512):
            m = x // 128 + 4 * (y // 128)
            u = x % 128
            v = y % 128
            f = 1 + 0.12 * noise[y][x] + 0.18 * noise_at(x, y, 4) + 0.22 * noise_at(x, y, 16) + 0.12 * noise_at(x, y, 32)
            if m in [4, 5, 12]:
                f += 0.17 * sin(u * 1.6 + sin(v * 0.07) + noise_at(x, y, 16) * 5) - 0.28 * (u % 31 < 2)
            if m in [4, 5, 12]:
                f += 0.27 * (min(u, 127 - u) < 10) + 0.12 * (u % 31 < 6)
            if m == 3:
                f += 0.12 * (min(u, v, 127 - u, 127 - v) < 16)
            if m == 11:
                f += 0.22 * sin((x + y) * 0.52)
            if m == 14:
                f += 0.17 * sin(y * 0.9 + 7 * noise_at(x, y, 16))
            if m in [6, 7, 8, 9]:
                f += 0.37 * (u > 111) - 0.36 * (u < 24)
            f *= 0.68 + 0.32 * min(1, min(u, v, 127 - u, 127 - v) / 12)
            tex.append(color(bytes.fromhex(PALETTE[m])[::-1], f))
    return tex


def paint_atlas(path):
    # Preserve the scale of the base grain while adding chips, staves and rivets.
    size = 1024
    base = base_grain()
    tex = []
    for y in range(size):
        for x in range(size):
            m = x // 256 + 4 * (y // 256)
            u = x % 256
            v = y % 256
            f = 1 + rng.uniform(-0.045, 0.045)
            if m <= 3:
                crack = u - 51 - 29 * m - 0.24 * v - 6 * sin(v * 0.077) - 2 * sin(v * 0.37) - rng.uniform(-1.6, 1.6)
                if v < 96 + 19 * m and abs(crack) < 5:
                    f *= 0.49 if crack < 2 else 1.21
                edge = min(u, v, 255 - u, 255 - v) + 6 * sin(0.12 * (u + v)) + rng.uniform(-3, 3)
                if edge < 19:
                    f *= 0.72
                elif edge < 29:
                    f *= 1.16
                d = hypot((u + int(17 * sin(v // 44))) % 47 - 20, (v + int(11 * sin(u // 47))) % 44 - 21)
                if d < 3:
                    f *= 0.59
                elif d < 4:
                    f *= 1.18
            if m == 12:
                seam = (u + 3 * sin(0.045 * v) + sin(0.13 * v)) % 76
                if seam < 7:
                    f *= 0.52
                elif seam < 12:
                    f *= 1.19
                f += 0.095 * sin(0.48 * u + 2 * sin(v * 0.03) + 0.8 * sin(0.023 * u))
            if m == 13:
                d = hypot((u - 128) * 0.67, v - 128)
                if d < 35:
                    f *= 1.57 if v < 127 else 0.65
                elif d < 44:
                    f *= 0.48
                if 17 < min(v, 255 - v) < 37:
                    f *= 1.35
            tex.append(color(base[y // 2 * 512 + x // 2], f))
    bmp(path, size, size, b''.join(tex))

def checked_bytes(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected SHA-256 for {path}")
    return data


def verify(root):
    objects = root / "Data" / "Object1"
    paths = [root / "Data", objects, *(objects / name for name in EXPECTED)]
    for path in paths:
        if path.is_symlink() or path.is_junction():
            raise ValueError(f"Unexpected link at {path}")
    if set(root.joinpath("Data").rglob("*")) != set(paths[1:]):
        raise ValueError("Expected only Object1 and the two well assets in Data")
    for name, digest in EXPECTED.items():
        checked_bytes(objects / name, digest)
        print(f"{digest}  {name}")


def generate(destination):
    stock_path = HERE.parents[2] / "src/bin/Data/Object1/Well02.bmd"
    stock = checked_bytes(stock_path, STOCK_HASH)
    if destination.resolve().is_relative_to(HERE.parents[2]):
        raise ValueError('Use a scratch directory outside the checkout')
    destination.mkdir()
    objects = destination / "Data" / "Object1"
    objects.mkdir(parents=True)
    stonework()
    roof_and_winch()
    pail()
    write_model(objects, stock)
    with tempfile.TemporaryDirectory() as scratch:
        paint_atlas(Path(scratch) / "atlas")
        subprocess.run([
            "pwsh", "-NoProfile", "-File", str(HERE / "encode.ps1"),
            str(Path(scratch) / "atlas.bmp"), str(objects / "AgWell107B.OZJ")
        ], check=True)
    verify(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", type=Path, metavar="EXAMPLE_ROOT")
    mode.add_argument("--generate", type=Path, metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    if args.check:
        verify(args.check)
    else:
        generate(args.generate)


if __name__ == "__main__":
    main()
