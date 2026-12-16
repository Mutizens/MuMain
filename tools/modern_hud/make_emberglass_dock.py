#!/usr/bin/env python3
"""Make the original opt-in Emberglass Dock plate; no source image required."""
import math
import random
import struct
import sys
from pathlib import Path

W, H = 960, 134
RNG = random.Random(34914)

def top_edge(x):
    first = 27.0 * math.exp(-((x - 55.0) / 41.0) ** 2)
    second = 17.0 * math.exp(-((x - 475.0) / 36.0) ** 2)
    horn = 8.0 * math.exp(-((x - 619.0) / 15.0) ** 2)
    # A continuous higher lintel joins the potion/skill rail and metal menu.
    # Soft ramps preserve the carved shoulder transitions at the outer edges.
    a = max(0.0, min(1.0, (x - 46.0) / 42.0))
    b = max(0.0, min(1.0, (639.0 - x) / 24.0))
    lintel = 9.0 * a*a*(3.0 - 2.0*a) * b*b*(3.0 - 2.0*b)
    return 32.0 - max(lintel, first, second) - horn

def distance(x, y, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax)*dx + (y - ay)*dy)/(dx*dx + dy*dy)))
    return math.hypot(x - ax - t*dx, y - ay - t*dy)


# Curved-looking bevel ribs, segmented like the ribs on a forged iron bracket.
# The path sits behind the opaque live gauges and never slides over their fills.
RIBS = (
    (4, 33, 17, 25), (17, 25, 30, 12),
    (4, 78, 17, 70), (17, 70, 30, 54),
    (78, 33, 93, 25), (93, 25, 123, 25),
    (78, 65, 92, 75), (92, 75, 120, 81),
    (417, 28, 439, 24), (439, 24, 452, 16),
    (490, 17, 505, 26), (505, 26, 520, 31),
    (490, 66, 504, 74), (504, 74, 530, 80),
    (617, 29, 630, 34), (630, 34, 637, 42),
    (619, 80, 633, 72), (633, 72, 636, 64),
)


def color(x, y, grain):
    left = max(2.0, 11.0 - (y-44) * .27) if y < 74 else max(2.0, (y-78) * .65)
    right = 640.0 - left
    bottom = 89.0 - max(0.0, (16-x)*.18, (x-624)*.18)
    edge = min(x-left, right-x, y-top_edge(x), bottom-y)
    if edge < 0:
        return 0, 0, 0, 0
    shade = 14.0 + 2.4 * math.sin(x*.17+y*.44) + grain
    if edge < .85:
        shade = 29 + grain
    elif edge < 2:
        shade = 107 + 9 * math.sin(x*.029) + grain
    elif edge < 3.6:
        shade = 54 + grain
    elif edge < 5.2:
        shade = 19 + grain
    elif edge < 6.1:
        shade = 46 + grain
    if y > bottom - 11.5 and 75 < x < 565 and y < bottom - 8:
        shade += 5
    if (x < 128 or x > 410) and edge > 1.4:
        rib = min(distance(x, y, *segment) for segment in RIBS)
        if rib < .65:
            shade = max(shade, 91 + grain)
        elif rib < 1.8:
            shade = max(shade, 59 + grain)
        elif rib < 3.6:
            shade = max(shade, 25 + grain)
    return (*(max(0, min(255, int(shade*k))) for k in (1.0, .94, .88)), 255)

def write(path):
    pixels = bytearray()
    for row in reversed(range(H)):
        for col in range(W):
            grain = RNG.gauss(0, 2.7)
            r, g, b, a = color((col + .5)*640/W, (row + .5)*89/H, grain)
            pixels.extend((b, g, r, a))
    head = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, W, H, 32, 8)
    path.write_bytes(b"\0\0\2\0"+head+pixels+struct.pack("<II", 0, 0)+b"TRUEVISION-XFILE.\0")

if __name__ == "__main__":
    write(Path(sys.argv[1]))
