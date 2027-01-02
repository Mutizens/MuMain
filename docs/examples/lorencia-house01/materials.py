import numpy as np
import struct


def paint(root):
    names = 'slate ashlar door oak'.split()
    N = 2048
    Y, X = np.mgrid[:N, :N].astype('f') / N
    rng = np.random.default_rng(417)

    def noise(nx, ny):
        g = rng.standard_normal((ny, nx), dtype='f')
        x = X * nx
        y = Y * ny
        i = x.astype('i')
        j = y.astype('i')
        x -= i
        y -= j
        x *= x * (3 - 2 * x)
        y *= y * (3 - 2 * y)
        upper = g[j, i] * (1 - x) + g[j, (i + 1) % nx] * x
        lower = g[(j + 1) % ny, i] * (1 - x) + g[(j + 1) % ny, (i + 1) % nx] * x
        return upper * (1 - y) + lower * y

    def rgb(c, v):
        return np.array(c, dtype='f') + v[:, :, None]

    def mix(a, b, w):
        return a + (b - a) * np.clip(w, 0, 1)[:, :, None]

    def save(i, c):
        raw = np.clip(c, 0, 255).astype('uint8')[::-1, :, ::-1].tobytes()
        header = struct.pack('<2sIHHIIiiHHIIiiII', b'BM', 54 + len(raw), 0, 0, 54, 40, N, N, 1, 24, 0, len(raw), 0, 0, 0, 0)
        (root / (names[i] + '.bmp')).write_bytes(header + raw)
        print(names[i], flush=True)
    fine = rng.standard_normal(X.shape, dtype='f')
    cloud = noise(5, 5)
    grit = noise(62, 62) * 5 + noise(210, 210) * 4 + noise(630, 630) * 4 + fine * 4
    patina = cloud * 7 + noise(17, 17) * 6 + grit

    def wood(x, y):
        w = y + 0.009 * np.sin(6.2831853 * x) + 0.003 * cloud + 0.0003 * grit
        grain = np.sin(6.2831853 * (w * 84 + noise(3, 35) * 0.4))
        return rgb([102, 66, 41], grain * 7 + noise(7, 180) * 10 + noise(16, 510) * 6 + patina * 0.58 - 23 * (grain < -0.94))

    def edge(x):
        return np.minimum(x % 1, 1 - x % 1)

    def boards(x, y, count):
        z = y * count + 0.013 * cloud + 0.001 * grit
        return wood(x, y) + (-39 * np.exp(-edge(z) * 28) + 15 * np.exp(-((z % 1 - 0.035) / 0.016) ** 2))[:, :, None]

    def blocks(nx, ny, roof=False):
        y = Y * ny + cloud * 0.025 + grit * 0.0016
        row = np.floor(y).astype('i')
        v = y % 1
        x = X * nx + 0.5 * (row % 2) + noise(8, 9) * 0.035 + grit * 0.001
        u = x % 1
        val = rng.standard_normal((ny, nx), dtype='f')[row % ny, np.floor(x).astype('i') % nx]
        dist = np.minimum(edge(x), edge(y)) - 0.032 * (np.abs(u - 0.5) * 2) ** 8
        shade = val * 10 + patina * 0.8 + 20 * np.exp(-((dist - 0.055) / 0.025) ** 2) - 27 * np.exp(-v * 7)
        if roof:
            shade += 20 * v - 10 + 13 * np.exp(-((v - 0.94) / 0.023) ** 2)
        return mix(rgb([41, 34, 29], grit * 0.5), rgb([79, 75, 73] if roof else [124, 105, 86], shade), (dist - 0.009) * 43)
    save(0, blocks(6, 8, True) * 0.9)
    stone = blocks(5, 7)
    stone += np.clip((noise(13, 14) - 1.15) * 0.6, 0, 1)[:, :, None] * np.array([9, 6, 0])
    save(1, stone)
    door = boards(X, Y, 12) * 0.83
    u = (Y - 0.505) / 0.495
    rim = np.minimum(np.minimum(u, 1 - u), X)
    iron = rgb([45, 38, 31], grit * 0.7 + 10 * cloud)
    brass = rgb([171, 115, 53], grit + patina)
    door = mix(door, wood(X, Y) * 0.67, (0.064 - rim) * 400)
    for h in [0.19, 0.72]:
        a = np.minimum(u, 1 - u)
        d = np.abs(X - h)
        door = mix(door, iron, (0.027 - 0.025 * a - d) * 900 * (a < 0.4))
        for j in [0.055, 0.19, 0.34]:
            door = mix(door, brass, (0.012 - np.hypot(d, (a - j) * 0.68)) * 1300)
    dist = np.hypot((u - 0.63) * 0.66, X - 0.414)
    door = mix(door, iron, (0.057 - dist) * 500)
    door = mix(door, brass, (0.009 - abs(dist - 0.035)) * 900)
    save(2, door)
    beam = wood(X, Y).transpose(1, 0, 2) * 0.72
    beam += (-20 * (noise(240, 4) > 1.9) + 7 * np.sin(X * 500))[:, :, None]
    u = (X - 0.56) / 0.39
    v = (Y - 0.01) / 0.5
    glass = rgb([239, 161, 71], patina * 0.65 + 19 * np.sin(v * 3.14) - 30 * np.abs(u - 0.5))
    lead = np.minimum(edge(3 * u + 2.5 * v), edge(3 * u - 2.5 * v))
    glass = mix(glass, iron, (0.045 - lead) * 125)
    cloth = rgb([148, 67, 38], grit + cloud * 6 + 23 * np.sin(47 * u + v * 2) + 4 * np.sin(1800 * v))
    cloth = mix(cloth, brass, (0.012 - abs(abs(u - 0.5) - 0.29 - v * 0.092)) * 800)
    window = mix(glass, cloth, (abs(u - 0.5) - 0.315 - v * 0.092) * 400)
    frame = np.minimum(np.minimum(edge(u), edge(v)), abs(u - 0.5) * 2)
    window = mix(window, beam, (0.086 - frame) * 400)
    window = mix(beam, window, ((u > 0) & (u < 1) & (v > 0) & (v < 1)).astype('f'))
    atlas = mix(beam, window, (X - 0.5) * 200)
    atlas = mix(atlas, blocks(9, 9), ((X > 0.5) & (Y > 0.52)).astype('f'))
    save(3, atlas)
