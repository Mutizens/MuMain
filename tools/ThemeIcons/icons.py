#!/usr/bin/env python3
"""Draws the modern theme's button icons and writes them as .OZT files.

Run from the repository root (needs Pillow and numpy, see requirements.txt):
    python3 tools/ThemeIcons/icons.py
Writes icon_<name>.OZT for every drawing in DRAWINGS into
src/bin/Data/Interface/RmlUi/themes/modern/icons/ (128 px, for the 37x26 window buttons), and the
drawings in SMALL again into icons/small/ (32 px, lines twice as heavy) for the small bar buttons
(chat bar, MU Helper, friend window controls), replacing the files already there. The equipment
slots' outlines (icon_slot_<slot>) come from game-icons.net pictures in game-icons/ (CC BY 3.0,
authors in its ATTRIBUTION.md); drawing them needs cairosvg as well.

The drawings are white outlines on a clear background; the stylesheets colour them with
image-color, so one file serves every state of a button (resting, hover, on). The close cross and
the repair hammer stay solid so they read at a glance.
"""
import io
import math
import sys
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "MapNameFont"))
from ozt import write_ozt  # noqa: E402

OUT = Path("src/bin/Data/Interface/RmlUi/themes/modern/icons")
SIZE = 128       # the icon's side, a power of two; the drawings use this many units
SCALE = 4        # drawn this many times larger, then reduced for smooth edges
WHITE, CLEAR = (255, 255, 255, 255), (255, 255, 255, 0)
LINE = 4         # an outline's width, in the icon's 128 units
# Multiplies every outline's width. UI textures have no mip levels, so an icon shown at a quarter of
# its file's size samples past its thin lines and looks ragged; the small set is drawn heavier and
# written near the size it is shown at (main() sets this per set).
WEIGHT = 1
SMALL_SIZE = 32  # the small set's side: about 1.5 times its buttons at 1080p
SMALL_WEIGHT = 2
OUTLINE_PAD = 24  # room round a filled shape so the outline's erosion does not clip at the edges
GAME_ICONS = Path(__file__).resolve().parent / "game-icons"
SLOT_LINE = 3    # the slots' outlines are finer: game-icons' pictures carry more detail than ours
# game-icons' pictures stand on a black square, dropped so only the white picture is left.
GAME_ICON_BACKGROUND = '<path d="M0 0h512v512H0z"/>'


def canvas():
    image = Image.new("RGBA", (SIZE * SCALE, SIZE * SCALE), CLEAR)
    return image, ImageDraw.Draw(image)


def box(*values):
    return [value * SCALE for value in values]


def path(draw, points, closed=True, width=LINE):
    """A line through the points with rounded joints; a closed one goes back to its start."""
    points = list(points)
    if closed:
        points += points[:4]  # past the start, so the first corner is rounded too
    draw.line(box(*points), fill=WHITE, width=round(width * WEIGHT * SCALE), joint="curve")
    if not closed:
        radius = width * WEIGHT / 2
        for x, y in ((points[0], points[1]), (points[-2], points[-1])):
            dot(draw, x, y, radius)


def rrect(draw, x0, y0, x1, y1, radius, width=LINE):
    draw.rounded_rectangle(box(x0, y0, x1, y1), radius=radius * SCALE, outline=WHITE,
                           width=round(width * WEIGHT * SCALE))


def ellipse(draw, x0, y0, x1, y1, width=LINE):
    draw.ellipse(box(x0, y0, x1, y1), outline=WHITE, width=round(width * WEIGHT * SCALE))


def arc(draw, x0, y0, x1, y1, start, end, width=LINE):
    draw.arc(box(x0, y0, x1, y1), start=start, end=end, fill=WHITE, width=round(width * WEIGHT * SCALE))


def dot(draw, x, y, radius):
    draw.ellipse(box(x - radius, y - radius, x + radius, y + radius), fill=WHITE)


def outline(shape, width=LINE):
    """The band along the inside of a filled shape's edges (a mask at SCALE), as a white icon."""
    side = SIZE * SCALE
    padded = Image.new("L", (side + 2 * OUTLINE_PAD, side + 2 * OUTLINE_PAD), 0)
    padded.paste(shape, (OUTLINE_PAD, OUTLINE_PAD))
    shrunk = padded.filter(ImageFilter.MinFilter(2 * round(width * WEIGHT * SCALE) + 1))
    band = ImageChops.subtract(padded, shrunk).crop(
        (OUTLINE_PAD, OUTLINE_PAD, OUTLINE_PAD + side, OUTLINE_PAD + side))
    image = Image.new("RGBA", (side, side), CLEAR)
    image.putalpha(band)
    return image


