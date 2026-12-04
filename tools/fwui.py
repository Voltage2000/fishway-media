"""FISHWAY game interface kit (pixel-art RPG HUD), reusable across episodes.

Drawn at the 540x960 native canvas (shown 2x), FISHWAY palette: charcoal panels, cream type,
salmon / gold accents, river blue and olive from the logo. Original design (no game's UI copied).

  badge(img, level, t_since_change, xp)           level indicator with an XP bar; pops on level-up
  toast(img, head, body, age, life, icon)         achievement / skill notification, slides in and out
  caption(img, text, y, k)                        big mobile-readable line with a hard pixel shadow
  floater(img, text, x, y, age)                   "+10 XP" style rising number
  inventory(img, n, money, t, box)                item grid that fills, with a falling money counter
  chapter_lock(img, k, t, logo)                   "CHAPTER 02 - LOCKED" card with the brand mark
  ICONS                                            16x16 pixel icons (rod, reel, float, beads, spool,
                                                   net, pliers, box, star, lock, drop, fish, coin)
  sfx_*                                            matching synthesized sounds (numpy, mono float32)

Readability: body text 17-22 px native (34-44 px on the 1080 master); keep panels inside
y 60-760 native so Instagram's top bar, caption and right-side buttons never cover them.
"""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
CHAR = (26, 28, 33)
CHAR2 = (44, 47, 54)
CREAM = (243, 233, 210)
SALMON = (232, 122, 108)
GOLD = (255, 204, 112)
BLUE = (104, 156, 184)
OLIVE = (150, 168, 96)
RED = (226, 84, 70)
W, H = 540, 960


@lru_cache(None)
def font(size):
    return ImageFont.truetype(FONT, size)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _text(d, xy, s, size, col, a=255, shadow=True):
    f = font(size)
    x, y = xy
    if shadow:
        d.text((x + 2, y + 2), s, font=f, fill=(10, 10, 12, a))
    d.text((x, y), s, font=f, fill=col + (a,))


def _panel(d, box, a=228, edge=CREAM, accent=None):
    x0, y0, x1, y1 = box
    d.rectangle([x0 + 2, y0 + 2, x1 + 2, y1 + 2], fill=(0, 0, 0, int(a * 0.5)))      # hard drop shadow
    d.rectangle(box, fill=CHAR + (a,))
    d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], outline=CHAR2 + (a,))
    d.rectangle(box, outline=edge + (a,), width=2)
    for cx, cy in ((x0, y0), (x1 - 3, y0), (x0, y1 - 3), (x1 - 3, y1 - 3)):           # notched pixel corners
        d.rectangle([cx, cy, cx + 3, cy + 3], fill=CHAR + (a,))
    if accent:
        d.rectangle([x0 + 4, y0 + 4, x0 + 7, y1 - 4], fill=accent + (a,))


# ------------------------------------------------------------------ icons (16x16, drawn once)
def _icon(rows, pal):
    im = Image.new("RGBA", (16, 16))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != ".":
                px[x, y] = pal[ch] + (255,)
    return im


P = {"k": (18, 18, 20), "c": CREAM, "s": SALMON, "g": GOLD, "b": BLUE, "o": OLIVE, "r": RED, "w": (250, 250, 250),
     "d": (90, 70, 56), "m": (150, 150, 158), "n": (70, 72, 80), "y": (236, 170, 40)}
