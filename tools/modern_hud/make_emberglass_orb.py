#!/usr/bin/env python3
"""Regenerate Emberglass's original open iron orb mount (no input art)."""
import argparse
import math
import random
import struct
from pathlib import Path

SIZE = 192
SAMPLES = (0.25, 0.75)
# Orb center, radius, and mounting feet are expressed in the 96dp art envelope.
CX, CY = 48.0, 47.0
SPIKE = ((15.0, 40.0), (12.0, 53.0), (17.0, 68.0), (27.5, 76.0),
         (31.2, 77.0), (22.5, 85.0), (11.4, 94.0), (14.2, 83.0),
         (11.5, 74.4), (7.4, 56.0))
SILVER = ((15.0, 40.0), (12.0, 53.0), (17.0, 68.0), (27.5, 76.0),
          (31.2, 77.0), (25.0, 79.0), (16.5, 75.0), (11.5, 65.0), (10.4, 57.0))

def inside(x, y, poly):
    hit = False
    for (a, b), (c, d) in zip(poly, poly[1:] + poly[:1]):
        if (b > y) != (d > y) and x < a + (y-b) * (c-a) / (d-b):
            hit = not hit
    return hit

def color(x, y, grain):
    dx, dy = x-CX, y-CY
    d = math.hypot(dx, dy)
    if 36.3 <= d < 42.1:
        facing = max(0.0, (-dx * 0.48 - dy * 0.88) / d)
        shade = 23.0 + 26 * facing
        if d < 37.1:
            shade += 25.0 + 48.0 * facing
        elif d > 40.8:
            shade += 42.0 + 75.0 * facing
            if math.sin(math.atan2(dy, dx) * 67) > 0.98:
                shade -= 22
        k = shade + grain
        return k, k*0.94, k*0.9, 255
    px = x if x < CX else 96.0-x
    if y > 39 and px < 32 and inside(px, y, SPIKE):
        steel = inside(px, y, SILVER)
        k = (84.0 if steel else 30.0) + max(0.0, (73-y)*0.43) + grain
        if steel and y > 68:
            k += (y-68)*1.8
        return k*0.96, k, k*1.03, 255
    return 0, 0, 0, 0

def output(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    pixels = bytearray()
    rng = random.Random(2315)
    for row in reversed(range(SIZE)):
        for col in range(SIZE):
            grain = rng.gauss(0, 3.2)
            v = [color((col + dx)/2, (row + dy)/2, grain)
                 for dy in SAMPLES for dx in SAMPLES]
            solid = [(r, g, b) for r, g, b, a in v if a]
            if not solid:
                pixels.extend((0,0,0,0))
            else:
                r, g, b = [max(0, min(255, round(sum(channel) / len(solid))))
                           for channel in zip(*solid)]
                pixels.extend((b,g,r,round(255*len(solid)/4)))
    head = struct.pack("<BBBHHBHHHHBB", 0,0,2,0,0,0,0,0,SIZE,SIZE,32,8)
    path.write_bytes(b"\0\0\2\0"+head+pixels+struct.pack("<II", 0,0)+b"TRUEVISION-XFILE.\0")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    output(parser.parse_args().out)