def mask():
    """A blank shape to fill, at SCALE; outline() turns it into an icon."""
    shape = Image.new("L", (SIZE * SCALE, SIZE * SCALE), 0)
    return shape, ImageDraw.Draw(shape)


# --- Window buttons ---
def close():
    """A cross."""
    image, draw = canvas()
    width = 16 * SCALE
    draw.line(box(30, 30, 98, 98), fill=WHITE, width=width)
    draw.line(box(98, 30, 30, 98), fill=WHITE, width=width)
    return image


def quest():
    """A scroll: the sheet with a roll at the top and the bottom, three lines of writing."""
    image, draw = canvas()
    rrect(draw, 14, 8, 114, 26, 9)
    rrect(draw, 14, 102, 114, 120, 9)
    path(draw, (26, 26, 26, 102), closed=False)
    path(draw, (102, 26, 102, 102), closed=False)
    for y in (46, 64, 82):
        path(draw, (42, y, 86, y), closed=False, width=6)
    return image


def pet():
    """A paw: the pad and four toes."""
    image, draw = canvas()
    ellipse(draw, 32, 62, 96, 116)
    for left, top in ((10, 42), (34, 12), (70, 12), (94, 42)):
        ellipse(draw, left, top, left + 24, top + 30)
    return image


def master():
    """A five-pointed star."""
    image, draw = canvas()
    points = []
    for i in range(10):
        radius = 58 if i % 2 == 0 else 25
        angle = math.radians(-90 + i * 36)
        points += [64 + radius * math.cos(angle), 68 + radius * math.sin(angle)]
    path(draw, points)
    return image


def repair():
    """A hammer: the handle from the bottom left, the head across its top."""
    image, draw = canvas()
    draw.line(box(22, 106, 78, 50), fill=WHITE, width=16 * SCALE)
    draw.polygon(box(52, 40, 76, 16, 116, 56, 92, 80), fill=WHITE)
    return image


def shop():
    """A stall: the scalloped awning over the counter."""
    image, draw = canvas()
    path(draw, (12, 16, 116, 16, 116, 40, 12, 40))
    for left in (12, 38, 64, 90):
        arc(draw, left, 27, left + 26, 53, 0, 180)
    path(draw, (22, 58, 22, 114, 106, 114, 106, 58), closed=False)
    rrect(draw, 40, 72, 88, 100, 4)
    return image


def sign(plus):
    """A plus or minus."""
    image, draw = canvas()
    path(draw, (24, 64, 104, 64), closed=False, width=LINE + 4)
    if plus:
        path(draw, (64, 24, 64, 104), closed=False, width=LINE + 4)
    return image


def zen_arrow(down):
    """An arrow going down into a tray (deposit) or up out of it (withdraw)."""
    image, draw = canvas()
    path(draw, (16, 72, 16, 114, 112, 114, 112, 72), closed=False)
    if down:
        path(draw, (64, 10, 64, 88), closed=False)
        path(draw, (42, 66, 64, 90, 86, 66), closed=False)
    else:
        path(draw, (64, 92, 64, 14), closed=False)
        path(draw, (42, 36, 64, 12, 86, 36), closed=False)
    return image


def lock(closed):
    """A padlock, its shackle down (closed) or lifted with one leg free (open)."""
    image, draw = canvas()
    lift = 0 if closed else 12
    arc(draw, 38, 16 - lift, 90, 68 - lift, 180, 360)
    path(draw, (38, 42 - lift, 38, 58), closed=False)
    path(draw, (90, 42 - lift, 90, 58 if closed else 44 - lift), closed=False)
    rrect(draw, 22, 58, 106, 120, 10)
    dot(draw, 64, 84, 7)
    path(draw, (64, 86, 64, 102), closed=False, width=6)
    return image