ICONS = {
    "rod": _icon(["...............k", "..............kc", ".............kc.", "............kc..", "...........kc...", "..........kc....",
                  ".........kc.....", "........kc......", ".......kd.......", "......kd........", ".....kdm........", "....kd.mk.......",
                  "...kd..mmk......", "..kd....k.......", ".kd.............", "kk.............."], P),
    "reel": _icon(["................", ".....kkkkkk.....", "....kmmmmmmk....", "...kmnnnnnnmk...", "..kmnmmmmmmnmk..", "..kmnmkkkkmnmk..",
                   "..kmnmkcckmnmkk.", "..kmnmkcckmnmkck", "..kmnmkkkkmnmk.k", "..kmnmmmmmmnmk..", "...kmnnnnnnmk...", "....kmmmmmmk....",
                   ".....kkkkkk.....", "......kmmk......", ".....kkkkkk.....", "................"], P),
    "float": _icon(["......kk........", ".....krrk.......", ".....krrk.......", ".....kkkk.......", ".....kcck.......", ".....kcck.......",
                    ".....kcck.......", ".....kcck.......", ".....kcck.......", ".....kcck.......", ".....kcck.......", "......kk........",
                    "......km........", "......km........", "......kk........", "................"], P),
    "beads": _icon(["................", "...kk......kk...", "..kssk....kggk..", "..kssk....kggk..", "...kk......kk...", "......kk........",
                    ".....kook.......", ".....kook.......", "......kk........", "..kk......kk....", ".kssk....kbbk...", ".kssk....kbbk...",
                    "..kk......kk....", "................", "................", "................"], P),
    "spool": _icon(["................", "...kkkkkkkkkk...", "...kmmmmmmmmk...", "....kkkkkkkk....", "....kbbbbbbk....", "....kbcbbbbk....",
                    "....kbbbbcbk....", "....kbcbbbbk....", "....kbbbbcbk....", "....kbcbbbbk....", "....kbbbbbbk....", "....kkkkkkkk....",
                    "...kmmmmmmmmk...", "...kkkkkkkkkk...", "................", "................"], P),
    "net": _icon(["....kkkkkk......", "...kmwmwmwk.....", "..kwmwmwmwmk....", "..kmwmwmwmwk....", "..kwmwmwmwmk....", "...kmwmwmwk.....",
                  "....kwmwmk......", ".....kkkk.......", "......kdk.......", ".......kdk......", "........kdk.....", ".........kdk....",
                  "..........kdk...", "...........kdk..", "............kk..", "................"], P),
    "pliers": _icon(["................", "...k.......k....", "..kmk.....kmk...", "..kmk.....kmk...", "...kmk...kmk....", "....kmk.kmk.....",
                     ".....kmkmk......", "......kmk.......", ".....kskssk.....", "....ksk..ksk....", "...ksk....ksk...", "..ksk......ksk..",
                     "..kk........kk..", "................", "................", "................"], P),
    "box": _icon(["................", "................", "..kkkkkkkkkkkk..", "..kbbbbbbbbbbk..", "..kbbbbkkbbbbk..", "..kkkkkkkkkkkk..",
                  "..kmmkmmkmmkmk..", "..kmrkmskmgkmk..", "..kmmkmmkmmkmk..", "..kkkkkkkkkkkk..", "..kmmkmmkmmkmk..", "..kmckmokmbkmk..",
                  "..kmmkmmkmmkmk..", "..kkkkkkkkkkkk..", "................", "................"], P),
    "star": _icon(["................", ".......kk.......", "......kgGk......", "......kggk......", ".....kggggk.....", "kkkkkkggggkkkkkk",
                   ".kggggggggggggk.", "..kggggggggggk..", "...kggggggggk...", "....kggggggk....", "...kgggkkgggk...", "...kggk..kggk...",
                   "..kggk....kggk..", "..kkk......kkk..", "................", "................"], {**P, "G": (255, 250, 220)}),
    "lock": _icon(["................", ".....kkkkkk.....", "....kmmmmmmk....", "...kmk....kmk...", "...kmk....kmk...", "...kmk....kmk...",
                   "..kkkkkkkkkkkk..", "..kggggggggggk..", "..kggggkkggggk..", "..kggggkkggggk..", "..kgggggkggggk..", "..kgggggkggggk..",
                   "..kggggggggggk..", "..kkkkkkkkkkkk..", "................", "................"], P),
    "drop": _icon(["................", ".......k........", "......kbk.......", "......kbk.......", ".....kbbbk......", ".....kbbbk......",
                   "....kbbcbbk.....", "....kbcbbbk.....", "...kbbcbbbbk....", "...kbbbbbbbk....", "...kbbbbbbbk....", "....kbbbbbk.....",
                   ".....kkkkk......", "................", "................", "................"], P),
    "fish": _icon(["................", "................", "................", "..k.....kkkk....", ".kmk..kkmmmmkk..", ".kmmkkmmmmmkwkk.",
                   "..kmmmmsssmmmmck", "..kmmmmsssmmmmmk", ".kmmkkmmmmmmmkk.", ".kmk..kkmmmmkk..", "..k.....kkkk....", "................",
                   "................", "................", "................", "................"], P),
    "coin": _icon(["................", ".....kkkkkk.....", "....kggggggk....", "...kggkkkkggk...", "..kggkgggggggk..", "..kggkgggggggk..",
                   "..kgggkkkkgggk..", "..kgggggggkggk..", "..kgggggggkggk..", "...kggkkkkggk...", "....kggggggk....", ".....kkkkkk.....",
                   "................", "................", "................", "................"], P),
    "heart": _icon(["................", "..kkk....kkk....", ".kssk...kssk....", "kssssk.kssssk...", "ksssssksssssk...", "kssssssssssssk..",
                    ".kssssssssssk...", "..kssssssssk....", "...kssssssk.....", "....kssssk......", ".....kssk.......", "......kk........",
                    "................", "................", "................", "................"], P),
}


def icon(name, scale=3):
    return ICONS[name].resize((16 * scale, 16 * scale), Image.NEAREST)


