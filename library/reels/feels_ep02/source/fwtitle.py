"""FISHWAY 'What Fishing Feels Like' series text treatments (reusable across episodes).

Matches the breakout Reel's title exactly: DejaVu Sans Mono Bold 27 px at the 540x960 native canvas,
warm cream (255,248,232) on a stepped dark-brown drop shadow, crisp (no anti-aliasing), centred,
first line at y=140 (well inside Instagram's safe area).

  title(img, lines, k=1.0, y=140)       series title, one or two lowercase lines
  closing(img, text, k, y=430)          quiet mid-frame line ("Still a good day.")
  next_card(img, k, title, cta, y=150)  next-episode tag ("NEXT: ...") + the signature CTA
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
CREAM = (255, 248, 232)
SHADOW = (20, 14, 10)
SALMON = (240, 140, 120)
W = 540
CTA = "Follow for the next cast."


def _line(lay, s, y, size, col, a):
    d = ImageDraw.Draw(lay)
    d.fontmode = "1"
    f = ImageFont.truetype(FONT, size)
    w = d.textlength(s, font=f)
    x = int((W - w) / 2)
    for dx, dy in ((2, 3), (1, 2), (-1, 1), (1, 0)):
        d.text((x + dx, y + dy), s, font=f, fill=SHADOW + (a,))
    d.text((x, y), s, font=f, fill=col + (a,))


def _apply(img, lay):
    if img.mode != "RGBA":
        base = img.convert("RGBA")
        base.alpha_composite(lay)
        return base.convert(img.mode)
    img.alpha_composite(lay)
    return img


def title(img, lines, k=1.0, y=140, size=27):
    if k <= 0:
        return img
    lay = Image.new("RGBA", img.size)
    for i, s in enumerate(lines):
        _line(lay, s, y + i * (size + 7), size, CREAM, int(255 * k))
    return _apply(img, lay)


def closing(img, text, k=1.0, y=430, size=27):
    return title(img, [text], k, y, size)


def next_card(img, k1, k2, name="THE ONE THAT GOT AWAY", y=150):
    lay = Image.new("RGBA", img.size)
    if k1 > 0:
        _line(lay, "NEXT:", y, 19, SALMON, int(255 * k1))
        _line(lay, name, y + 28, 27, CREAM, int(255 * k1))
    if k2 > 0:
        _line(lay, CTA, y + 78, 21, CREAM, int(255 * k2))
    return _apply(img, lay)
