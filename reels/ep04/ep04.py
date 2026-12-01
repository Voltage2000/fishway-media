"""FISHWAY AFTER DARK - EP04 'DON'T ANSWER' (28 s). Direct continuation of EP03 'DON'T REACT'.

Built on EP03's own art: every plate (chat screen, phone-in-hand, wide forest shot, Cal close-ups,
title card) is sampled from the released EP03 master at its native 5x pixel grid (216x384 art canvas),
and all new UI/text is drawn on that same grid with a 5x7 font harvested from EP03's chat text.

 S1 0.0-4.0   Cal's chat with Brody exactly as EP03 ended (BRODY IS NOW OFFLINE). Cal types "BRODY?".
              Delivered. Not read.
 S2 4.0-9.0   Wide: Cal alone beside the river. Phone: CALLING BRODY... A ringtone answers from the
              darkness off-screen left. Close: Cal slowly looks toward it.
 S3 9.0-14.0  The ringing stops. Phone buzzes: BRODY IS NOW ONLINE. "I'M OKAY." "WHERE ARE YOU?"
              Cal starts typing... and stops.
 S4 14.0-20.0 "WHY DID YOU LEAVE ME?" - Brody's voice from the dark: "Cal?" - Cal doesn't move.
              Incoming call: BRODY.
 S5 20.0-25.0 Close on the call screen. Silence. A banner drops: BRODY - "DON'T ANSWER." Cut to black.
 S6 25.0-28.0 Title card: EP. 04 - DON'T ANSWER / FOLLOW FOR PART 5.
"""
import glob
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "plates")
W, H, UP, FPS, SR = 216, 384, 5, 30, 48000
PREVIEW = "--preview" in sys.argv


def plate(name):
    return np.asarray(Image.open(os.path.join(P, name + ".png")).convert("RGB")).astype(np.float32)


CHAT_OFF, CHAT_ON, PHONE, WIDE, TITLE = (plate(n) for n in ("chat_off", "chat_on", "phone", "wide", "title"))
CAL_A = [plate(f"cal_a_{k:02d}") for k in range(2, 18)]                # Cal only (EP03 cuts to Brody at 18)
CAL_B = [plate(os.path.basename(f)[:-4]) for f in sorted(glob.glob(os.path.join(P, "cal_b_*.png")))]

# ------------------------------------------------------------------ EP03 palette
CREAM = (243, 233, 210)
BG_BODY = (6, 10, 14)
BG_HEAD = (13, 18, 24)
BUBBLE_ME = (44, 69, 95)
BUBBLE_THEM = (30, 36, 44)
GREY = (120, 130, 132)
GOLD = (198, 178, 142)
SHADOW = (3, 4, 7)

# ------------------------------------------------------------------ fonts (5x7 harvested + matching extras)
G = json.load(open(os.path.join(HERE, "glyphs_harvest.json")))
EXTRA = {
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".####"],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ":": ["..", "##", "##", "..", "##", "##", ".."],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
}
for k, v in EXTRA.items():
    G.setdefault(k, v)
# tiny 3x5 face for receipts / status lines (EP03 'READ 11:47' size)
SMALL = {
    "D": ["##.", "#.#", "#.#", "#.#", "##."], "E": ["###", "#..", "##.", "#..", "###"],
    "L": ["#..", "#..", "#..", "#..", "###"], "I": ["###", ".#.", ".#.", ".#.", "###"],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "A": [".#.", "#.#", "###", "#.#", "#.#"], "C": [".##", "#..", "#..", "#..", ".##"],
    "N": ["#.#", "###", "###", "#.#", "#.#"], "G": [".##", "#..", "#.#", "#.#", ".##"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."], "M": ["#.#", "###", "###", "#.#", "#.#"],
    "W": ["#.#", "#.#", "###", "###", "#.#"],
    "T": ["###", ".#.", ".#.", ".#.", ".#."], "S": [".##", "#..", ".#.", "..#", "##."],
    "P": ["##.", "#.#", "##.", "#..", "#.."], "K": ["#.#", "#.#", "##.", "#.#", "#.#"],
    "0": ["###", "#.#", "#.#", "#.#", "###"], "2": ["##.", "..#", ".#.", "#..", "###"],
    "1": [".#.", "##.", ".#.", ".#.", "###"], "4": ["#.#", "#.#", "###", "..#", "..#"],
    "7": ["###", "..#", ".#.", ".#.", ".#."], "8": ["###", "#.#", "###", "#.#", "###"],
    ":": [".", "#", ".", "#", "."], ".": [".", ".", ".", ".", "#"], " ": ["...", "...", "...", "...", "..."],
}


def big(glyph):
    """EP03's larger line (subtitles / FOLLOW) = the same design one column wider, two rows taller."""
    rows = [r[0] + r if len(r) >= 5 else r for r in glyph]
    return rows[:2] + [rows[2]] + rows[2:5] + [rows[5]] + rows[5:]


class Canvas:
    def __init__(self, a):
        self.a = a.copy()

    def rect(self, x0, y0, x1, y1, c, alpha=1.0):
        x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1] = self.a[y0:y1, x0:x1] * (1 - alpha) + np.array(c) * alpha

    def px(self, x, y, c, alpha=1.0):
        if 0 <= x < W and 0 <= y < H:
            self.a[y, x] = self.a[y, x] * (1 - alpha) + np.array(c) * alpha

    def glyph(self, rows, x, y, c, alpha=1.0, shadow=True):
        for dy, r in enumerate(rows):
            for dx, ch in enumerate(r):
                if ch == "#":
                    if shadow:
                        self.px(x + dx + 1, y + dy + 1, SHADOW, alpha)
        for dy, r in enumerate(rows):
            for dx, ch in enumerate(r):
                if ch == "#":
                    self.px(x + dx, y + dy, c, alpha)

    def text(self, s, x, y, c=CREAM, alpha=1.0, size="n", shadow=True):
        adv = {"n": 6, "b": 7, "s": 4}[size]
        for i, ch in enumerate(s):
            if ch == " ":
                continue
            if size == "s":
                g = SMALL.get(ch, SMALL[" "])
                self.glyph(g, x + i * adv, y, c, alpha, shadow=False)
                continue
            g = G[ch]
            off = 1 if len(g[0]) < 5 else 0
            g = big(g) if size == "b" else g
            self.glyph(g, x + i * adv + off, y, c, alpha, shadow)

    def ctext(self, s, y, c=CREAM, alpha=1.0, size="n", cx=W / 2):
        adv = {"n": 6, "b": 7, "s": 4}[size]
        self.text(s, int(round(cx - (len(s) * adv - 1) / 2)), y, c, alpha, size)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def wrap(s, n=18):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        if len((cur + " " + wd).strip()) > n:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    return lines + [cur]


# ------------------------------------------------------------------ chat screen (EP03 layout)
EP03_MSGS = ["DON'T LOOK AT THE PERSON BESIDE YOU.", "THAT'S NOT ME.", "RUN."]


