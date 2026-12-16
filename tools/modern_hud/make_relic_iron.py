#!/usr/bin/env python3
"""Generate original Relic Iron ornament, not sampled from game or mockup pixels."""
import math
import random
import struct
import sys
from pathlib import Path

W, H = 960, 170
UP = 24


def rgb(r, g, b):
    return tuple(int(max(0, min(255, v))) for v in (r, g, b))


def distance(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x-a[0])*dx + (y-a[1])*dy)/(dx*dx + dy*dy)))
    return math.hypot(x-a[0]-t*dx, y-a[1]-t*dy)


def segments(path):
    return tuple(zip(path, path[1:]))


def scallop(x, centre, span, peak):
    return peak * max(0.0, 1-abs(x-centre)/span)**1.62


def edge(x):
    return 23 - max(scallop(x, 58, 60, 44), scallop(x, 320, 70, 44),
                    scallop(x, 475, 61, 43), scallop(x, 171, 26, 17),
                    scallop(x, 558, 27, 16), scallop(x, 625, 19, 19))


CRESTS = (
    (58, -20, 38, 17), (171, 7, 24, 15), (320, -20, 55, 39),
    (475, -19, 36, 17), (558, 8, 24, 15), (625, 5, 15, 17),
)
PINS = ((89, 26), (320, 27), (507, 25), (558, 24), (10, 78), (628, 77), (320, 84))
ORNAMENT = []
for cx, cy, width, height in CRESTS:
    paths = (
        [(cx-width, cy+height+6), (cx-width*.64, cy+height*.55),
         (cx-width*.23, cy+height*.42), (cx, cy), (cx+width*.23, cy+height*.42),
         (cx+width*.64, cy+height*.55), (cx+width, cy+height+6)],
        [(cx-width*.83, cy+height+5), (cx-width*.41, cy+height*.82),
         (cx-width*.15, cy+height*.58), (cx, cy+height*.87),
         (cx+width*.15, cy+height*.58), (cx+width*.41, cy+height*.82),
         (cx+width*.83, cy+height+5)],
        [(cx, cy+height*.18), (cx-width*.11, cy+height*.46),
         (cx, cy+height*.72), (cx+width*.11, cy+height*.46), (cx, cy+height*.18)],
    )
    ORNAMENT.append((cx-width-2, cx+width+2, cy-2, cy+height+10,
                     tuple(a for path in paths for a in segments(path))))

for cx, cy, rx, ry in ((58, 21, 45, 37), (475, 23, 41, 33), (320, 15, 14, 11)):
    for radius in (1, .84):
        path = [(cx+rx*radius*math.cos(t*math.pi/16),
                 cy+ry*radius*math.sin(t*math.pi/16)) for t in range(16, 33)]
        ORNAMENT.append((cx-rx-2, cx+rx+2, cy-ry-2, cy+2, segments(path)))


def pixel(x, y, grain):
    left = max(2, 10-(y-40)*.3) if y < 74 else max(2, (y-78)*.55)
    floor = 89 - max(0, (14-x)*.16, (x-626)*.16)
    top = edge(x)
    margin = min(x-left, 640-left-x, y-top, floor-y)
    if margin <= 0:
        return 0, 0, 0, 0
    wav = math.sin(x*.31 + math.sin(y*.62)*2.1)*math.cos(y*.44-x*.12)
    tissue = math.sin((x+y*1.61)*1.17) + math.sin((x-y*2.83)*.83)
    base = 20 + 4*wav + 1.8*tissue + grain
    if margin < .75:
        base = 33 + grain
    elif margin < 1.6:
        base = 132 + 17*wav + grain
    elif margin < 2.45:
        base = 63 + 4*wav + grain
    elif margin < 3.2:
        base = 29 + grain
    elif margin < 4.1:
        base = 81 + 11*wav + grain
    if 2 < floor-y < 14:
        lo = abs(floor-y - (6.6 + 1.4*math.cos(x*.113)))
        if lo < .48:
            base = max(base, 58 + 10*wav + grain)
    if 6.5 < y-top < 17 and x > 90 and 7 < floor-y:
        band = abs(math.sin(x*.21)*.7+math.sin((y-top)*.34+x*.16))
        if band < .15:
            base = max(base, 39 + 5*wav + grain)
    for x0, x1, y0, y1, lines in ORNAMENT:
        if x0 <= x <= x1 and y0 <= y <= y1:
            d = min(distance(x, y, a, b) for a,b in lines)
            if d < 1.25:
                base = max(base, 84 + 24*max(0, 1-d/.62) + 10*wav + grain)
            elif d < 2.2:
                base = max(base, 44 + 3*wav + grain)
    ember = 0
    for px, py in PINS:
        dx, dy = abs(x-px), abs(y-py)
        if dx < 9 and dy < 6:
            star = min(dx+.58*dy, .52*dx+dy)
            ember = max(ember, max(0, 1-star/5.5)**1.75)
    if ember:
        base += 119*ember
    return (*rgb(base+45*ember, base*.91-14*ember, base*.83-36*ember), 255)


def write(target):
    rng = random.Random(69673)
    data = bytearray()
    for row in reversed(range(H)):
        for col in range(W):
            r,g,b,a = pixel((col+.5)*640/W, (row+.5)*(89+UP)/H-UP, rng.gauss(0, 2.2))
            data.extend((b,g,r,a))
    head = struct.pack("<BBBHHBHHHHBB", 0,0,2,0,0,0,0,0,W,H,32,8)
    target.write_bytes(b"\0\0\2\0" + head + data + struct.pack("<II", 0,0) + b"TRUEVISION-XFILE.\0")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