def mix():
    """Two arrows chasing each other round a circle: things go in and come out changed."""
    image, draw = canvas()
    arc(draw, 18, 18, 110, 110, 200, 330)
    arc(draw, 18, 18, 110, 110, 20, 150)
    path(draw, (84, 14, 104, 30, 82, 42), closed=False)
    path(draw, (44, 114, 24, 98, 46, 86), closed=False)
    ellipse(draw, 52, 52, 76, 76)
    return image


def accept():
    """A tick."""
    image, draw = canvas()
    path(draw, (20, 66, 50, 96, 108, 34), closed=False, width=LINE + 4)
    return image


def zen():
    """A coin face on: its rim, an inner ring and a Z."""
    image, draw = canvas()
    ellipse(draw, 10, 10, 118, 118)
    ellipse(draw, 26, 26, 102, 102)
    path(draw, (46, 44, 82, 44, 46, 84, 82, 84), closed=False, width=LINE + 2)
    return image


def arrow(right):
    """A triangle pointing right, or left."""
    image, draw = canvas()
    points = (40, 20, 100, 64, 40, 108) if right else (88, 20, 28, 64, 88, 108)
    path(draw, points)
    return image


def gear():
    """A cog: eight teeth round a wheel with a hole."""
    shape, draw = mask()
    draw.ellipse(box(22, 22, 106, 106), fill=255)
    for i in range(8):
        angle = math.radians(i * 45)
        corners = []
        for along, across in ((34, -9), (56, -7), (56, 7), (34, 9)):
            corners += [64 + along * math.cos(angle) - across * math.sin(angle),
                        64 + along * math.sin(angle) + across * math.cos(angle)]
        draw.polygon(box(*corners), fill=255)
    image = outline(shape)
    ellipse(ImageDraw.Draw(image), 48, 48, 80, 80)
    return image


def auto():
    """A circling arrow round a play mark: the MU Helper plays by itself."""
    image, draw = canvas()
    arc(draw, 14, 14, 114, 114, 300, 240)
    path(draw, (100, 18, 102, 42, 78, 42), closed=False)
    path(draw, (52, 44, 86, 64, 52, 84))
    return image


# --- The chat bar ---
def chat():
    """A speech bubble with its tail down at the left and three dots."""
    shape, draw = mask()
    draw.rounded_rectangle(box(8, 14, 120, 96), radius=26 * SCALE, fill=255)
    draw.polygon(box(26, 86, 22, 118, 58, 92), fill=255)
    image = outline(shape)
    draw = ImageDraw.Draw(image)
    for x in (40, 64, 88):
        dot(draw, x, 55, 6)
    return image


def party():
    """Two people, one a step behind the other."""
    image, draw = canvas()
    ellipse(draw, 70, 14, 104, 48)
    arc(draw, 64, 60, 124, 120, 200, 340)
    ellipse(draw, 26, 26, 66, 66)
    arc(draw, 6, 80, 86, 160, 180, 360)
    path(draw, (6, 114, 86, 114), closed=False)
    return image


def guild():
    """A heater shield with a chevron: the guild."""
    image, draw = canvas()
    path(draw, (18, 14, 110, 14, 110, 58, 64, 118, 18, 58))
    path(draw, (34, 44, 64, 70, 94, 44), closed=False)
    return image


def gens():
    """A banner on a pole, its free edge swallow-tailed: the Gens family."""
    image, draw = canvas()
    path(draw, (26, 10, 26, 120), closed=False)
    path(draw, (26, 18, 108, 18, 88, 46, 108, 74, 26, 74))
    return image


def whisper_block():
    """A small speech bubble crossed out: whispers refused."""
    shape, draw = mask()
    draw.rounded_rectangle(box(10, 20, 104, 88), radius=22 * SCALE, fill=255)
    draw.polygon(box(26, 80, 22, 110, 54, 86), fill=255)
    image = outline(shape)
    path(ImageDraw.Draw(image), (18, 116, 114, 12), closed=False)
    return image


def system():
    """An exclamation mark in a circle: system messages."""
    image, draw = canvas()
    ellipse(draw, 10, 10, 118, 118)
    path(draw, (64, 34, 64, 74), closed=False, width=LINE + 4)
    dot(draw, 64, 94, (LINE + 4) / 2 + 1)
    return image


def chat_log():
    """A page of lines with a scrollbar on the right: the chat history."""
    image, draw = canvas()
    rrect(draw, 10, 14, 118, 114, 10)
    for y in (40, 64, 88):
        path(draw, (28, y, 82, y), closed=False)
    path(draw, (100, 30, 100, 98), closed=False)
    dot(draw, 100, 46, 7)
    return image