def chat(t, online=False, msgs=(), toast=None, toast_a=0.0, receipt=("READ 11:47", 1.0), typing=None,
         buzz=0):
    """msgs: list of (text, side 'me'|'them', appear_alpha). Layout copied from EP03's last frame."""
    base = CHAT_ON if online else CHAT_OFF
    c = Canvas(base)
    c.rect(0, 47, W, H, BG_BODY)                                  # clear body, keep the real header
    y = 70
    allm = [(m, "me", 1.0) for m in EP03_MSGS] + list(msgs)
    last_me_bottom = None
    for idx, (text_, side, a) in enumerate(allm):
        lines = wrap(text_)
        tw = max(len(l) for l in lines) * 6 - 1
        bh = 13 + 11 * (len(lines) - 1)                           # EP03: 3 px top, 3 px bottom, 11 px leading
        x0, x1 = (205 - tw - 8, 205) if side == "me" else (10, 10 + tw + 8)
        rise = int((1 - ease(a)) * 4)
        c.rect(x0, y + rise, x1 + 1, y + bh + rise, BUBBLE_ME if side == "me" else BUBBLE_THEM, ease(a))
        for i, l in enumerate(lines):
            c.text(l, x0 + 4, y + 3 + i * 11 + rise, CREAM, ease(a))
        if side == "me":
            last_me_bottom = y + bh
        nxt = allm[idx + 1][1] if idx + 1 < len(allm) else None
        y += bh + 11 + (9 if side == "me" and nxt == "them" else 0)   # room for the receipt
    # receipt under the last message sent by Cal
    if receipt and last_me_bottom is not None:
        txt, ra = receipt
        c.text(txt, 206 - len(txt) * 4 + 1, last_me_bottom + 7, GREY, ra, "s")
    if typing is not None:                                        # Cal's input field
        txt, cursor = typing
        c.rect(8, 352, 208, 370, BG_HEAD)
        c.rect(8, 352, 208, 353, (24, 32, 42))
        c.text(txt, 13, 358, CREAM)
        if cursor:
            c.rect(13 + len(txt) * 6, 357, 14 + len(txt) * 6, 366, CREAM)
    if toast and toast_a > 0:                                     # EP03 'BRODY IS NOW OFFLINE.' box
        lines = toast.split("\n")
        c.rect(50, 238, 166, 280, (3, 3, 3), 0.92 * toast_a)
        for i, l in enumerate(lines):
            c.ctext(l, 247 + i * 13, (150, 150, 150), toast_a)
    a = c.a
    if buzz:
        a = np.roll(a, buzz, axis=1)
    return a


# ------------------------------------------------------------------ phone in hand (EP03 plate, Cal's sleeve)
def _cal_sleeve(a):
    """EP03's phone-in-hand plate is Brody's (yellow sleeve). Recolour the sleeve to Cal's hoodie
    (luminance preserved, mapped onto Cal's blue-grey from his EP03 close-ups)."""
    out = a.copy()
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    sleeve = (r - b > 35) & (g - b > 20) & (np.arange(H)[:, None] > 300)
    lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255.0
    hood = np.array([78, 92, 140], np.float32)
    out[sleeve] = (lum[sleeve, None] * 1.9 * hood).clip(0, 255)
    return out


PHONE_CAL = _cal_sleeve(PHONE)
SCREEN = (47, 81, 170, 310)                                        # inner screen on the art grid


def _screen_bg():
    x0, y0, x1, y1 = SCREEN
    yy, xx = np.mgrid[y0:y1, x0:x1]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - 20
    r = np.sqrt(((xx - cx) / 70) ** 2 + ((yy - cy) / 110) ** 2)
    lo, hi = np.array([12, 17, 25], np.float32), np.array([24, 33, 44], np.float32)
    k = np.clip(1 - r, 0, 1)[..., None]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    th = np.tile(bayer, ((y1 - y0) // 4 + 1, (x1 - x0) // 4 + 1))[: y1 - y0, : x1 - x0][..., None]
    k = np.floor(k * 4 + th) / 4
    return lo + (hi - lo) * k


SCREEN_BG = _screen_bg()


def phone(screen_fn, t, shake=0, dark=0.0):
    """Phone-in-hand shot: clear the EP03 lock screen (keeping the fingers), draw a new screen."""
    a = PHONE_CAL.copy()
    x0, y0, x1, y1 = SCREEN
    region = a[y0:y1, x0:x1]
    lum = region.sum(-1)
    keep = lum > 330                                               # fingers / thumb over the screen edge
    keep[:, 12:-10] = False                                        # (the centre is all screen)
    region[~keep] = SCREEN_BG[~keep]
    c = Canvas(a)
    screen_fn(c, t)
    out = c.a
    if shake:
        out = np.roll(out, shake, axis=1)
    if dark:
        out = out * (1 - dark)
    return out


def avatar():
    """Brody's chat avatar from EP03's header (art-grid pixels)."""
    return CHAT_OFF[9:45, 9:44]


AV = avatar()
AV_SMALL = AV[::2, ::2]                                           # 2:1 pixel-art reduction for the banner


def draw_avatar(c, cx, cy, scale=1):
    av = np.repeat(np.repeat(AV, scale, 0), scale, 1)
    h, w = av.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    c.a[y0:y0 + h, x0:x0 + w] = av


def calling_screen(c, t):
    c.ctext("CALLING", 104, GREY, 1.0, "s", cx=108)
    draw_avatar(c, 108, 150)
    c.ctext("BRODY", 178, CREAM, 1.0, "n", cx=108)
    dots = "." * (1 + int(t * 2.5) % 3)
    c.ctext(dots.ljust(3), 194, GREY, 1.0, "n", cx=108)
    c.rect(98, 268, 118, 288, (150, 52, 52))                     # end-call button
    c.rect(102, 277, 114, 279, CREAM)


def incoming_screen(c, t):
    c.ctext("INCOMING CALL", 104, GREY, 1.0, "s", cx=108)
    pulse = 0.5 + 0.5 * np.sin(t * 7)
    for r, al in [(24, 0.10), (20, 0.16)]:
        rr = r + pulse * 2
        yy, xx = np.mgrid[0:H, 0:W]
        ring = np.abs(np.sqrt((xx - 108) ** 2 + (yy - 150) ** 2) - rr) < 1
        c.a[ring] = c.a[ring] * (1 - al) + np.array([140, 170, 190]) * al
    draw_avatar(c, 108, 150)
    c.ctext("BRODY", 178, CREAM, 1.0, "n", cx=108)
    c.rect(70, 266, 92, 288, (150, 52, 52))                      # decline
    c.rect(75, 276, 87, 278, CREAM)
    c.rect(124, 266, 146, 288, (52, 118, 86))                    # accept
    c.rect(134, 271, 136, 283, CREAM)
    c.rect(129, 276, 141, 278, CREAM)


# ------------------------------------------------------------------ wide: Cal alone beside the river
def _wide_alone():
    a = WIDE.copy()
    # remove Brody: rebuild x 93..206 from the clean strip left of Cal (mirrored tiles keep the tree rhythm)
    strip = a[:, 0:26]                                            # left of Cal's cap halo (x>=30)
    tile = np.concatenate([strip, strip[:, ::-1]] * 3, axis=1)
    patch = tile[170:336, 0:116]
    ramp = np.clip((np.arange(116) - 0) / 8.0, 0, 1)[None, :, None]   # soft join beside Cal
    a[170:336, 92:208] = a[170:336, 92:208] * (1 - ramp) + patch * ramp
    a[150:170, 92:208] = a[150:170, 92:208] * 0.6 + tile[150:170, 0:116] * 0.4
    # the river: replace the dark lower band with water reflecting the bank, the trees and Cal
    top = 334
    depth = H - top
    src = a[top - depth:top][::-1]
    water = src * 0.42 + np.array([8, 16, 26]) * 0.58
    a[top:] = water
    return a


WIDE_ALONE = _wide_alone()


def wide(t):
    a = WIDE_ALONE.copy()
    top = 334
    for y in range(top, H):                                       # slow ripple + current shimmer
        k = (y - top) / (H - top)
        dx = int(round(np.sin(y * 0.7 + t * 2.2) * (1 + 2 * k)))
        a[y] = np.roll(WIDE_ALONE[y], dx, axis=0)
    c = Canvas(a)
    rng = np.random.default_rng(3)
    for i in range(26):                                           # faint moonlit current lines
        y = top + 3 + (i * 7) % (H - top - 4)
        x = (i * 37 + t * (6 + i % 4)) % (W + 20) - 10
        c.rect(x, y, x + 3 + i % 4, y + 1, (70, 92, 118), 0.35)
    c.rect(0, top, W, top + 1, (40, 52, 70), 0.8)                 # waterline
    for k in range(2):                                            # ring where the bank meets the water
        age = (t * 0.5 + k / 2) % 1
        c.rect(40 - age * 16, top + 2 + k, 92 + age * 16, top + 3 + k, (60, 80, 104), 0.3 * (1 - age))
    # phone glow at Cal's hand
    g = 0.55 + 0.25 * np.sin(t * 3)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - 52) ** 2 / 1.0 + (yy - 290) ** 2 / 0.6)
    m = np.clip(1 - d / 18, 0, 1)[..., None] * 0.22 * g
    c.a = c.a * (1 - m) + np.array([150, 190, 230]) * m
    return c.a


