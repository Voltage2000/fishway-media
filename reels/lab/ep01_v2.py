"""FISHWAY LAB EP01 (rebuild) - 'What if we made our own beads?'  ~18 s, 270x480 game pixels x4.

A small conversation, not a slideshow. Native pixel art on one grid; Cal and Brody are the master
sheet sprites, unchanged (Brody is only mirrored when he turns to face Cal). Nothing in the room
moves except the characters; they act with the sheet's own frames (idle / talk_a / talk_b / think /
nod / agree) and a 1 px breathing bob. Hard cuts only.

 S1 WIDE  0.0-4.0   The workbench at dusk. Brody is looking over at the pegboard. Cal: "What if we made
                    our own beads?"  Brody turns to Cal.
 S2 WIDE  4.0-8.2   Brody: "You actually know how to make them?"  Cal thinks... "Not yet."
                    Brody's deadpan beat.
 S3 TOP   8.2-12.2  Overhead: notebook of sketches (sizes, colours, '?'), an empty aluminium mould
                    half, three colourant bottles, a few reference beads from the tackle box.
                    Cal (off): "But I think we can figure it out."
 S4 WIDE  12.2-18.0 Back on the two of them: Brody nods along, Cal nods. Question to the viewer:
                    "If you fish soft beads, / what would you improve?"  Small FISHWAY wordmark.

python3 reels/lab/ep01_v2.py  ->  library/lab/ep01_v2/FISHWAY_LAB_EP01_FINAL.mp4 / _NO_MUSIC.mp4 / _COVER.jpg
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from pixelstudio import (CW, CH, UP, SR, CREAM, GOLD, Shot, sprite, render, finish, font, LOGO, load_voice,
                         speaking, subtitle, note)
from actlib import bob
import labkit as K

LIB = os.path.join(HERE, "..", "..", "library")
OUT = os.path.join(LIB, "lab", "ep01_v2")
os.makedirs(OUT, exist_ok=True)


# ================================================================== palette (restrained, warm interior / cool dusk outside)
P = dict(
    ceil=(26, 20, 20), beam=(38, 28, 24), wall=(62, 44, 34), wall_d=(50, 35, 28), wall_l=(76, 54, 40),
    peg=(96, 72, 52), peg_h=(66, 48, 36), frame=(34, 24, 20), sill=(88, 62, 44),
    sky0=(58, 62, 104), sky1=(132, 92, 116), sky2=(214, 132, 100), trees=(30, 32, 46), river=(56, 66, 102),
    glint=(196, 168, 170), bench=(140, 94, 58), bench_h=(182, 128, 80), bench_f=(84, 56, 36), bench_fd=(60, 40, 26),
    shade=(46, 66, 54), shade_h=(78, 104, 86), bulb=(255, 228, 160), alu=(168, 172, 178), alu_d=(110, 114, 122),
    tool=(36, 34, 36), paper=(228, 218, 196))


def px(d, x, y, c):
    d.point((x, y), fill=c)


# ================================================================== the workshop (side view, behind the bench)
BENCH_Y = 362                     # bench top surface; everything below is the bench front
FEET_Y = 396                      # characters' feet (hidden by the bench)


def build_room():
    img = Image.new("RGB", (CW, CH), P["wall"])
    d = ImageDraw.Draw(img)
    for x in range(0, CW, 18):                                            # vertical wall boards
        d.line([(x, 0), (x, BENCH_Y)], fill=P["wall_d"])
        d.line([(x + 1, 0), (x + 1, BENCH_Y)], fill=P["wall_l"])
        for y in range(30 + (x * 7) % 40, BENCH_Y, 70):                   # a few nail heads
            px(d, x + 9, y, P["wall_d"])
    d.rectangle([0, 0, CW, 54], fill=P["ceil"])                           # ceiling + a beam
    d.rectangle([0, 48, CW, 58], fill=P["beam"])
    d.line([(0, 58), (CW, 58)], fill=P["frame"])
    # window (left of centre): dusk river outside - still; three fixed glints on the water
    x0, y0, x1, y1 = 26, 128, 122, 214
    for y in range(y0, y1):
        u = (y - y0) / (y1 - y0)
        c = P["sky0"] if u < 0.35 else P["sky1"] if u < 0.58 else P["sky2"]
        d.line([(x0, y), (x1, y)], fill=c)
    rng = np.random.default_rng(6)
    tl = y0 + 54
    for x in range(x0, x1 + 1, 2):                                        # treeline: pines + round crowns
        h = int(rng.integers(4, 13)) if rng.random() < 0.6 else int(rng.integers(3, 6))
        d.line([(x, tl - h), (x, tl)], fill=P["trees"])
        d.line([(x + 1, tl - h + 2), (x + 1, tl)], fill=P["trees"])
    d.rectangle([x0, tl, x1, y1], fill=P["river"])
    for gx, gy, gl in [(52, tl + 8, 5), (66, tl + 14, 8), (40, tl + 20, 4)]:
        d.line([(gx, gy), (gx + gl, gy)], fill=P["glint"])
    d.rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], outline=P["frame"], width=3)
    d.line([((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1)], fill=P["frame"], width=2)
    d.line([(x0, y0 + 40), (x1, y0 + 40)], fill=P["frame"], width=2)
    d.rectangle([x0 - 6, y1 + 3, x1 + 6, y1 + 6], fill=P["sill"])
    # pegboard (right): pliers, line spools, a net
    bx0, by0, bx1, by1 = 150, 112, 252, 210
    d.rectangle([bx0, by0, bx1, by1], fill=P["peg"])
    for yy in range(by0 + 4, by1, 6):
        for xx in range(bx0 + 4, bx1, 6):
            px(d, xx, yy, P["peg_h"])
    d.rectangle([bx0, by0, bx1, by1], outline=P["frame"])
    for i, c in enumerate([(206, 200, 186), (124, 160, 124), (206, 120, 92)]):   # spools on pegs
        cx = 166 + i * 16
        d.rectangle([cx - 5, 122, cx + 5, 134], fill=(44, 44, 50))
        d.rectangle([cx - 4, 124, cx + 4, 132], fill=c)
        d.line([(cx - 4, 125), (cx + 4, 125)], fill=tuple(min(255, v + 26) for v in c))
    d.line([(222, 120), (222, 144)], fill=P["tool"], width=2)              # pliers
    d.line([(228, 120), (224, 144)], fill=P["tool"], width=2)
    d.ellipse([214, 144, 224, 154], outline=(170, 40, 40)); d.ellipse([222, 144, 232, 154], outline=(170, 40, 40))
    d.ellipse([160, 150, 176, 182], outline=(120, 112, 96))               # landing net hoop
    for k in range(3):
        d.line([(162 + k * 5, 152), (164 + k * 4, 180)], fill=(92, 86, 74))
    d.line([(168, 182), (168, 204)], fill=(70, 50, 36), width=2)
    for i in range(4):                                                    # hanging stick floats
        fx = 196 + i * 12
        d.line([(fx, 160), (fx, 190)], fill=(243, 233, 210), width=2)
        d.line([(fx, 160), (fx, 166)], fill=(236, 86, 58), width=2)
        d.line([(fx, 167), (fx, 168)], fill=(18, 16, 18), width=2)
    d.rectangle([14, 92, 134, 96], fill=P["sill"]); d.line([(14, 92), (134, 92)], fill=(120, 86, 60))   # shelf
    for i, c in enumerate([(236, 140, 170), (226, 128, 54), (186, 28, 44), (234, 226, 212)]):
        jx = 24 + i * 26
        d.rectangle([jx, 76, jx + 14, 91], fill=(150, 170, 180), outline=(196, 210, 216))
        d.rectangle([jx + 2, 82, jx + 12, 90], fill=c)
        d.rectangle([jx + 1, 73, jx + 13, 76], fill=(140, 110, 60))
    # hanging lamp over the bench (static, just a warm bulb + light on the boards under it)
    d.line([(138, 58), (138, 214)], fill=P["frame"])
    d.polygon([(131, 214), (145, 214), (157, 230), (119, 230)], fill=P["shade"])
    d.line([(132, 215), (121, 229)], fill=P["shade_h"])
    d.line([(119, 230), (157, 230)], fill=(210, 198, 170))
    d.rectangle([134, 231, 142, 234], fill=P["bulb"])
    a = np.asarray(img).astype(np.float32)                                # light pool: 3 hard steps, pixel style
    yy, xx = np.mgrid[0:CH, 0:CW]
    r = np.sqrt(((xx - 138) / 1.2) ** 2 + (yy - 330) ** 2)
    step = np.where(r < 70, 1.16, np.where(r < 110, 1.08, np.where(r < 150, 1.0, 0.9)))
    a *= step[..., None]
    a[yy < 58] = np.asarray(img)[yy < 58]
    win = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
    a[win] = np.asarray(img)[win]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


def build_bench():
    """Bench in front of the characters (drawn over them): top edge, props, front boards."""
    img = Image.new("RGBA", (CW, CH))
    d = ImageDraw.Draw(img)
    d.rectangle([0, BENCH_Y, CW, BENCH_Y + 7], fill=P["bench"])
    d.line([(0, BENCH_Y), (CW, BENCH_Y)], fill=P["bench_h"])
    d.line([(0, BENCH_Y + 8), (CW, BENCH_Y + 8)], fill=P["bench_fd"])
    d.rectangle([0, BENCH_Y + 9, CW, CH], fill=P["bench_f"])
    for x in range(0, CW, 34):                                            # front boards
        d.line([(x, BENCH_Y + 9), (x, CH)], fill=P["bench_fd"])
    for x in (40, 126, 212):                                              # drawers with pulls
        d.rectangle([x, BENCH_Y + 22, x + 46, BENCH_Y + 46], outline=P["bench_fd"])
        d.rectangle([x + 19, BENCH_Y + 32, x + 27, BENCH_Y + 34], fill=(150, 140, 120))
    # props on the bench top, at character scale (1 px ~ 1.2 cm)
    d.rectangle([112, BENCH_Y - 6, 128, BENCH_Y - 1], fill=P["alu"])      # aluminium mould, closed
    d.line([(112, BENCH_Y - 6), (128, BENCH_Y - 6)], fill=(214, 218, 222))
    d.line([(112, BENCH_Y - 3), (128, BENCH_Y - 3)], fill=P["alu_d"])
    for i, c in enumerate([(236, 120, 150), (226, 120, 50), (180, 30, 44)]):   # colourant bottles
        x = 134 + i * 5
        d.rectangle([x, BENCH_Y - 8, x + 3, BENCH_Y - 1], fill=(224, 220, 210))
        d.rectangle([x, BENCH_Y - 6, x + 3, BENCH_Y - 3], fill=c)
        d.point((x + 1, BENCH_Y - 9), fill=c); d.point((x + 2, BENCH_Y - 9), fill=c)
    d.rectangle([152, BENCH_Y - 2, 170, BENCH_Y - 1], fill=P["paper"])    # notebook, closed
    d.line([(152, BENCH_Y - 2), (170, BENCH_Y - 2)], fill=(60, 80, 120))
    d.rectangle([60, BENCH_Y - 5, 82, BENCH_Y - 1], fill=(44, 60, 66))    # tackle box
    d.line([(60, BENCH_Y - 5), (82, BENCH_Y - 5)], fill=(90, 116, 124))
    for i, c in enumerate([(236, 120, 150), (226, 120, 50), (234, 226, 212)]):
        d.point((64 + i * 5, BENCH_Y - 3), fill=c)
    return img


ROOM = build_room()
BENCH = build_bench()


# ================================================================== characters (master sprites, unchanged)
def pose(name, face_left=False):
    s = sprite(name)
    return s.transpose(Image.FLIP_LEFT_RIGHT) if face_left else s


def put(img, name, cx, t, face_left=False, breathe=0.0):
    s = pose(name, face_left)
    dy = bob(t + breathe, period=2.6, amp=1)
    img.alpha_composite(s, (int(cx - s.width / 2), FEET_Y - s.height - dy))


def talk(prefix, voice, t, rest):
    if speaking(voice, t):
        return f"{prefix}_talk_a" if int(t * 7) % 2 == 0 else f"{prefix}_talk_b"
    return rest


CAL_X, BRODY_X = 86, 192


def wide(cal, brody, brody_left, t):
    img = ROOM.copy()
    put(img, cal, CAL_X, t)
    put(img, brody, BRODY_X, t, brody_left, breathe=1.1)
    img.alpha_composite(BENCH)
    return img


# ================================================================== voices
def seg(v, a, b, fade=0.02):
    x = v[int(a * SR): int(b * SR)].astype(np.float32).copy()
    n = int(fade * SR)
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x


VC = load_voice(os.path.join(LIB, "voices", "cal_lab_ep01_beads.mp3"))
VB = load_voice(os.path.join(LIB, "voices", "brody_lab_ep01_know_how.mp3"))
_c0 = int(np.argmax(np.abs(VC) > 0.01)) / SR                              # load_voice trims the lead-in
V = {"beads": seg(VC, 0.0, 1.70 - 0.16 + _c0 + 0.1),
     "notyet": seg(VC, 2.75 - 0.16 + _c0 - 0.05, 3.42 - 0.16 + _c0 + 0.08),
     "figure": seg(VC, 4.10 - 0.16 + _c0 - 0.05, len(VC) / SR),
     "know": VB}
AT = {"beads": 0.45, "know": 4.25, "notyet": 6.85, "figure": 8.65}       # in reel seconds
S2, S3, S4 = 4.0, 8.2, 12.2


# ================================================================== shots
def s1(t, p):                                                            # 0.0-4.0
    T = t
    cal = talk("cal", V["beads"], T - AT["beads"], "cal_idle")
    turned = T > 2.55                                                    # Brody turns to Cal after the line
    img = wide(cal, "brody_idle", turned, T)
    if T > AT["beads"] - 0.05:
        subtitle(img, "What if we made", 64, 16)
        subtitle(img, "our own beads?", 87, 16)
    return img


def s2(t, p):                                                            # 4.0-8.2
    T = S2 + t
    brody = talk("brody", V["know"], T - AT["know"], "brody_idle")
    if T > 6.95:
        brody = "brody_think"                                            # the deadpan beat
    if T < 6.35:
        cal = "cal_idle"
    elif T < AT["notyet"]:
        cal = "cal_think"                                                # Cal pauses
    else:
        cal = talk("cal", V["notyet"], T - AT["notyet"], "cal_idle")
    img = wide(cal, brody, True, T)
    if AT["know"] - 0.05 < T < 6.5:
        subtitle(img, "You actually know how", 64, 15)
        subtitle(img, "to make them?", 86, 15)
    elif T >= AT["notyet"] - 0.05:
        subtitle(img, "Not yet.", 74, 16)
    return img


def build_top():
    """Overhead workbench: planks, open notebook of sketches, an empty mould half, colourant bottles
    seen from above, a few reference beads (shop-bought, unbranded) and a pencil."""
    img = K.wood(CW, CH, seed=14, base=(132, 88, 54), dark=(86, 56, 34), plank=40)
    d = ImageDraw.Draw(img)
    # notebook (two pages), rings in the middle
    nx0, ny0, nx1, ny1 = 36, 150, 236, 268
    d.rectangle([nx0 + 3, ny0 + 3, nx1 + 3, ny1 + 3], fill=(70, 44, 28))  # shadow
    d.rectangle([nx0, ny0, nx1, ny1], fill=P["paper"])
    d.line([((nx0 + nx1) // 2, ny0), ((nx0 + nx1) // 2, ny1)], fill=(180, 170, 150))
    for y in range(ny0 + 10, ny1 - 4, 9):
        d.line([(nx0 + 6, y), ((nx0 + nx1) // 2 - 6, y)], fill=(196, 206, 220))
        d.line([((nx0 + nx1) // 2 + 6, y), (nx1 - 6, y)], fill=(196, 206, 220))
    pen = (92, 92, 100)
    f = font(8)
    d.fontmode = "1"
    for i, (r, lab) in enumerate([(4, "8mm"), (5, "10"), (6, "12")]):     # left page: bead sizes sketched
        cx = nx0 + 20 + i * 26
        d.ellipse([cx - r, ny0 + 24 - r, cx + r, ny0 + 24 + r], outline=pen)
        d.text((cx - 7, ny0 + 34), lab, font=f, fill=pen)
    d.text((nx0 + 8, ny0 + 56), "soft? firm?", font=f, fill=pen)
    d.text((nx0 + 8, ny0 + 74), "colours:", font=f, fill=pen)
    for i, c in enumerate([(236, 140, 170), (250, 70, 140), (226, 128, 54), (186, 28, 44), (234, 226, 212)]):
        d.rectangle([nx0 + 10 + i * 12, ny0 + 88, nx0 + 17 + i * 12, ny0 + 95], fill=c, outline=pen)
    d.text((nx0 + (nx1 - nx0) // 2 + 10, ny0 + 14), "mould?", font=f, fill=pen)
    d.rectangle([nx0 + 112, ny0 + 28, nx0 + 160, ny0 + 52], outline=pen)   # right page: mould sketch
    for k in range(3):
        d.ellipse([nx0 + 118 + k * 14, ny0 + 36, nx0 + 126 + k * 14, ny0 + 44], outline=pen)
    d.text((nx0 + 112, ny0 + 64), "injector", font=f, fill=pen)
    d.text((nx0 + 112, ny0 + 80), "???", font=f, fill=(170, 60, 50))
    # a coffee mug and a spool of line at the edges of the bench
    d.ellipse([214 + 3, 118 + 3, 244 + 3, 148 + 3], fill=(70, 44, 28))
    d.ellipse([214, 118, 244, 148], fill=(214, 206, 192), outline=(150, 140, 126))
    d.ellipse([219, 123, 239, 143], fill=(70, 42, 26))
    d.rectangle([243, 128, 252, 136], fill=(214, 206, 192), outline=(150, 140, 126))
    d.ellipse([28 + 2, 116 + 2, 56 + 2, 144 + 2], fill=(70, 44, 28))
    d.ellipse([28, 116, 56, 144], fill=(48, 48, 54))
    d.ellipse([32, 120, 52, 140], fill=(206, 200, 186))
    d.ellipse([39, 127, 45, 133], fill=(48, 48, 54))
    # pencil across the page
    d.line([(nx0 + 150, ny1 + 10), (nx1 + 20, ny0 + 120)], fill=(226, 170, 60), width=3)
    d.line([(nx0 + 148, ny1 + 12), (nx0 + 152, ny1 + 8)], fill=(60, 50, 44), width=2)
    # empty mould half, face up (lower left) - nothing has been poured
    m = K.mould_half(4, 3, 16)
    d.rectangle([18 + 4, 296 + 4, 18 + m.width + 4, 296 + m.height + 4], fill=(70, 44, 28))
    img.alpha_composite(m, (18, 296))
    # colourant bottles lying on the bench (lower right)
    for i, c in enumerate(["bubblegum", "natural_orange", "cherry_red"]):
        b = K.dye_bottle(c, 34).rotate(90, expand=True)
        x, y = 150 + (i % 2) * 6, 300 + i * 18
        d.rectangle([x + 2, y + 3, x + b.width + 2, y + b.height + 2], fill=(70, 44, 28))
        img.alpha_composite(b, (x, y))
    # reference beads (shop-bought, from the tackle box) in its lid
    d.rectangle([150, 372, 252, 420], fill=(44, 60, 66), outline=(24, 32, 36))
    d.line([(151, 373), (251, 373)], fill=(90, 116, 124))
    for (x, y, k) in [(166, 390, "natural_orange"), (186, 396, "bubblegum"), (206, 388, "cherry_red"),
                      (226, 398, "milky_white"), (240, 386, "fluoro_pink")]:
        K.bead_on_wood(img, x, y, 13, k, hole=True)
    return img


TOP = build_top()


def s3(t, p):                                                            # 7.8-12.0
    T = S3 + t
    img = TOP.copy()
    if T > AT["figure"] - 0.05:
        subtitle(img, "But I think we can", 64, 15)
        subtitle(img, "figure it out.", 86, 15)
    return img


LOGO_RGB = Image.open(LOGO).convert("RGB")
_la = np.asarray(LOGO_RGB).astype(np.float32)
_bg = np.array(LOGO_RGB.getpixel((8, 8)), np.float32)
_alpha = np.clip((np.sqrt(((_la - _bg) ** 2).sum(-1)) - 14) / 26, 0, 1)   # official artwork, background keyed only
_LOGO = Image.fromarray(np.dstack([_la, _alpha * 255]).astype(np.uint8))
_LOGO = _LOGO.crop(_LOGO.getbbox())
LOGO_W = 220
LOGO_S = _LOGO.resize((LOGO_W, int(_LOGO.height * LOGO_W / _LOGO.width)), Image.LANCZOS)


def s4(t, p):                                                            # 12.0-18.0
    T = S4 + t
    brody = "brody_agree" if 0.3 < t < 2.4 else "brody_idle"
    cal = "cal_nod" if 0.6 < t < 1.6 else "cal_idle"
    img = wide(cal, brody, t < 2.4, T)                                    # then both look out to us
    if t > 1.0:
        subtitle(img, "If you fish soft beads,", 64, 15)
        subtitle(img, "what would you improve?", 86, 15)
    full = finish(img)
    if t > 3.6:
        full.paste(LOGO_S, ((CW * UP - LOGO_W) // 2, (BENCH_Y + 16) * UP), LOGO_S)
    return full


DUR = 18.0
SHOTS = [Shot(S2, s1, "s1"), Shot(S3 - S2, s2, "s2"), Shot(S4 - S3, s3, "s3"), Shot(DUR - S4, s4, "s4")]
DUR = 18.0
N = int(SR * DUR)


# ================================================================== audio
def place(buf, clip, at):
    i = int(at * SR)
    j = min(len(buf), i + len(clip))
    if 0 <= i < len(buf):
        buf[i:j] += clip[: j - i]


def dialogue():
    v = np.zeros(N, np.float32)
    for k, at in AT.items():
        place(v, V[k], at)
    return v


def ambience():
    """Quiet room: low room tone, the river faintly through the window, one notebook page at the cut."""
    rng = np.random.default_rng(4)
    room = np.convolve(rng.standard_normal(N), np.ones(160) / 160, "same").astype(np.float32) * 0.06
    river = np.convolve(rng.standard_normal(N), np.ones(30) / 30, "same").astype(np.float32) * 0.012
    a = room + river
    L = int(0.25 * SR)
    page = rng.standard_normal(L) * np.exp(-np.linspace(0, 6, L)) * np.linspace(0.2, 1, L) ** 0.5
    page = np.convolve(page, np.ones(6) / 6, "same").astype(np.float32) * 0.05
    place(a, page, S3 + 0.02)
    return a


def music():
    """Restrained retro bed: soft triangle bass + a muted pulse arpeggio, slow (72 bpm), low in the
    mix. Fmaj7 - Em7 - Dm7 - Cmaj7; no build, no swell."""
    tt = np.arange(N) / SR
    out = np.zeros(N, np.float32)
    beat = 60 / 72
    chords = [[41, 57, 60, 64], [40, 55, 59, 62], [38, 53, 57, 60], [36, 52, 55, 59]]
    for bar in range(int(DUR / (beat * 4)) + 1):
        ch = chords[bar % 4]
        t0 = bar * beat * 4
        f = note(ch[0])                                                  # triangle bass, two notes a bar
        for k in (0, 2):
            s = t0 + k * beat
            L = int(beat * 1.8 * SR)
            x = np.arange(L) / SR
            tri = 2 * np.abs(2 * ((f * x) % 1) - 1) - 1
            env = np.minimum(1, x / 0.01) * np.exp(-x * 1.2)
            place(out, (tri * env * 0.10).astype(np.float32), s)
        for k in range(8):                                               # pulse arpeggio, 12.5% duty, eighths
            s = t0 + k * beat / 2
            m = ch[1 + (k % 3)] + 12
            L = int(beat * 0.45 * SR)
            x = np.arange(L) / SR
            pul = np.where(((note(m) * x) % 1) < 0.125, 1.0, -0.14)
            env = np.minimum(1, x / 0.004) * np.exp(-x * 7)
            place(out, (pul * env * 0.028).astype(np.float32), s)
    k = np.exp(-np.arange(int(0.0012 * SR)) / (0.0004 * SR))             # soften the edges (one-pole-ish)
    out = np.convolve(out, k / k.sum(), "same").astype(np.float32)
    fade = np.clip((DUR - tt) / 1.2, 0, 1) * np.clip(tt / 0.6, 0, 1)
    return out * fade.astype(np.float32)


def duck(x, voice, depth=0.5):
    env = np.convolve(np.abs(voice), np.ones(int(0.2 * SR)) / (0.2 * SR), "same")
    return x * (1 - depth * np.clip(env / (env.max() * 0.2 + 1e-9), 0, 1)).astype(np.float32)


def write_wav(path, x):
    x = np.asarray(x, np.float32)
    x = x / max(1e-6, np.abs(x).max()) * 0.8
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def mux(video, wav, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-af", "loudnorm=I=-15:TP=-2:LRA=9,alimiter=limit=0.89:level=disabled",
                    "-shortest", "-movflags", "+faststart", out], check=True)


if __name__ == "__main__":
    vo, amb, mus = dialogue(), ambience(), music()
    base = os.path.join(OUT, "_video.mp4")
    render(SHOTS, base, amb)
    full = vo / np.abs(vo).max() * 0.85 + amb * 1.0 + duck(mus, vo) * 0.35
    clean = vo / np.abs(vo).max() * 0.85 + amb * 1.0
    for name, track in [("FINAL", full), ("NO_MUSIC", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        write_wav(wav, track)
        mux(base, wav, os.path.join(OUT, f"FISHWAY_LAB_EP01_{name}.mp4"))
        os.remove(wav)
    os.remove(base)
    finish(s1(1.2, 0.3)).save(os.path.join(OUT, "FISHWAY_LAB_EP01_COVER.jpg"), quality=94)
    print("done", DUR)
