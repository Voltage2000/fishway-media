"""FISHWAY LAB EP01 V3 - the same scene as ep01_v2 (script, voices, timing unchanged), staged in the
owner's V3 workshop artwork.

Characters: the original master sprites, untouched (no scaling, no recolouring; Brody is mirrored
only when he turns to Cal). They stand BEHIND the bench: every plate has a hand-placed foreground
mask (the bench top and front, plus anything that rises above it), so the bench genuinely covers
them, and each gets a soft shadow on the wall behind him and a contact shadow along the bench edge.

Backgrounds: library/lab/ep01_v3/plates_source (owner art, 541x722 concept panels) brought onto the
game grid ONCE: 360x480 with a fixed 56-colour palette (no dither), then cropped to 270x480. The
invented banner graphic is painted out and the official FISHWAY logo placed on the banner. Nothing
in the backgrounds moves (window water is static). Hard cuts only.

 S1 0.0-4.0   plate 01 (window, banner)   Cal: "What if we made our own beads?"  Brody turns to Cal.
 S2 4.0-8.2   plate 02 (pegboard)         Brody: "You actually know how to make them?"  Cal thinks... "Not yet."
 S3 8.2-12.2  plate 03 (overhead)         notebook sketches, mould, colourants, reference beads.
                                          Cal: "But I think we can figure it out."
 S4 12.2-18.0 plate 04 (alternate angle)  Brody nods, Cal nods, both look to us.
                                          "If you fish soft beads, what would you improve?"  + FISHWAY wordmark.

python3 reels/lab/ep01_v3.py -> library/lab/ep01_v3/FISHWAY_LAB_EP01_V3_FINAL.mp4 / _NO_MUSIC.mp4 / _COVER.jpg
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep01_v2 as B                                    # script, voices, timings, audio - unchanged
from pixelstudio import CW, CH, UP, Shot, render, finish, font, subtitle
from actlib import bob

LIB = B.LIB
OUT = os.path.join(LIB, "lab", "ep01_v3")
SRC = os.path.join(OUT, "plates_source")
os.makedirs(os.path.join(OUT, "plates_game"), exist_ok=True)


# ================================================================== plates -> game grid
def plate(name, x0):
    im = Image.open(os.path.join(SRC, name + ".png")).convert("RGB").resize((360, 480), Image.LANCZOS)
    im = im.quantize(56, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGBA")
    return im, x0


def official_logo(width):
    """Official FISHWAY logo (background keyed only), reduced onto the game grid."""
    rgb = Image.open(B.LOGO).convert("RGB")
    a = np.asarray(rgb).astype(np.float32)
    bg = np.array(rgb.getpixel((8, 8)), np.float32)
    al = np.clip((np.sqrt(((a - bg) ** 2).sum(-1)) - 14) / 26, 0, 1)
    lg = Image.fromarray(np.dstack([a, al * 255]).astype(np.uint8))
    lg = lg.crop(lg.getbbox())
    lg = lg.resize((width, int(lg.height * width / lg.width)), Image.LANCZOS)
    arr = np.array(lg)
    arr[..., 3] = np.where(arr[..., 3] > 110, 255, 0)                   # hard pixel edges
    return Image.fromarray(arr)


def replace_banner(img, clear, centre):
    """Paint out the invented banner artwork with the banner's own cloth colour (sampled), then
    hang the official logo on it."""
    a = np.array(img)
    x0, y0, x1, y1 = clear
    cloth = np.median(a[y0 - 4:y0, x0:x1, :3].reshape(-1, 3), axis=0).astype(np.uint8)
    a[y0:y1, x0:x1, :3] = cloth
    img = Image.fromarray(a)
    lg = official_logo(x1 - x0 - 8)
    img.alpha_composite(lg, (int(centre[0] - lg.width / 2), int(centre[1] - lg.height / 2)))
    return img


def notebook_sketches(img):
    """Pencil notes on the blank notebook in the overhead plate: bead sizes, soft or firm, a mould
    idea, colours, and a lot of question marks (nothing is made yet)."""
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    pen, red = (104, 92, 92), (168, 58, 50)
    f = font(8)
    for i, (r, lab) in enumerate([(3, "8"), (4, "10"), (5, "12")]):
        cx = 26 + i * 22
        d.ellipse([cx - r, 292 - r, cx + r, 292 + r], outline=pen)
        d.text((cx - 4, 300), lab, font=f, fill=pen)
    d.text((18, 318), "mm?", font=f, fill=pen)
    d.text((18, 334), "soft? firm?", font=f, fill=pen)
    d.text((18, 350), "colours", font=f, fill=pen)
    d.rectangle([116, 296, 162, 316], outline=pen)
    for k in range(3):
        d.ellipse([121 + k * 13, 302, 129 + k * 13, 310], outline=pen)
    d.text((114, 324), "mould?", font=f, fill=pen)
    d.text((114, 342), "injector", font=f, fill=pen)
    d.text((114, 358), "???", font=f, fill=red)
    return img


P1, X1 = plate("01_workshop_wide", 44)
P1 = replace_banner(P1, (56, 90, 154, 160), (105, 124))
P2, X2 = plate("02_workshop_dialogue", 46)
P3, X3 = plate("03_overhead_props", 8)
P3 = notebook_sketches(P3)
P4, X4 = plate("04_workshop_alternate", 22)
P4 = replace_banner(P4, (36, 106, 116, 171), (76, 138))
for n, im in [("01", P1), ("02", P2), ("03", P3), ("04", P4)]:
    im.save(os.path.join(OUT, "plates_game", f"plate_{n}.png"))


# ================================================================== foreground masks (bench in front of the characters)
def bench_mask(im, edge_y, extra=()):
    """Rows from the bench's back edge down are foreground. `extra` = (x0, y0, x1, y1) boxes of
    things that rise above the bench (a vice, a mug on the bench...)."""
    m = np.zeros((im.height, im.width), bool)
    m[edge_y:] = True
    for x0, y0, x1, y1 in extra:
        m[y0:y1, x0:x1] = True
    a = np.array(im)
    a[..., 3] = np.where(m, 255, 0)
    return Image.fromarray(a)


# back edge of each bench (game rows on the 360x480 plate), measured from the art
EDGE = {1: 297, 2: 352, 4: 305}
FG = {1: bench_mask(P1, EDGE[1]), 2: bench_mask(P2, EDGE[2]), 4: bench_mask(P4, EDGE[4])}
BELT = {"cal": 104, "brody": 106}                     # sprite row the bench edge meets (just under the hip pack)


# ================================================================== characters in the room
def sprite_at(name, face_left):
    s = B.sprite(name)
    return s.transpose(Image.FLIP_LEFT_RIGHT) if face_left else s


def wall_shadow(img, s, x, y, dx=5, dy=4, alpha=70):
    """The lamp is above and in front: each character throws a soft shadow onto the wall behind."""
    a = np.array(s)[..., 3] > 0
    sh = Image.new("RGBA", s.size, (16, 8, 6, 0))
    sa = np.array(sh)
    sa[a, 3] = alpha
    sh = Image.fromarray(sa).filter(ImageFilter.BoxBlur(2))
    img.alpha_composite(sh, (x + dx, y + dy))


def contact(img, x, w, edge):
    """Darkening where a body meets the back of the bench (it reads as touching, not floating)."""
    ov = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(ov)
    d.rectangle([x + 4, edge - 3, x + w - 4, edge - 1], fill=(10, 6, 4, 70))
    d.rectangle([x + 2, edge, x + w - 2, edge + 2], fill=(10, 6, 4, 90))
    img.alpha_composite(ov)


def room(pl, n, x0, cal, brody, brody_left, t, cal_x=94, brody_x=190):
    img = pl.copy()
    edge = EDGE[n]
    for who, name, cx, left, ph in [("cal", cal, cal_x + x0, False, 0.0), ("brody", brody, brody_x + x0, brody_left, 1.1)]:
        s = sprite_at(name, left)
        x = int(cx - s.width / 2)
        y = edge - BELT[who] - bob(t + ph, period=2.6, amp=1)
        wall_shadow(img, s, x, y)
        img.alpha_composite(s, (x, y))
        contact(img, x, s.width, edge)
    img.alpha_composite(FG[n])                                         # the bench in front of them
    return img.crop((x0, 0, x0 + CW, CH))


# ================================================================== shots (same acting + timings as ep01_v2)
V, AT, talk = B.V, B.AT, B.talk
S2, S3, S4, DUR = B.S2, B.S3, B.S4, B.DUR


def s1(t, p):
    cal = talk("cal", V["beads"], t - AT["beads"], "cal_idle")
    img = room(P1, 1, X1, cal, "brody_idle", t > 2.55, t)
    if t > AT["beads"] - 0.05:
        subtitle(img, "What if we made", 64, 16)
        subtitle(img, "our own beads?", 87, 16)
    return img


def s2(t, p):
    T = S2 + t
    brody = talk("brody", V["know"], T - AT["know"], "brody_idle")
    if T > 6.95:
        brody = "brody_think"
    if T < 6.35:
        cal = "cal_idle"
    elif T < AT["notyet"]:
        cal = "cal_think"
    else:
        cal = talk("cal", V["notyet"], T - AT["notyet"], "cal_idle")
    img = room(P2, 2, X2, cal, brody, True, T)
    if AT["know"] - 0.05 < T < 6.5:
        subtitle(img, "You actually know how", 64, 15)
        subtitle(img, "to make them?", 86, 15)
    elif T >= AT["notyet"] - 0.05:
        subtitle(img, "Not yet.", 74, 16)
    return img


def s3(t, p):
    T = S3 + t
    img = P3.crop((X3, 0, X3 + CW, CH))
    if T > AT["figure"] - 0.05:
        subtitle(img, "But I think we can", 64, 15)
        subtitle(img, "figure it out.", 86, 15)
    return img


WORDMARK = official_logo(220)                          # full-res end mark, same as ep01_v2


def s4(t, p):
    T = S4 + t
    brody = "brody_agree" if 0.3 < t < 2.4 else "brody_idle"
    cal = "cal_nod" if 0.6 < t < 1.6 else "cal_idle"
    img = room(P4, 4, X4, cal, brody, t < 2.4, T, cal_x=100, brody_x=196)
    if t > 1.0:
        subtitle(img, "If you fish soft beads,", 64, 15)
        subtitle(img, "what would you improve?", 86, 15)
    full = finish(img)
    if t > 3.6:
        full.paste(B.LOGO_S, ((CW * UP - B.LOGO_W) // 2, 400 * UP), B.LOGO_S)
    return full


SHOTS = [Shot(S2, s1, "s1"), Shot(S3 - S2, s2, "s2"), Shot(S4 - S3, s3, "s3"), Shot(DUR - S4, s4, "s4")]

if __name__ == "__main__":
    vo, amb, mus = B.dialogue(), B.ambience(), B.music()
    base = os.path.join(OUT, "_video.mp4")
    render(SHOTS, base, amb)
    full = vo / np.abs(vo).max() * 0.85 + amb * 1.0 + B.duck(mus, vo) * 0.35
    clean = vo / np.abs(vo).max() * 0.85 + amb * 1.0
    for name, track in [("FINAL", full), ("NO_MUSIC", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        B.write_wav(wav, track)
        B.mux(base, wav, os.path.join(OUT, f"FISHWAY_LAB_EP01_V3_{name}.mp4"))
        os.remove(wav)
    os.remove(base)
    finish(s1(1.2, 0.3)).save(os.path.join(OUT, "FISHWAY_LAB_EP01_V3_COVER.jpg"), quality=94)
    print("done", DUR)