# ------------------------------------------------------------------ helpers
def seq(frames, t, fps=30, loop=False):
    i = int(t * fps)
    return frames[i % len(frames)] if loop else frames[min(i, len(frames) - 1)]


def pan(a, dx):
    """Camera drift in whole art pixels (EP03-style slow move); edges are clamped."""
    dx = int(round(dx))
    if dx == 0:
        return a
    out = np.roll(a, dx, axis=1)
    if dx > 0:
        out[:, :dx] = a[:, :1]
    else:
        out[:, dx:] = a[:, -1:]
    return out


def subtitle(c, name, line, k, name_col=GOLD):
    c.ctext(name, 60, name_col, k, "n")
    c.ctext(line, 70, (231, 223, 210), k, "b")


def black():
    return np.zeros((H, W, 3), np.float32)


def fade(a, k, to=None):
    to = np.zeros_like(a) if to is None else to
    return a * (1 - k) + to * k


# ------------------------------------------------------------------ shots
ME, THEM = "me", "them"


def s1(t):                                                        # 0-4 continuity on Cal's phone
    toast_a = 1.0 - ease((t - 0.7) / 0.5)
    typed = "BRODY?"
    msgs, typing, receipt = [], None, ("READ 11:47", 1.0)
    if 1.2 <= t < 2.3:
        n = min(len(typed), int((t - 1.2) / 0.15) + 1)
        typing = (typed[:n], int(t * 4) % 2 == 0)
    elif t >= 2.3:
        msgs = [("BRODY?", ME, (t - 2.3) / 0.25)]
        typing = ("", int(t * 3) % 2 == 0)
        receipt = ("DELIVERED", ease((t - 2.6) / 0.3))
    else:
        typing = ("", int(t * 3) % 2 == 0)
    return chat(t, False, msgs, "BRODY IS NOW\nOFFLINE.", toast_a, receipt, typing)


def s2(t):                                                        # 4-9 alone / calling / the ringtone
    if t < 1.6:                                                   # wide: alone beside the river
        a = wide(4 + t)
        return pan(a, -t * 2)
    if t < 3.0:                                                   # phone: calling Brody
        return phone(calling_screen, t - 1.6)
    if t < 3.9:                                                   # close: Cal hears it
        return pan(seq(CAL_A, t - 3.0), (t - 3.0) * 2)
    return pan(seq(CAL_B, (t - 3.9) * 0.6), (t - 3.9) * 3)        # ...and slowly looks toward it


def s3(t):                                                        # 9-14 ONLINE
    online = t >= 0.35
    buzz = (1 if int(t * 40) % 2 else -1) if (0.2 < t < 0.75 or 1.3 < t < 1.6 or 2.5 < t < 2.8) else 0
    toast_a = ease((t - 0.35) / 0.2) * (1 - ease((t - 1.2) / 0.4))
    msgs = [("BRODY?", ME, 1.0)]
    if t >= 1.3:
        msgs.append(("I'M OKAY.", THEM, (t - 1.3) / 0.25))
    if t >= 2.5:
        msgs.append(("WHERE ARE YOU?", THEM, (t - 2.5) / 0.25))
    typed = "I'M BY THE RIV"
    typing = ("", int(t * 3) % 2 == 0)
    if t >= 3.3:
        n = min(len(typed), int((t - 3.3) / 0.12) + 1)
        typing = (typed[:n], True if t < 4.3 else int(t * 3) % 2 == 0)   # ...stops. cursor blinks.
    return chat(t, online, msgs, "BRODY IS NOW\nONLINE.", toast_a, ("DELIVERED", 1.0) if t < 0.35 else ("READ", 1.0),
                typing, buzz)


S3_END_MSGS = [("BRODY?", ME, 1.0), ("I'M OKAY.", THEM, 1.0), ("WHERE ARE YOU?", THEM, 1.0)]


def s4(t):                                                        # 14-20 the message, the voice, the call
    if t < 1.6:
        buzz = (1 if int(t * 40) % 2 else -1) if t < 0.3 else 0
        return chat(t, True, S3_END_MSGS + [("WHY DID YOU LEAVE ME?", THEM, t / 0.25)], None, 0, ("READ", 1.0),
                    ("I'M BY THE RIV", int(t * 3) % 2 == 0), buzz)
    if t < 3.6:                                                   # Cal. Completely still.
        a = CAL_B[-1].copy()
        c = Canvas(a)
        k = ease((t - 2.0) / 0.2) * (1 - ease((t - 3.2) / 0.3))
        if k > 0:
            subtitle(c, "BRODY", "CAL?", k)
        return c.a
    tt = t - 3.6                                                  # incoming call
    shake = (1 if int(tt * 40) % 2 else -1) if (tt % 1.1) < 0.55 else 0
    return phone(incoming_screen, tt, shake)


