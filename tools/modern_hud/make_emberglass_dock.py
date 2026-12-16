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
    return 32.0 - first - second - horn

def color(x, y, grain):
    left = max(2.0, 22.0 - (y-47) * .52) if y < 72 else 3.0
    right = 640.0 - left
    bottom = 85.0 - max(0.0, (16-x)*.18, (x-624)*.18)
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