# ------------------------------------------------------------------ level badge
def badge(img, level, since=9.0, xp=0.3, x=22, y=64, label="ANGLER", prev=None):
    """Level box + XP bar. since = seconds since the level changed (drives the pop and the roll)."""
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    pop = max(0.0, 1 - since / 0.35)
    w = 208
    _panel(d, (x, y, x + w, y + 58))
    bx = x + 8
    d.rectangle([bx, y + 8, bx + 46, y + 50], fill=(SALMON if level < 100 else GOLD) + (255,))
    d.rectangle([bx, y + 8, bx + 46, y + 11], fill=(255, 220, 200, 255) if level < 100 else (255, 250, 220, 255))
    _text(d, (bx + 4, y + 9), "LV", 12, CHAR, shadow=False)
    shown = level
    if prev is not None and since < 0.3:                                             # number rolls up
        shown = int(prev + (level - prev) * ease(since / 0.3))
    s = str(shown)
    size = 24 if len(s) < 3 else 19
    fw = d.textlength(s, font=font(size))
    _text(d, (bx + 23 - fw / 2, y + 22 - (3 if pop > 0.5 else 0)), s, size, CHAR, shadow=False)
    _text(d, (bx + 56, y + 10), label, 13, CREAM)
    # XP bar: 10 segments
    x0, x1, yb = bx + 56, x + w - 10, y + 34
    d.rectangle([x0, yb, x1, yb + 12], fill=(10, 10, 12, 255), outline=CHAR2 + (255,))
    fill = x0 + 2 + (x1 - x0 - 4) * min(1.0, xp)
    d.rectangle([x0 + 2, yb + 2, fill, yb + 10], fill=BLUE + (255,))
    d.rectangle([x0 + 2, yb + 2, fill, yb + 4], fill=(170, 210, 226, 255))
    for k in range(1, 10):
        sx = x0 + (x1 - x0) * k / 10
        d.line([(sx, yb + 2), (sx, yb + 10)], fill=(10, 10, 12, 255))
    _text(d, (x0, yb + 14), "XP", 9, (150, 150, 158), shadow=False)
    if pop > 0:                                                                        # level-up flash ring
        r = 30 + (1 - pop) * 30
        d.rectangle([bx + 23 - r, y + 29 - r, bx + 23 + r, y + 29 + r], outline=GOLD + (int(220 * pop),), width=2)
    img.alpha_composite(lay)


# ------------------------------------------------------------------ toast
def toast(img, head, body, age, life=1.6, ic="star", y=196, col=GOLD):
    """Notification panel: slides in from the left (0.18 s), holds, slides out (0.18 s)."""
    if age < 0 or age > life:
        return
    inn = ease(age / 0.18)
    out = ease((age - (life - 0.18)) / 0.18)
    w = 452
    x = int((W - w) / 2 - (1 - inn) * (W + 20) + out * (W + 20))
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    _panel(d, (x, y, x + w, y + 74), accent=col)
    bump = int(2 * max(0, 1 - abs(age - 0.24) / 0.1))
    lay.alpha_composite(icon(ic), (x + 16, y + 13 - bump))
    _text(d, (x + 76, y + 12), head, 14, col)
    _text(d, (x + 76, y + 36), body, 19 if len(body) <= 30 else 17, CREAM)
    if 0.12 < age < 0.5:                                                               # shine sweep
        sx = x + (age - 0.12) / 0.38 * (w + 60) - 30
        d.polygon([(sx, y + 2), (sx + 18, y + 2), (sx + 4, y + 72), (sx - 14, y + 72)], fill=(255, 255, 255, 40))
    img.alpha_composite(lay)


# ------------------------------------------------------------------ captions and floaters
def caption(img, text, y, k=1.0, size=27, col=CREAM):
    if k <= 0:
        return
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    f = font(size)
    lines = text.split("\n")
    for i, s in enumerate(lines):
        w = d.textlength(s, font=f)
        x, yy = (W - w) / 2, y + i * (size + 8)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 3), (3, 4)):              # hard outline + drop
            d.text((x + dx, yy + dy), s, font=f, fill=(14, 12, 14, int(255 * k)))
        d.text((x, yy), s, font=f, fill=col + (int(255 * k),))
    img.alpha_composite(lay)


def floater(img, text, x, y, age, life=0.8, col=GOLD, size=18):
    if age < 0 or age > life:
        return
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    a = int(255 * (1 - ease((age - life * 0.6) / (life * 0.4))))
    _text(d, (x, y - age * 40), text, size, col, a)
    img.alpha_composite(lay)


# ------------------------------------------------------------------ inventory
INV_ITEMS = ["rod", "reel", "float", "beads", "spool", "net", "pliers", "box", "rod", "float", "beads", "reel"]