def s5(t):                                                        # 20-25 DON'T ANSWER.
    if t >= 4.6:
        return black()
    a = np.zeros((H, W, 3), np.float32)
    a[:] = BG_BODY
    a[47:] = SCREEN_BG.mean((0, 1))
    c = Canvas(a)
    c.ctext("INCOMING CALL", 92, GREY, 1.0, "s")
    big_av = np.repeat(np.repeat(AV, 2, 0), 2, 1)                 # close-up: avatar 2x
    h_, w_ = big_av.shape[:2]
    pulse = 0.5 + 0.5 * np.sin(t * 7) if t < 1.6 else 0.0
    yy, xx = np.mgrid[0:H, 0:W]
    for r, al in [(36, 0.10), (31, 0.16)]:
        ring = np.abs(np.sqrt((xx - 108) ** 2 + (yy - 160) ** 2) - (r + pulse * 2)) < 1
        c.a[ring] = c.a[ring] * (1 - al) + np.array([140, 170, 190]) * al
    c.a[160 - h_ // 2:160 - h_ // 2 + h_, 108 - w_ // 2:108 - w_ // 2 + w_] = big_av
    c.ctext("BRODY", 202, CREAM, 1.0, "b")
    c.rect(58, 300, 90, 332, (150, 52, 52))
    c.rect(66, 315, 82, 317, CREAM)
    c.rect(126, 300, 158, 332, (52, 118, 86))
    c.rect(141, 308, 143, 324, CREAM)
    c.rect(134, 315, 150, 317, CREAM)
    if t >= 2.6:                                                  # the banner drops
        k = ease((t - 2.6) / 0.35)
        y0 = int(-48 + 60 * k)
        c.rect(8, y0, 208, y0 + 42, (20, 26, 34), 0.97)
        c.rect(8, y0 + 41, 208, y0 + 42, (44, 69, 95))
        if y0 + 6 >= 0:
            c.a[y0 + 6:y0 + 6 + AV_SMALL.shape[0], 14:14 + AV_SMALL.shape[1]] = AV_SMALL
        c.text("BRODY", 38, y0 + 7, GOLD)
        c.text("NOW", 190, y0 + 8, GREY, 1.0, "s")
        c.text("DON'T ANSWER.", 38, y0 + 21, CREAM, 1.0, "b")
    a = c.a
    if t < 1.6:
        a = np.roll(a, (1 if int(t * 40) % 2 else -1) if (t % 1.1) < 0.55 else 0, axis=1)
    push = 0.0
    return a


def s6(t):                                                        # 25-28 title card
    c = Canvas(TITLE)
    c.rect(20, 182, 196, 224, TITLE[300, 100])                    # clear EP03's two lines
    k1, k2 = ease((t - 0.2) / 0.4), ease((t - 0.7) / 0.4)
    c.ctext("EP. 04 - DON'T ANSWER", 186, (179, 182, 181), k1)
    c.ctext("FOLLOW FOR PART 5", 210, (214, 210, 202), k2, "b")
    a = c.a
    if t < 0.3:
        a = fade(a, 1 - t / 0.3)
    return a


# ================================================================== v2: corrected continuity
# Real Cal = blue tones, his own chat UI, blue hoodie sleeve.
# Fake Cal = EP03's grey hollow-eyed impostor; he holds BRODY'S phone (EP03's '• CAL' message screen),
#            shown with a grey sleeve. Every message/call from 'BRODY' comes from Fake Cal on that phone.
BPHONE = plate("bphone")
FAKE = [plate(f"fake_{k:02d}") for k in range(6, 17)]             # hollow-eyed impostor (pre-jaw) frames


def _fake_sleeve(a):
    out = a.copy()
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    sleeve = (r - b > 35) & (g - b > 20) & (np.arange(H)[:, None] > 300)
    lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255.0
    out[sleeve] = (lum[sleeve, None] * 1.7 * np.array([92, 94, 100], np.float32)).clip(0, 255)
    return out


BPHONE_FAKE = _fake_sleeve(BPHONE)
BSCREEN = (50, 128, 165, 300)                                     # below Brody's '• CAL' header


def brody_phone(draw_fn, t, shake=0):
    """Fake Cal holding Brody's phone: EP03's Brody-phone plate, grey sleeve, new content under the header."""
    a = BPHONE_FAKE.copy()
    x0, y0, x1, y1 = BSCREEN
    region = a[y0:y1, x0:x1]
    keep = region.sum(-1) > 330
    keep[:, 10:-8] = False
    sb = SCREEN_BG[y0 - SCREEN[1]:y1 - SCREEN[1], x0 - SCREEN[0]:x1 - SCREEN[0]]
    region[~keep] = sb[~keep]
    c = Canvas(a)
    draw_fn(c, t)
    out = c.a
    drift = int(round(np.sin(t * 1.3) * 1))                       # handheld
    out = np.roll(out, drift + shake, axis=1)
    return out


def bphone_card(c, text_, y, a=1.0, sent=False):
    """Message on Brody's phone: Cal's messages arrive as EP03's centred card; sent ones sit right."""
    lines = wrap(text_, 15)
    tw = max(len(l) for l in lines) * 6 - 1
    bh = 13 + 11 * (len(lines) - 1)
    if sent:
        x1 = 160
        x0 = x1 - tw - 8
    else:
        x0 = int(108 - (tw + 8) / 2)
        x1 = x0 + tw + 8
    c.rect(x0, y, x1 + 1, y + bh, BUBBLE_ME if sent else (40, 62, 80), ease(a))
    for i, l in enumerate(lines):
        c.text(l, x0 + 4, y + 3 + i * 11, CREAM, ease(a))
    return y + bh


def _clean_device():
    """Brody's phone on its own (for the riverbank shot): EP03 device with the fingers painted out."""
    a = PHONE.copy()
    x0, y0, x1, y1 = 41, 75, 176, 318
    d = a[y0:y1, x0:x1].copy()
    ref = d[150 - y0]                                              # a clean row of bezel + screen
    for y in range(185 - y0, 270 - y0):
        d[y, :8] = ref[:8]
        d[y, -8:] = ref[-8:]
    top = d[:14][::-1].copy()
    top[:, 30:-30] = d[14 + 2, 30:-30]                              # no speaker slit at the bottom
    d[-14:] = top
    for y in range(220 - y0, y1 - y0 - 14):                         # thumb area: rebuild bezel columns
        d[y, :8] = ref[:8]
        d[y, -8:] = ref[-8:]
    mask = np.ones(d.shape[:2], bool)
    for yy_, xx_ in [(0, 0), (0, -1), (-1, 0), (-1, -1)]:          # rounded corners
        mask[yy_, xx_] = False
    return d, mask


DEVICE, DEVICE_MASK = _clean_device()


def _ground():
    """Top-down riverbank at night: wet gravel, the water's edge along the top, in EP03's blues."""
    rng = np.random.default_rng(12)
    yy, xx = np.mgrid[0:H, 0:W]
    base = np.array([10, 15, 22], np.float32) + (yy / H)[..., None] * np.array([2, 3, 4], np.float32)
    a = np.repeat(base[None], 1, 0)[0].copy()
    for _ in range(1400):                                          # pebbles, lit on their top edge
        x, y = rng.integers(0, W), rng.integers(70, H)
        r = rng.integers(1, 4)
        col = np.array([26, 34, 44]) * rng.uniform(0.8, 1.6)
        a[y:y + r, x:x + r + 1] = col
        if y - 1 >= 0:
            a[y - 1, x:x + r] = np.minimum(255, col * 1.6)              # wet top edge catching the light
    a[:64] = np.array([6, 12, 20])                                 # water
    return a


GROUND = _ground()


def riverbank_phone(t, ring=True, shadow=0.0):
    a = GROUND.copy()
    c = Canvas(a)
    for i in range(30):                                            # water lapping at the edge
        y = 4 + (i * 13) % 58
        x = (i * 41 + t * 8) % (W + 30) - 15
        c.rect(x, y, x + 4 + i % 5, y + 1, (40, 60, 80), 0.5)
    edge = 62 + int(round(np.sin(t * 1.6) * 1.5))
    c.rect(0, edge, W, edge + 2, (34, 50, 66), 0.8)
    # the screen's light on the gravel
    glow = np.clip(1 - np.sqrt(((np.mgrid[0:H, 0:W][1] - 108) / 110.0) ** 2 + ((np.mgrid[0:H, 0:W][0] - 200) / 150.0) ** 2), 0, 1)
    k = (0.55 + 0.45 * np.sin(t * 10)) if ring else 0.35
    c.a = c.a * (1 + glow[..., None] * 2.2 * k) + glow[..., None] * np.array([10, 18, 28]) * k
    dx = (1 if int(t * 40) % 2 else -1) if ring and (t % 1.0) < 0.5 else 0
    ox, oy = 41 + dx, 80
    dev = DEVICE.copy()
    sx0, sy0 = 6, 6
    scr = dev[sy0:-sy0, sx0:-sx0]
    iy = np.clip(np.arange(scr.shape[0]), 0, SCREEN_BG.shape[0] - 1)
    ix = np.clip(np.arange(scr.shape[1]), 0, SCREEN_BG.shape[1] - 1)
    scr[:] = SCREEN_BG[iy][:, ix]
    region = c.a[oy:oy + dev.shape[0], ox:ox + dev.shape[1]]
    region[DEVICE_MASK] = dev[DEVICE_MASK]
    cc = Canvas(c.a)
    cc.ctext("INCOMING CALL" if ring else "MISSED CALL", oy + 40, GREY, 1.0, "s", cx=108 + dx)
    cc.ctext("CAL", oy + 70, CREAM, 1.0, "b", cx=108 + dx)
    if ring:
        cc.rect(78 + dx, oy + 190, 98 + dx, oy + 210, (150, 52, 52))
        cc.rect(118 + dx, oy + 190, 138 + dx, oy + 210, (52, 118, 86))
    out = cc.a
    if shadow:                                                     # someone steps over it
        yy = np.arange(H)[:, None, None]
        edge_y = -60 + shadow * (H + 120)
        m = np.clip((edge_y - yy) / 60.0, 0, 1) * 0.75
        out = out * (1 - m)
    return out


def fake_face(t):
    a = seq(FAKE, t * 0.8).copy()
    yy = np.arange(H)[:, None, None] / H
    light = np.clip((yy - 0.45) / 0.55, 0, 1)                       # phone glow from below
    a = a * (0.75 + 0.25 * light) + np.array([40, 60, 80]) * light * 0.25
    return pan(a, -t * 2)


def connected_screen(c, t):
    c.ctext("CONNECTED", 104, (120, 170, 140), 1.0, "s", cx=108)
    draw_avatar(c, 108, 150)
    c.ctext("BRODY", 178, CREAM, 1.0, "n", cx=108)
    secs = int(t)
    c.ctext(f"00:0{min(9, secs)}", 194, GREY, 1.0, "n", cx=108)
    c.rect(98, 268, 118, 288, (150, 52, 52))
    c.rect(102, 277, 114, 279, CREAM)


def incoming_then_answer(c, t):
    if t < 1.3:
        incoming_screen(c, t)
    else:
        incoming_screen(c, t)
        k = min(1.0, (t - 1.3) / 0.15)
        c.rect(124, 266, 147, 289, (120, 210, 160), 0.6 * (1 - abs(1 - 2 * k)))


CAL_MSG = "BRODY? WHERE ARE YOU?"
GEAR = CAL_A[0] * 0 + plate("cal_a_25") if False else plate("cal_a_25")


def _gear_insert_art():
    """Brody's rods, landing net and pack from his EP03 medium shot, turned on their side (lying on the
    ground) and feathered into the dark. Art stays exactly as drawn; 90-degree turns are lossless."""
    crop = GEAR[50:345, 152:216]
    lying = np.rot90(crop, k=-1).copy()                           # pack on its side, rods pointing left
    h, w = lying.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    fe = np.minimum.reduce([xx / 18.0, (w - 1 - xx) / 18.0, yy / 10.0, (h - 1 - yy) / 10.0])
    alpha = np.clip(fe, 0, 1)[..., None] * 0.92
    return lying * 1.05, alpha


GEAR_ART, GEAR_ALPHA = _gear_insert_art()


def _ground2():
    """Wet gravel at the close-up's chunkier pixel scale (drawn at half size, doubled)."""
    rng = np.random.default_rng(21)
    h, w = H // 2, W // 2
    a = np.zeros((h, w, 3), np.float32) + np.array([9, 14, 20])
    for _ in range(700):
        x, y = rng.integers(0, w), rng.integers(30, h)
        r = rng.integers(1, 3)
        col = np.array([16, 22, 30]) * rng.uniform(0.8, 1.4)
        a[y:y + r, x:x + r + 1] = col
        a[max(0, y - 1), x:x + r] = np.minimum(255, col * 1.4)
    a[:28] = np.array([5, 11, 19])
    return np.repeat(np.repeat(a, 2, 0), 2, 1)


GROUND2 = _ground2()


def gear_insert(t):
    a = GROUND2.copy()
    c = Canvas(a)
    for i in range(14):                                            # the river at the top of frame
        y = 4 + (i * 11) % 48
        x = (i * 37 + t * 7) % (W + 30) - 15
        c.rect(x, y, x + 6 + (i % 3) * 2, y + 2, (36, 56, 76), 0.5)
    edge = 56 + 2 * int(round(np.sin(t * 1.5)))
    c.rect(0, edge, W, edge + 2, (30, 46, 62), 0.8)
    ox = int(round(-60 + t * 10))                                  # slow pan along the abandoned gear
    oy = 150
    h, w = GEAR_ART.shape[:2]
    x0, x1 = max(0, ox), min(W, ox + w)
    if x1 > x0:
        reg = c.a[oy:oy + h, x0:x1]
        ga, al = GEAR_ART[:, x0 - ox:x1 - ox], GEAR_ALPHA[:, x0 - ox:x1 - ox]
        c.a[oy:oy + h, x0:x1] = reg * (1 - al) + ga * al
    # his headlamp, dropped in the gravel, still on
    fl = 0.85 + 0.15 * np.sin(t * 23) * np.sin(t * 7)
    yy, xx = np.mgrid[0:H, 0:W]
    lx, ly = 70 + int(round(-60 + t * 10)) + 110, 226                # lying just below the net, beam across it
    cone = np.clip(1 - np.sqrt(((xx - lx + 50) / 80.0) ** 2 + ((yy - ly + 30) / 40.0) ** 2), 0, 1) * (xx < lx + 4)
    c.a = c.a * (1 + cone[..., None] * 0.9 * fl) + cone[..., None] * np.array([40, 30, 14]) * fl
    c.rect(lx - 3, ly - 2, lx + 3, ly + 4, (30, 30, 34))
    c.rect(lx + 2, ly - 1, lx + 5, ly + 3, (255, 214, 140), fl)
    return c.a


def v_a(t):                                                        # 0-4 real Cal: no answer
    toast_a = 1.0 - ease((t - 0.5) / 0.4)
    msgs, receipt = [], ("READ 11:47", 1.0)
    typing = ("", int(t * 3) % 2 == 0)
    if 0.8 <= t < 2.8:
        typing = (CAL_MSG[:min(len(CAL_MSG), int((t - 0.8) / 0.09) + 1)][-17:], int(t * 4) % 2 == 0)
    elif t >= 2.8:
        msgs = [(CAL_MSG, ME, (t - 2.8) / 0.25)]
        receipt = ("DELIVERED", ease((t - 3.1) / 0.3))
    return chat(t, False, msgs, "BRODY IS NOW\nOFFLINE.", toast_a, receipt, typing)


def notif_screen(c, t, ox, oy, dx):
    """Brody's lock screen: Cal's message arriving as a notification."""
    cc = c
    cc.ctext("11:52", oy + 34, (150, 160, 170), 1.0, "b", cx=108 + dx)
    k = ease(t / 0.25)
    cc.rect(ox + 10, oy + 70, ox + 124, oy + 112, (30, 40, 52), 0.95 * k)
    cc.text("CAL", ox + 16, oy + 76, (150, 186, 220), k)
    cc.text("NOW", ox + 106, oy + 77, GREY, k, "s")
    cc.text("BRODY? WHERE", ox + 16, oy + 88, CREAM, k)
    cc.text("ARE YOU?", ox + 16, oy + 99, CREAM, k)


def bank_phone(t, shadow=0.0):
    """Brody's phone face-up on the gravel where he left it. Lights up with Cal's message."""
    a = GROUND.copy()
    c = Canvas(a)
    for i in range(30):
        y = 4 + (i * 13) % 58
        x = (i * 41 + t * 8) % (W + 30) - 15
        c.rect(x, y, x + 4 + i % 5, y + 1, (40, 60, 80), 0.5)
    edge = 62 + int(round(np.sin(t * 1.6) * 1.5))
    c.rect(0, edge, W, edge + 2, (34, 50, 66), 0.8)
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.clip(1 - np.sqrt(((xx - 108) / 110.0) ** 2 + ((yy - 200) / 150.0) ** 2), 0, 1)
    k = 0.9 if t > 0.1 else 0.2
    c.a = c.a * (1 + glow[..., None] * 2.2 * k) + glow[..., None] * np.array([10, 18, 28]) * k
    dx = (1 if int(t * 40) % 2 else -1) if 0.1 < t < 0.5 else 0
    ox, oy = 41 + dx, 80
    dev = DEVICE.copy()
    scr = dev[6:-6, 6:-6]
    iy = np.clip(np.arange(scr.shape[0]), 0, SCREEN_BG.shape[0] - 1)
    ix = np.clip(np.arange(scr.shape[1]), 0, SCREEN_BG.shape[1] - 1)
    scr[:] = SCREEN_BG[iy][:, ix] * (1.0 if t > 0.1 else 0.3)
    region = c.a[oy:oy + dev.shape[0], ox:ox + dev.shape[1]]
    region[DEVICE_MASK] = dev[DEVICE_MASK]
    if t > 0.1:
        notif_screen(c, t - 0.1, ox, oy, dx)
    out = c.a
    if shadow:                                                     # someone steps over it, reaching down
        yy3 = np.arange(H)[:, None, None]
        edge_y = -60 + shadow * (H + 140)
        out = out * (1 - np.clip((edge_y - yy3) / 70.0, 0, 1) * 0.8)
    return out


def v_d(t):                                                        # Brody's phone on the bank -> a shadow
    return bank_phone(t, shadow=ease((t - 0.75) / 0.65))


def v_e(t):                                                        # Fake Cal, lit by Brody's phone
    return fake_face(t)


def v_f(t):                                                        # Fake Cal types on Brody's phone
    def draw(c, tt):
        y = bphone_card(c, CAL_MSG, 136)
        typed1, typed2 = "I'M OKAY.", "WHERE ARE YOU?"
        field = ""
        if tt < 0.85:
            field = typed1[:int(tt / 0.09) + 1]
        elif tt < 1.0:
            field = ""
        elif tt < 2.15:
            field = typed2[:int((tt - 1.0) / 0.08) + 1]
        if tt >= 0.85:
            y = bphone_card(c, typed1, y + 10, (tt - 0.85) / 0.2, sent=True)
        if tt >= 2.15:
            y = bphone_card(c, typed2, y + 10, (tt - 2.15) / 0.2, sent=True)
        c.rect(54, 278, 162, 292, BG_HEAD)
        c.text(field[-17:], 57, 282, CREAM)
        if int(tt * 4) % 2 == 0:
            c.rect(57 + len(field[-17:]) * 6, 281, 58 + len(field[-17:]) * 6, 290, CREAM)
    return brody_phone(draw, t)


def v_g(t):                                                        # real Cal receives exactly those
    toast_a = ease(t / 0.12) * (1 - ease((t - 0.6) / 0.25))
    buzz = (1 if int(t * 40) % 2 else -1) if (t < 0.25 or 0.3 < t < 0.5 or 0.8 < t < 1.0) else 0
    msgs = [(CAL_MSG, ME, 1.0)]
    if t >= 0.3:
        msgs.append(("I'M OKAY.", THEM, (t - 0.3) / 0.2))
    if t >= 0.8:
        msgs.append(("WHERE ARE YOU?", THEM, (t - 0.8) / 0.2))
    return chat(t, True, msgs, "BRODY IS NOW\nONLINE.", toast_a, ("READ", 1.0), ("", int(t * 3) % 2 == 0), buzz)


G_END = [(CAL_MSG, ME, 1.0), ("I'M OKAY.", THEM, 1.0), ("WHERE ARE YOU?", THEM, 1.0)]


def v_g2(t):                                                       # he starts typing where he is...
    typed = "I'M BY THE RIV"
    n = min(len(typed), int(t / 0.08) + 1)
    return chat(t, True, G_END, None, 0, ("READ", 1.0), (typed[:n], True))


def v_h1(t):                                                       # ...a voice in the dark
    a = pan(seq(CAL_A, t), t * 1.5).copy()
    c = Canvas(a)
    k = ease((t - 0.3) / 0.2) * (1 - ease((t - 1.35) / 0.25))
    if k > 0:
        subtitle(c, "BRODY", "CAL?", k)
    return c.a


def v_h2(t):                                                       # he looks toward it
    return pan(seq(CAL_B, t * 0.6), t * 3)


def v_i(t):                                                        # Fake Cal calls from Brody's phone
    def draw(c, tt):
        c.ctext("CALLING", 150, GREY, 1.0, "s", cx=108)
        c.ctext("CAL", 166, CREAM, 1.0, "b", cx=108)
        c.ctext("." * (1 + int(tt * 2.5) % 3), 184, GREY, 1.0, "n", cx=108)
        c.rect(98, 262, 118, 280, (150, 52, 52))
        c.rect(102, 270, 114, 272, CREAM)
    return brody_phone(draw, t)


def incoming_hesitate(c, t):
    incoming_screen(c, t)
    if t >= 3.15:                                                  # answers
        k = min(1.0, (t - 3.15) / 0.15)
        c.rect(124, 266, 147, 289, (120, 210, 160), 0.6 * (1 - abs(1 - 2 * k)))


def v_j(t):                                                        # INCOMING CALL - BRODY. He hesitates.
    ring = t < 2.2 and (t % 1.1) < 0.55
    shake = (1 if int(t * 40) % 2 else -1) if ring else 0
    return phone(incoming_hesitate, t, shake)


def v_k(t):                                                        # connected. Cal's own voice.
    a = phone(connected_screen, t + 1)
    c = Canvas(a)
    k = ease((t - 0.25) / 0.12)
    if k > 0:
        c.ctext("FOUND YOU.", 70, (231, 223, 210), k, "b")          # no speaker label: the voice says who it is
    return c.a


def v_black(t):
    return black()


SHOTS = [(4.0, v_a), (1.4, gear_insert), (1.4, v_d), (1.2, v_e), (2.6, v_f), (1.4, v_g), (1.6, v_g2),
         (1.6, v_h1), (1.8, v_h2), (1.4, v_i), (3.6, v_j), (2.0, v_k), (0.3, v_black), (2.7, s6)]
NAMES = ["chat1", "gear", "bank", "fake", "fake_type", "recv", "type", "voice", "look", "fake_call",
         "incoming", "found", "black", "title"]
ST = np.cumsum([0] + [d for d, _ in SHOTS])
T0 = dict(zip(NAMES, ST[:-1]))
DUR = float(ST[-1])


# ------------------------------------------------------------------ audio (stereo, 48 kHz)
def tone(f, d, vol, env_a=0.005, env_r=0.08):
    t = np.arange(int(SR * d)) / SR
    e = np.minimum(1, t / env_a) * np.minimum(1, (d - t) / env_r)
    return (np.sin(2 * np.pi * f * t) * e * vol).astype(np.float32)


def noise(n, seed=1):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def lowpass(x, k=8):
    return np.convolve(x, np.ones(k) / k, "same").astype(np.float32)


def reverb(x, secs=1.6, wet=0.5, seed=4):
    from scipy.signal import fftconvolve
    t = np.arange(int(SR * secs)) / SR
    ir = noise(len(t), seed) * np.exp(-t * 4.0)
    ir = lowpass(ir, 6)
    y = fftconvolve(x, ir)[: len(x) + len(ir)] * 0.08
    out = np.zeros(len(y), np.float32)
    out[: len(x)] += x * (1 - wet)
    out += y * wet
    return out


class Mix:
    def __init__(self, d):
        self.L = np.zeros(int(SR * (d + 2)), np.float32)
        self.R = np.zeros_like(self.L)

    def add(self, x, at, pan=0.0, vol=1.0):
        i = int(at * SR)
        j = min(len(self.L), i + len(x))
        if i >= len(self.L) or j <= i:
            return
        gl, gr = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
        self.L[i:j] += x[: j - i] * vol * gl
        self.R[i:j] += x[: j - i] * vol * gr

    def env(self, t0, t1, g0, g1):
        i, j = int(t0 * SR), int(t1 * SR)
        g = np.linspace(g0, g1, j - i)
        self.L[i:j] *= g
        self.R[i:j] *= g


def river(d, seed):
    x = lowpass(noise(int(SR * d), seed), 30)
    x2 = lowpass(noise(int(SR * d), seed + 1), 6) * 0.25
    t = np.arange(len(x)) / SR
    return (x + x2) * (0.8 + 0.2 * np.sin(t * 0.7 + seed))


def buzz(d=0.45, vol=0.13):
    t = np.arange(int(SR * d)) / SR
    x = np.sign(np.sin(2 * np.pi * 150 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t))
    return lowpass(x * vol * np.minimum(1, (d - t) / 0.03), 10)


def notif(vol=0.18):
    return np.concatenate([tone(1320, 0.07, vol), tone(1760, 0.12, vol * 0.8, env_r=0.1)])


def key_click(seed):
    return lowpass(noise(int(SR * 0.012), seed), 3) * np.exp(-np.arange(int(SR * 0.012)) / 120) * 0.12


def sent_whoosh():
    t = np.arange(int(SR * 0.16)) / SR
    return (np.sin(2 * np.pi * (500 + 1800 * t) * t) * np.exp(-t * 18) * 0.12).astype(np.float32)


def ringback(d):
    """Outgoing call ring heard from Cal's own phone (two-tone, 2 s on / 2 s off cadence, shortened)."""
    out = np.zeros(int(SR * d), np.float32)
    for k in np.arange(0, d, 1.6):
        seg = tone(440, 0.8, 0.05) + tone(480, 0.8, 0.05)
        i = int(k * SR)
        out[i:i + len(seg)] += seg[: len(out) - i]
    return out


def ringtone(d):
    """Brody's phone ringing somewhere in the dark: a simple marimba-like motif, distant and wet."""
    notes = [76, 79, 83, 79, 76, 79, 83, 86]
    out = np.zeros(int(SR * d), np.float32)
    step = 0.16
    k = 0.0
    i = 0
    while k < d:
        f = 440 * 2 ** ((notes[i % len(notes)] - 69) / 12)
        t = np.arange(int(SR * 0.3)) / SR
        n = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 14) * 0.2
        j = int(k * SR)
        out[j:j + len(n)] += n[: len(out) - j]
        k += step if (i % 8) != 7 else step + 0.7
        i += 1
    out = lowpass(out, 14)                                        # through trees and distance
    return reverb(out, 1.8, 0.65)