def frame():
    """A window outline with a title bar: show the chat log's frame."""
    image, draw = canvas()
    rrect(draw, 10, 16, 118, 112, 8)
    path(draw, (12, 40, 116, 40), closed=False)
    return image


def resize():
    """A double-headed diagonal arrow: the chat window's size."""
    image, draw = canvas()
    path(draw, (22, 106, 106, 22), closed=False)
    path(draw, (22, 72, 22, 106, 56, 106), closed=False)
    path(draw, (72, 22, 106, 22, 106, 56), closed=False)
    return image


def transparency():
    """A circle, half of it filled: the chat log's background opacity."""
    image, draw = canvas()
    ellipse(draw, 12, 12, 116, 116)
    draw.pieslice(box(12, 12, 116, 116), start=90, end=270, fill=WHITE)
    return image

DRAWINGS = {
    "close": close, "quest": quest, "pet": pet, "master": master, "repair": repair, "shop": shop,
    "plus": lambda: sign(True), "minus": lambda: sign(False),
    "deposit": lambda: zen_arrow(True), "withdraw": lambda: zen_arrow(False),
    "lock": lambda: lock(True), "unlock": lambda: lock(False), "mix": mix, "accept": accept,
    "zen": zen, "left": lambda: arrow(False), "right": lambda: arrow(True), "gear": gear, "auto": auto,
    "chat": chat, "party": party, "guild": guild, "gens": gens, "whisper_block": whisper_block,
    "system": system, "chat_log": chat_log, "frame": frame, "resize": resize,
    "transparency": transparency,
}



def game_icon(name):
    """A game-icons.net picture (author/name) as an outline: the band along the inside of its edges."""
    svg = (GAME_ICONS / f"{name}.svg").read_text().replace(GAME_ICON_BACKGROUND, "")
    side = SIZE * SCALE
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=side, output_height=side)
    shape = Image.open(io.BytesIO(png)).convert("RGBA").getchannel("A")
    padded = Image.new("L", (side + 2 * OUTLINE_PAD, side + 2 * OUTLINE_PAD), 0)
    padded.paste(shape, (OUTLINE_PAD, OUTLINE_PAD))
    # The shape less the shape shrunk by the line's width: what is left is its outline.
    shrunk = padded.filter(ImageFilter.MinFilter(2 * SLOT_LINE * SCALE + 1))
    band = ImageChops.subtract(padded, shrunk).resize((side, side), Image.LANCZOS)
    image = Image.new("RGBA", (side, side), CLEAR)
    image.putalpha(band)
    return image


# The equipment slots and the game-icons picture each one shows (game-icons/).
SLOT_PICTURES = {
    "helper": "lorc/imp",
    "helm": "lorc/barbute",
    "wings": "lorc/angel-wings",
    "sword": "lorc/broadsword",
    "amulet": "lorc/gem-pendant",
    "armor": "delapouite/chest-armor",
    "shield": "delapouite/templar-shield",
    "gloves": "lorc/mailed-fist",
    "ring": "delapouite/diamond-ring",
    "pants": "irongamer/armored-pants",
    "boots": "lorc/boots",
}
DRAWINGS.update({f"slot_{slot}": (lambda name=name: game_icon(name)) for slot, name in SLOT_PICTURES.items()})

# The drawings shown on small bar buttons, written again as the heavier small set.
SMALL = ("chat", "party", "guild", "gens", "whisper_block", "system", "chat_log", "frame", "resize",
         "transparency", "gear", "auto", "plus", "minus", "close", "zen")


def write_set(names, folder, size, weight):
    """Draws the named icons with outlines weight times as heavy and writes them size px square."""
    global WEIGHT
    WEIGHT = weight
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        icon = DRAWINGS[name]().resize((size, size), Image.LANCZOS)
        write_ozt(folder / f"icon_{name}.OZT", np.array(icon))


def main():
    write_set(DRAWINGS, OUT, SIZE, 1)
    write_set(SMALL, OUT / "small", SMALL_SIZE, SMALL_WEIGHT)
    print(f"wrote {len(DRAWINGS)} icons to {OUT} and {len(SMALL)} to {OUT / 'small'}")


if __name__ == "__main__":
    main()