def inventory(img, n, money, t, box=(40, 470, 500, 720), delta_age=None, delta=0):
    x0, y0, x1, y1 = box
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    _panel(d, box)
    _text(d, (x0 + 16, y0 + 10), "INVENTORY", 15, CREAM)
    _text(d, (x1 - 90, y0 + 10), f"{min(n, 12)}/12", 15, (170, 170, 176))
    cols, rows, cs = 6, 2, 64
    gx = x0 + (x1 - x0 - cols * cs) / 2
    for k in range(cols * rows):
        cx, cy = gx + (k % cols) * cs, y0 + 40 + (k // cols) * cs
        d.rectangle([cx + 3, cy + 3, cx + cs - 3, cy + cs - 3], fill=(14, 15, 18, 255), outline=CHAR2 + (255,))
        if k < n:
            age = (n - k) / 6 + (t % 1) * 0
            ic = icon(INV_ITEMS[k], 3)
            lay.alpha_composite(ic, (int(cx + 8), int(cy + 8)))
    if 0 < n <= 12:                                                                    # cursor on the newest slot
        k = n - 1
        cx, cy = gx + (k % cols) * cs, y0 + 40 + (k // cols) * cs
        bl = 255 if int(t * 8) % 2 == 0 else 150
        d.rectangle([cx + 1, cy + 1, cx + cs - 1, cy + cs - 1], outline=GOLD + (bl,), width=3)
    my = y1 - 46
    d.line([(x0 + 14, my - 6), (x1 - 14, my - 6)], fill=CHAR2 + (255,))
    lay.alpha_composite(icon("coin", 2), (x0 + 16, my + 2))
    col = CREAM if money > 100 else RED
    _text(d, (x0 + 56, my + 4), f"${money:,}", 22, col)
    if delta_age is not None and 0 <= delta_age < 0.5:
        a = int(255 * (1 - delta_age / 0.5))
        _text(d, (x0 + 210, my + 4 - delta_age * 20), f"-${delta}", 18, RED, a)
    img.alpha_composite(lay)


# ------------------------------------------------------------------ chapter lock
def chapter_lock(img, k, t, logo=None, y=520):
    if k <= 0:
        return
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    w = 360
    x = (W - w) // 2
    yy = int(y + (1 - k) * 16)
    _panel(d, (x, yy, x + w, yy + 96), a=int(232 * k), accent=SALMON)
    sh = int(2 * np.sin(t * 22)) if (t % 1.0) < 0.25 else 0                           # the lock rattles
    lay.alpha_composite(icon("lock", 3), (x + 20 + sh, yy + 24))
    _text(d, (x + 84, yy + 16), "CHAPTER 02", 20, CREAM, int(255 * k))
    blink = 255 if int(t * 3) % 2 == 0 else 120
    _text(d, (x + 84, yy + 48), "LOCKED", 16, SALMON, int(blink * k))
    if logo is not None:
        lg = logo.resize((40, 40), Image.LANCZOS)
        a = np.array(lg)
        a[..., 3] = (a[..., 3] * k).astype(np.uint8)
        lay.alpha_composite(Image.fromarray(a), (x + w - 54, yy + 28))
    img.alpha_composite(lay)


# ------------------------------------------------------------------ sounds
SR = 44100


def _env(n, a=0.005, r=0.08):
    t = np.arange(n) / SR
    return np.clip(t / a, 0, 1) * np.exp(-t / r)


def _sq(f, n, duty=0.5):
    t = np.arange(n) / SR
    return np.where((t * f) % 1 < duty, 1.0, -1.0)


def sfx_levelup():
    out = np.zeros(int(0.5 * SR), np.float32)
    for k, f in enumerate([523, 659, 784, 1047]):
        n = int(0.16 * SR)
        s = _sq(f, n, 0.25) * _env(n, 0.003, 0.09) * 0.07
        i = int(k * 0.06 * SR)
        out[i:i + n] += s[: len(out) - i]
    return out


def sfx_toast():
    out = np.zeros(int(0.4 * SR), np.float32)
    for k, f in enumerate([880, 1320]):
        n = int(0.25 * SR)
        t = np.arange(n) / SR
        s = np.sin(2 * np.pi * f * t) * _env(n, 0.002, 0.12) * 0.09
        i = int(k * 0.07 * SR)
        out[i:i + n] += s[: len(out) - i]
    return out


def sfx_pop(f=660):
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    return (_sq(f * (1 + 0.6 * np.exp(-t * 40)), n, 0.5) * _env(n, 0.001, 0.03) * 0.05).astype(np.float32)


def sfx_coin():
    n = int(0.05 * SR)
    return (_sq(1568, n, 0.5) * _env(n, 0.001, 0.02) * 0.025).astype(np.float32)


def sfx_down():
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 440 * np.exp(-t * 2.2)
    ph = np.cumsum(f) / SR
    return (np.where(ph % 1 < 0.5, 1, -1) * _env(n, 0.003, 0.25) * 0.05).astype(np.float32)