def build_audio(brody_voice):
    m = Mix(DUR)
    amb = river(DUR + 1, 3) * 0.2
    m.add(amb, 0, 0.0)
    # S1
    for i in range(6):
        m.add(key_click(i), ST[0] + 1.2 + i * 0.15, 0.1)
    m.add(sent_whoosh(), ST[0] + 2.3)
    # S2
    m.add(river(1.6, 9) * 0.12, ST[1], -0.2)                      # the river is closer in the wide
    m.add(ringback(2.6), ST[1] + 1.65, 0.15)
    rt = ringtone(4.0)
    m.add(rt[: int(SR * 3.4)], ST[1] + 1.9, -0.75, 0.32)           # off to the left, in the dark
    # S3: the ringing stops dead as the call ends
    m.env(ST[2] - 0.02, ST[2] + 0.02, 1.0, 0.0)
    m.env(ST[2] + 0.02, ST[2] + 0.4, 0.0, 1.0)
    m.add(buzz(), ST[2] + 0.2)
    m.add(notif(), ST[2] + 0.35)
    m.add(buzz(0.3), ST[2] + 1.3)
    m.add(notif(0.16), ST[2] + 1.3)
    m.add(buzz(0.3), ST[2] + 2.5)
    m.add(notif(0.16), ST[2] + 2.5)
    for i in range(14):
        m.add(key_click(20 + i), ST[2] + 3.3 + i * 0.12, 0.1)
    # S4
    m.add(buzz(0.3), ST[3])
    m.add(notif(0.16), ST[3])
    m.env(ST[3] + 1.6, ST[3] + 2.0, 1.0, 0.45)                    # world drains away
    v = reverb(lowpass(brody_voice, 3), 1.4, 0.45, 7)
    m.add(v, ST[3] + 2.0, -0.6, 1.1)
    for k in np.arange(0, 2.4, 1.1):                              # incoming call vibration
        m.add(buzz(0.55, 0.15), ST[3] + 3.6 + k)
    # S5: vibration, then nothing, then the banner
    for k in np.arange(0, 1.6, 1.1):
        m.add(buzz(0.55, 0.15), ST[4] + k)
    m.env(ST[4] + 1.6, ST[4] + 2.2, 0.45, 0.0)                    # intentional silence
    m.L[int((ST[4] + 2.2) * SR): int((ST[4] + 4.6) * SR)] = 0
    m.R[int((ST[4] + 2.2) * SR): int((ST[4] + 4.6) * SR)] = 0
    m.add(notif(0.24), ST[4] + 2.6)
    # S6: low tail under the title
    t = np.arange(int(SR * 3.0)) / SR
    drone = (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t)) * np.minimum(1, t / 0.6) * \
        np.minimum(1, (3.0 - t) / 0.8) * 0.05
    m.add(drone.astype(np.float32), ST[5])
    n = int(DUR * SR)
    st = np.stack([m.L[:n], m.R[:n]], 1)
    st = st / max(1e-6, np.abs(st).max()) * 0.80
    return st


