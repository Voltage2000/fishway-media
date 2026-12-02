"""FISHWAY LAB EP01 V4 - two targeted corrections on V3; everything else is V3 unchanged
(backgrounds, script, voices, audio, timing, acting, cuts).

1. Brody's net: the master cuts of brody_idle / talk_a / agree slice the net off at the sheet
   cell edge and each frame carries it in a different spot, so it jumped and clipped when his
   frames changed. tools/netfix.py builds derived frames (masters untouched) with ONE complete net
   hung behind his backpack in the same place in every frame.
2. The journal: all earlier pencil text removed (the plate's pages are blank again) and rewritten
   in a hand-built pixel handwriting (tools/handwriting.py) that sits ON the ruled lines and
   follows each page's slant:
     left  - BEAD SIZES / three bead sketches labelled 6 mm / 8 mm / 10 mm / Softness / Colours
     right - PROTOTYPE 01 / (mould sketch) / Mould / Plastisol / Injector

python3 reels/lab/ep01_v4.py -> library/lab/ep01_v4/FISHWAY_LAB_EP01_V4_FINAL.mp4 / _NO_MUSIC.mp4 / _COVER.jpg
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep01_v3 as V3
import ep01_v2 as B
from pixelstudio import CW, CH, Shot, render, finish
from actlib import bob
from netfix import brody as brody_frame
from handwriting import write, sketch_circle, sketch_rect

OUT = os.path.join(B.LIB, "lab", "ep01_v4")
os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------------ 1. Brody with a consistent net
def sprite_at(name, face_left):
    """Returns (image, left offset of the original sprite inside it)."""
    if name.startswith("brody"):
        im, pad = brody_frame(name)
    else:
        im, pad = B.sprite(name), 0
    if face_left:
        return im.transpose(Image.FLIP_LEFT_RIGHT), im.width - pad - B.sprite(name).width
    return im, pad


def room(pl, n, x0, cal, brody, brody_left, t, cal_x=94, brody_x=190):
    img = pl.copy()
    edge = V3.EDGE[n]
    for who, name, cx, left, ph in [("cal", cal, cal_x + x0, False, 0.0), ("brody", brody, brody_x + x0, brody_left, 1.1)]:
        s, off = sprite_at(name, left)
        w0 = B.sprite(name).width                                       # centre on the ORIGINAL sprite, as in V3
        x = int(cx - w0 / 2) - off
        y = edge - V3.BELT[who] - bob(t + ph, period=2.6, amp=1)
        V3.wall_shadow(img, s, x, y)
        img.alpha_composite(s, (x, y))
        V3.contact(img, x + off, w0, edge)
    img.alpha_composite(V3.FG[n])
    return img.crop((x0, 0, x0 + CW, CH))


V3.room = room


# ------------------------------------------------------------------ 2. the journal
# ruled lines measured on the 360x480 plate: (x, y) where line 0 starts, slope, spacing, and how far
# each lower line starts further left (the page edge / spine run at an angle)
LEFT = dict(x0=36, y0=269, slope=0.20, gap=12, drift=-3.6)
RIGHT = dict(x0=118, y0=286, slope=0.157, gap=12, drift=-3.4)
PEN = (78, 70, 82)


def journal(img):
    d = ImageDraw.Draw(img)
    L, R = LEFT, RIGHT
    write(d, "BEAD SIZES", L, 0, 0, PEN)
    for i, (r, lab) in enumerate([(2, "6 mm"), (3, "8 mm"), (4, "10 mm")]):   # a bead sketch per size, labelled
        sketch_circle(d, L, 1 + i, 7 - r, r, PEN)
        write(d, lab, L, 1 + i, 16, PEN)
    write(d, "Softness", L, 4, 0, PEN)
    write(d, "Colours", L, 5, 0, PEN)
    write(d, "PROTOTYPE 01", R, 0, 0, PEN)
    sketch_rect(d, R, 1, 2, 38, 9, PEN, holes=3)                         # mould sketch
    write(d, "Mould", R, 2, 0, PEN)
    write(d, "Plastisol", R, 3, 0, PEN)
    write(d, "Injector", R, 4, 0, PEN)
    return img


P3, _ = V3.plate("03_overhead_props", V3.X3)                             # clean plate: no earlier text
V3.P3 = journal(P3)
V3.P3.save(os.path.join(OUT, "plate_03_journal.png"))

SHOTS = [Shot(B.S2, V3.s1, "s1"), Shot(B.S3 - B.S2, V3.s2, "s2"), Shot(B.S4 - B.S3, V3.s3, "s3"),
         Shot(B.DUR - B.S4, V3.s4, "s4")]

if __name__ == "__main__":
    vo, amb, mus = B.dialogue(), B.ambience(), B.music()
    base = os.path.join(OUT, "_video.mp4")
    render(SHOTS, base, amb)
    full = vo / np.abs(vo).max() * 0.85 + amb * 1.0 + B.duck(mus, vo) * 0.35
    clean = vo / np.abs(vo).max() * 0.85 + amb * 1.0
    for name, track in [("FINAL", full), ("NO_MUSIC", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        B.write_wav(wav, track)
        B.mux(base, wav, os.path.join(OUT, f"FISHWAY_LAB_EP01_V4_{name}.mp4"))
        os.remove(wav)
    os.remove(base)
    finish(V3.s1(1.2, 0.3)).save(os.path.join(OUT, "FISHWAY_LAB_EP01_V4_COVER.jpg"), quality=94)
    print("done", B.DUR)
