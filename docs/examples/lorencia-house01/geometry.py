import math
import struct
from struct import pack as P, unpack_from as U


def read(b):
    o = 42
    parts = []
    for i in range(U('<H', b, 36)[0]):
        v, m, u, t, j = U('<5H', b, o)
        o += 10
        p = list(struct.iter_unpack('<h2x3f', b[o:o + 16 * v]))
        o += 16 * v + 20 * m + 8 * u
        for k in range(t):
            q = U('<2x12h', b, o + k * 64)
            for l, n in enumerate([v, m, u]):
                assert all((0 <= j < n for j in q[l * 4:l * 4 + 3]))
        o += 64 * t
        parts.append((p, b[o:o + 32].split(b'\x00')[0].decode(), t))
        o += 32
    return (parts, o)


def sub(a, b):
    return tuple((i - j for i, j in zip(a, b)))


def cross(a, b):
    return tuple((a[i - 2] * b[i - 1] - a[i - 1] * b[i - 2] for i in range(3)))


class Mesh:

    def __init__(self):
        self.v = []
        self.f = []

    def face(self, p, uv):
        a = len(self.v)
        n = cross(sub(p[1], p[0]), sub(p[2], p[0]))
        n = tuple((x / math.hypot(*n) for x in n))
        self.v.extend(zip(p, [n] * len(p), uv))
        for j in range(1, len(p) - 1):
            self.f.append((a, a + j, a + j + 1, 0))

    def dump(self, i, name):
        n = len(self.v)
        assert n <= 32767
        header = P('<5H', n, n, n, len(self.f), i)
        vertices = b''.join(P('<h2x3f', 0, *p) for p, _, _ in self.v)
        normals = b''.join(P('<h2x3fh2x', 0, *q, j)
                           for j, (_, q, _) in enumerate(self.v))
        uv = b''.join(P('<ff', *u) for _, _, u in self.v)
        faces = b''.join(P('<Bx12h38x', 3, *(face * 3)) for face in self.f)
        return header + vertices + normals + uv + faces + name.encode().ljust(32, b'\x00')


def beam(oak, a, b, width, depth):
    d = sub(b, a)
    L = math.hypot(*d)
    e = cross(d, (0, 1, 0) if abs(d[1]) < 0.9 * L else (0, 0, 1))
    h = cross(d, e)

    def pt(c, s, t):
        return tuple((x + s * y * width / 2 / math.hypot(*e) + t * z * depth / 2 / math.hypot(*h) for x, y, z in zip(c, e, h)))
    A = [pt(a, s, t) for s, t in [(1, 1), (-1, 1), (-1, -1), (1, -1)]]
    B = [pt(b, s, t) for s, t in [(1, 1), (-1, 1), (-1, -1), (1, -1)]]
    for j in range(4):
        oak.face([A[j - 1], A[j], B[j], B[j - 1]], [(0.02, 0), (0.16, 0), (0.16, L / 150), (0.02, L / 150)])
    for p in [A[::-1], B]:
        oak.face(p, [(0.02, 0), (0.16, 0), (0.16, 0.14), (0.02, 0.14)])


def retarget(stock):
    old = bytearray(stock)
    names = ['lh1_slate.jpg', 'lh1_ashlar.jpg', 'lh1_door.jpg', 'lh1_oak.jpg']
    # Fixed BMD v10 header and mesh record sizes for the pinned model.
    offset = 42
    for name in names:
        v, m, u, t, j = U('<5H', old, offset)
        offset += 10 + v * 16 + m * 20 + u * 8 + t * 64
        old[offset:offset + 32] = name.encode().ljust(32, b'\x00')
        offset += 32
    return old


def roof():
    sl = Mesh()
    oak = Mesh()
    # Local BMD coordinates. The shorter end clears the east wall.
    lo, hi = (-360, 189)
    for s in [-1, 1]:
        for k in range(10):
            x = 19 * k
            y = x + 19
            z = 378 - 10 * k
            p = [(s * x, lo, z), (s * y, lo, z - 8), (s * y, hi, z - 8), (s * x, hi, z)]
            u = [(0, k / 8), (0, (k + 1) / 8), (3, (k + 1) / 8), (3, k / 8)]
            sl.face(p[::s], u[::s])
            sl.face([p[1], (s * y, lo, z - 11), (s * y, hi, z - 11), p[2]][::s], [(0, 0.11), (0, 0.125), (3, 0.125), (3, 0.11)][::s])
        beam(oak, (s * 183, lo, 272), (s * 183, hi, 272), 17, 13)
        for y in [-321, -93, 69, 160]:
            beam(oak, (s * 182, y, 224), (s * 182, y, 271), 12, 12)
            for t in [-1, 1]:
                beam(oak, (s * 183, y, 230), (s * 183, y + t * 32, 263), 8, 8)
    for y in [-353, 181]:
        beam(oak, (-185, y, 275), (185, y, 275), 14, 12)
        beam(oak, (0, y, 276), (0, y, 372), 13, 13)
        for s in [-1, 1]:
            beam(oak, (0, y, 370), (s * 187, y, 272), 12, 12)
            beam(oak, (0, y, 276), (s * 74, y, 330), 9, 9)
    beam(oak, (0, lo, 378), (0, hi, 378), 10, 15)
    return sl, oak


def model(stock):
    old = retarget(stock)
    parts, end = read(old)
    sl, oak = roof()
    b = old[:36] + P('<H', 6) + old[38:end] + sl.dump(4, 'lh1_slate.jpg') + oak.dump(5, 'lh1_oak.jpg') + old[end:]
    new, tail = read(b)
    assert new[:4] == parts and b[tail:] == old[end:] and (b[38:end] == old[38:end])

    def points(ps):
        return [v[1:] for p, _, _ in ps for v in p]

    def bounds(p):
        return [(min(q), max(q)) for q in zip(*p)]
    orig = bounds(points(parts))
    added = bounds(points(new[4:]))
    total = bounds(points(new))
    assert orig[:2] == total[:2] and added[2][0] > 221
    return bytes(b)