def phoneline(x):
    """Voice heard through a phone earpiece: band-limited, slightly crushed."""
    lo = lowpass(x, 14)
    band = lowpass(x, 3) - lo
    return (band * 1.0).astype(np.float32)                         # clean: Cal's own voice, just on a phone line


def gravel(seed):
    n = int(SR * 0.18)
    t = np.arange(n) / SR
    return lowpass(noise(n, seed), 2) * np.exp(-t * 25) * 0.35


def build_audio2(brody_voice, cal_voice):
    m = Mix(DUR)
    T = T0
    amb = river(DUR + 1, 3) * 0.2
    wind = lowpass(noise(int(SR * (DUR + 1)), 55), 60) * 0.5 * (0.6 + 0.4 * np.sin(np.arange(int(SR * (DUR + 1))) / SR * 0.4))
    m.add(amb[: int(SR * T["black"])], 0, 0.0)
    m.add(wind[: int(SR * T["black"])].astype(np.float32) * 0.6, 0, 0.3)
    for i in range(len(CAL_MSG)):
        if CAL_MSG[i] != " ":
            m.add(key_click(i), T["chat1"] + 0.8 + i * 0.09, 0.1)
    m.add(sent_whoosh(), T["chat1"] + 2.8)
    m.add(river(2.8, 10) * 0.2, T["gear"], 0.0)                    # at the water's edge
    m.add(buzz(0.4, 0.13) + lowpass(noise(int(SR * 0.4), 31), 2) * 0.03, T["bank"] + 0.1)   # buzz on gravel
    m.add(notif(0.12), T["bank"] + 0.12)
    m.add(gravel(41), T["bank"] + 0.7)                              # slow steps
    m.add(gravel(42), T["bank"] + 1.15)
    t_ = np.arange(int(SR * 1.4)) / SR
    m.add((np.sin(2 * np.pi * 49 * t_) * np.minimum(1, t_ / 0.5) * np.minimum(1, (1.4 - t_) / 0.4) * 0.07)
          .astype(np.float32), T["fake"])
    for i in range(9):
        m.add(key_click(60 + i), T["fake_type"] + i * 0.09, 0.0)
    m.add(sent_whoosh(), T["fake_type"] + 0.85)
    for i in range(14):
        m.add(key_click(80 + i), T["fake_type"] + 1.0 + i * 0.08, 0.0)
    m.add(sent_whoosh(), T["fake_type"] + 2.15)
    m.add(buzz(0.25), T["recv"])
    m.add(notif(0.16), T["recv"] + 0.02)
    m.add(buzz(0.2), T["recv"] + 0.3)
    m.add(notif(0.16), T["recv"] + 0.3)
    m.add(buzz(0.2), T["recv"] + 0.8)
    m.add(notif(0.16), T["recv"] + 0.8)
    for i in range(14):
        m.add(key_click(100 + i), T["type"] + i * 0.08, 0.1)
    m.env(T["voice"], T["voice"] + 0.4, 1.0, 0.35)                   # the world drains away
    m.env(T["voice"] + 0.4, T["found"], 0.35, 0.35)
    v = reverb(lowpass(brody_voice, 3), 1.6, 0.55, 7)               # distant, out in the dark, left
    m.add(v, T["voice"] + 0.3, -0.65, 1.0)
    m.add(tone(880, 0.05, 0.05), T["fake_call"] + 0.1, 0.0)
    for k in [0.0, 1.1]:
        m.add(buzz(0.55, 0.15), T["incoming"] + k)
    m.L[int((T["incoming"] + 2.2) * SR): int((T["incoming"] + 3.1) * SR)] = 0   # a held breath of silence
    m.R[int((T["incoming"] + 2.2) * SR): int((T["incoming"] + 3.1) * SR)] = 0
    m.add(tone(1500, 0.04, 0.08), T["incoming"] + 3.15)
    m.add(lowpass(noise(int(SR * 2.0), 77), 4) * 0.010, T["found"], 0.0)
    m.add(phoneline(cal_voice) * 1.4, T["found"] + 0.25, 0.0)        # close, centred: in his ear
    m.L[int(T["black"] * SR): int(T["title"] * SR)] = 0
    m.R[int(T["black"] * SR): int(T["title"] * SR)] = 0
    t_ = np.arange(int(SR * 2.7)) / SR
    drone = (np.sin(2 * np.pi * 55 * t_) + 0.5 * np.sin(2 * np.pi * 82.4 * t_)) * np.minimum(1, t_ / 0.6) * \
        np.minimum(1, (2.7 - t_) / 0.8) * 0.05
    m.add(drone.astype(np.float32), T["title"])
    n = int(DUR * SR)
    st = np.stack([m.L[:n], m.R[:n]], 1)
    return st / max(1e-6, np.abs(st).max()) * 0.80


# ------------------------------------------------------------------ render
def frame_at(t):
    for (d, fn), t0 in zip(SHOTS, ST[:-1]):
        if t < t0 + d:
            return fn(t - t0)
    return SHOTS[-1][1](SHOTS[-1][0] - 1e-3)


def main():
    import wave
    out = os.path.join(HERE, "FW-AD-EP04_dont_answer" + ("_preview" if PREVIEW else "") + ".mp4")
    voice_path = os.path.join(HERE, "..", "..", "library", "voices", "brody_cal_question_ad.mp3")
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", voice_path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).copy()
    nz = np.where(np.abs(v) > 0.01)[0]
    v = v[max(0, nz[0] - 600): nz[-1] + 2400]
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(HERE, "..", "..", "library", "voices",
                          "cal_found_you_ad.mp3"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    cv = np.frombuffer(raw, np.float32).copy()
    nz = np.where(np.abs(cv) > 0.01)[0]
    cv = cv[max(0, nz[0] - 400): nz[-1] + 1200]
    print("found-you length", round(len(cv) / SR, 2))
    audio = build_audio2(v, cv)
    wav = out + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((audio * 32767).astype(np.int16).tobytes())
    step = 2 if PREVIEW else 1
    fps = FPS // step
    scale = 1 if PREVIEW else UP
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W * scale}x{H * scale}", "-r", str(fps), "-i", "-", "-i", wav,
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                            stdin=subprocess.PIPE)
    n = int(round(DUR * FPS))
    for k in range(0, n, step):
        a = frame_at(k / FPS).clip(0, 255).astype(np.uint8)
        if scale > 1:
            a = np.repeat(np.repeat(a, scale, 0), scale, 1)
        proc.stdin.write(a.tobytes())
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print(out, DUR, "s")


if __name__ == "__main__":
    main()
