"""FW-CREW 'Join the First Crew' v2 - cinematic outdoor-brand reel (18 s). No comedy characters.

Visual language (After Dark EP02/EP03): restrained graded palette, deep layered environments, text
set directly into negative space (no plates), slow intentional camera, stillness.
Anglers appear only as anonymous backlit silhouettes cut from the master-sheet poses (half size =
distance; silhouettes are flat shapes on the canvas grid, so pixel density stays consistent).

 S1 0.0-3.0   Dawn, fog on a wide river. A lone angler wading far out, casting into the light.
              ONTARIO ANGLERS. / WE'RE LOOKING FOR YOU.
 S2 3.0-5.4   Insert: a FISHWAY-style balsa stick float riding the current, line rising out of frame.
 S3 5.4-8.0   Golden morning: two anglers on a gravel bar, one rigging, one casting.
              Narration 1: "We're building fishing gear, and we want real anglers to help shape it."
 S4 8.0-12.0  Dusk: an angler standing in the river, sun on the water, birds over the treeline.
              REAL ANGLERS. / REAL FEEDBACK.  Narration 2: "You don't need thousands of followers..."
 S5 12.0-18.0 End card: blue hour on the river, official logo over the sky and reflected in the water.
              JOIN THE FIRST CREW. / FOLLOW @FISHWAYGEAR / COMMENT "CREW" / WE'LL BE IN TOUCH.
"""
import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from pixelstudio import (CW, CH, UP, SR, CREAM, GOLD, Cam, Shot, frame_from_world, render, finish, font, LOGO,
                         place, river_bed, bird, pluck, note, load_voice, tint, sprite)
from envlib import RiverWorld, birds, ring, sway
from actlib import pose, hand, cast, flight_pos, plop, whoosh

PREVIEW = "--preview" in sys.argv
LIB = os.path.join(HERE, "..", "library")
NARR = load_voice(os.path.join(LIB, "voices", "narrator_first_crew_v2.mp3"))


# ------------------------------------------------------------------ grading + type
def grade(img, sat=0.55, shadow=(10, 16, 30), light=(255, 214, 172), amt=0.35, levels=14):
    """Cinematic grade: desaturate, split-tone (cool shadows / warm highlights), posterize to a
    restrained palette (the finishing pass adds the ordered-dither grain)."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    a = lum + (a - lum) * sat
    k = lum / 255.0
    tone = np.array(shadow, np.float32) * (1 - k) + np.array(light, np.float32) * k
    a = a * (1 - amt) + tone * amt * (0.35 + 0.65 * k)
    step = 255.0 / levels
    a = np.round(a / step) * step
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


def text(img, txt, y, size, col=CREAM, k=1.0, spacing=0):
    """Type set into the scene: crisp (non-antialiased) pixel glyphs, soft drop shadow, no plate.
    k 0..1 reveals it (fade + 4 px rise). Auto-fits the safe width."""
    if k <= 0:
        return
    layer = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(layer)
    d.fontmode = "1"
    while True:
        f = font(size)
        w = d.textlength(txt, font=f)
        if w <= CW - 36 or size <= 10:
            break
        size -= 1
    x0, yy = (CW - w) / 2, y + int((1 - k) * 4)
    for dx, dy, c in [(1, 2, (4, 6, 12, 150)), (1, 1, (4, 6, 12, 230)), (0, 0, col + (255,))]:
        d.text((x0 + dx, yy + dy), txt, font=f, fill=c)
    a = np.array(layer)
    a[..., 3] = (a[..., 3] * min(1.0, k)).astype(np.uint8)
    img.alpha_composite(Image.fromarray(a))


def rule(img, y, w, col=GOLD, k=1.0):
    if k > 0:
        ImageDraw.Draw(img, "RGBA").line([(CW - w * k) / 2, y, (CW + w * k) / 2, y], fill=col + (int(220 * k),))


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ silhouettes (anonymous anglers)
@lru_cache(None)
def silhouette(name, half=True, col=(12, 14, 24), rim=(255, 190, 130), sun_left=False, face_left=False):
    a = np.array(pose(name))[..., 3] > 0
    if half:
        h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        a = a[:h, :w].reshape(h // 2, 2, w // 2, 2).max(axis=(1, 3))
    if face_left:
        a = a[:, ::-1]
    out = np.zeros(a.shape + (4,), np.uint8)
    out[a] = col + (255,)
    edge = a & ~np.roll(a, 1 if sun_left else -1, axis=1)
    out[edge, :3] = rim
    top = a & ~np.roll(a, 1, axis=0)
    out[top, :3] = (np.array(col) * 0.4 + np.array(rim) * 0.6).astype(np.uint8)
    return Image.fromarray(out)


def sil_hand(name, half=True, face_left=False):
    hx, hy = hand(name)
    if face_left:
        hx = pose(name).width - 1 - hx
    return (hx // 2, hy // 2) if half else (hx, hy)


def angler(img, name, x, feet, waterline=None, half=True, sun_left=False, face_left=False, t=0.0,
           col=(12, 14, 24), rim=(255, 190, 130), refl=True):
    """Backlit angler silhouette standing (or wading) with a broken reflection in the water."""
    s = silhouette(name, half, col, rim, sun_left, face_left)
    left, top = int(x - s.width / 2), int(feet - s.height)
    a = np.array(s)
    if waterline is not None:
        cut = int(waterline) - top
        if 0 < cut < a.shape[0]:
            a[cut:, 3] = 0                                               # legs below the surface
            if refl:                                                      # reflection: mirrored, rippled, faded
                r = a[:cut][::-1].copy()
                for row in range(r.shape[0]):
                    r[row] = np.roll(r[row], int(round(np.sin(t * 5 + row * 0.7) * (1 + row * 0.04))), axis=0)
                r[..., 3] = (r[..., 3] * np.linspace(0.45, 0.0, r.shape[0])[:, None]).astype(np.uint8)
                img.alpha_composite(Image.fromarray(r), (left, int(waterline)))
        d = ImageDraw.Draw(img, "RGBA")
        hw = s.width * 0.3
        for k in range(2):
            ph = (t * 0.9 + k / 2) % 1
            rr = hw + ph * 12
            d.arc([x - rr, waterline - 1 - ph, x + rr, waterline + 2 + ph], 0, 180, fill=rim + (int(150 * (1 - ph)),))
        d.line([x - hw, waterline, x + hw, waterline], fill=rim + (170,))
    img.alpha_composite(Image.fromarray(a), (left, top))
    hx, hy = sil_hand(name, half, face_left)
    return left + hx, top + hy


def rod(img, hand_xy, ang, L, sgn=1, col=(12, 14, 24), rim=(255, 196, 140), bend=0.0):
    d = ImageDraw.Draw(img, "RGBA")
    x, y = hand_xy
    a = np.radians(ang)
    pts = [(x - sgn * np.cos(a) * 5, y + np.sin(a) * 5), (x, y)]
    for k in range(1, 9):
        u = k / 8
        ak = a - np.radians(bend * 70 * u * u)
        x += sgn * np.cos(ak) * L / 8
        y -= np.sin(ak) * L / 8
        pts.append((x, y))
    d.line(pts, fill=col + (255,), width=1)
    d.line([(q[0], q[1] - 1) for q in pts[2:6]], fill=rim + (120,), width=1)   # light catching the blank
    return pts[-1]


def fly_line(img, a, b, sag=6, col=(255, 226, 190), alpha=150):
    (x0, y0), (x1, y1) = a, b
    mx, my = (x0 + x1) / 2, max(y0, y1) + sag
    pts = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1)
           for u in np.linspace(0, 1, 16)]
    ImageDraw.Draw(img, "RGBA").line(pts, fill=col + (alpha,), width=1)


def casting_angler(img, c, x, feet, waterline, tl, land, dur=1.3, power=0.9, half=True, face_left=False,
                   sun_left=False, t=0.0, rod_len=50, drift=-6, rim=(255, 190, 130)):
    """Silhouette angler running the shared cast cycle (actlib.cast) - pose keys + rod + line + float."""
    st = cast(c, max(0.0, tl), dur, power)
    name = st["pose"] if tl <= dur else ("cal_point" if c == "cal" else "brody_point")
    ang = st["ang"] if tl <= dur else 38
    hxy = angler(img, name, x, feet, waterline, half, sun_left, face_left, t, rim=rim)
    tip = rod(img, hxy, ang, rod_len, -1 if face_left else 1, bend=st["bend"], rim=rim)
    land_t = dur * 0.84
    if st["flight"] is None:
        fly_line(img, tip, (tip[0], tip[1] + 8), 0)
    elif tl < land_t:
        fly_line(img, tip, flight_pos(tip, land, st["flight"], 30), -3)
    else:
        age = tl - land_t
        fx = land[0] + drift * age
        fly_line(img, tip, (fx, land[1]), 8)
        ImageDraw.Draw(img).point((fx, land[1] - 1), fill=(240, 96, 70))
        ring(img, fx, land[1] + 1, age, 8, 1.2, rim)


# ------------------------------------------------------------------ foreground framing
def reeds(img, t, side="both", col=(6, 8, 14)):
    """Dark out-of-focus foreground: grass/bush clusters from the sheet, swaying, framing the shot."""
    g = tint(sprite("env_grass"), col, 1.0)
    b = tint(sprite("env_bush"), col, 1.0)
    spots = [(-22, b, 0.0), (20, g, 1.3), (56, g, 2.2)] if side in ("left", "both") else []
    if side in ("right", "both"):
        spots += [(CW - 60, g, 0.7), (CW - 26, b, 1.9)]
    for x, s, ph in spots:
        img.alpha_composite(sway(s, t, 2.0, 1.1, ph), (int(x), CH - s.height + 10))


def branch(img, t, col=(6, 8, 14)):
    """Overhanging conifer bough entering from the top-right corner (depth framing)."""
    tr = tint(sprite("env_tree"), col, 1.0)
    s = sway(tr, t, 1.5, 0.8).transpose(Image.FLIP_TOP_BOTTOM)
    img.alpha_composite(s, (CW - s.width + 34, -22))


# ------------------------------------------------------------------ worlds (environment library)
DAWN = RiverWorld(500, "dawn", seed=31, horizon=238, bank_y=472, water="glassy", far="cedars",
                  boulders=[(150, 300, 5)], weather="fog")
FLOAT_W = RiverWorld(300, "dawn", seed=12, horizon=96, bank_y=472, water="riffle", far="cedars")
BAR = RiverWorld(420, "dusk", seed=44, horizon=226, bank_y=472, water="riffle", far="hills",
                 boulders=[(330, 316, 6)])
DUSK = RiverWorld(470, "dusk", seed=33, horizon=232, bank_y=472, water="glassy", far="pines")
BLUE = RiverWorld(300, "night", seed=7, horizon=318, bank_y=472, water="glassy", far="hills", weather="fog")


# ------------------------------------------------------------------ shots
C1 = Cam(190, 240, 330, 240)


def caption(img, lines, y, k):
    for i, ln in enumerate(lines):
        text(img, ln, y + i * 19, 15, CREAM, k)


def s1(t, p):                                                    # the river at first light
    w = DAWN.render(t)
    birds(w, t * 0.5, 470, 186, n=6, dark=(30, 26, 40))
    img = grade(frame_from_world(w, C1, p), sat=0.5, shadow=(12, 16, 34), light=(255, 206, 160))
    reeds(img, t)
    branch(img, t)
    caption(img, ["Every fishing brand", "starts somewhere."], 112, ease((t - 0.5) / 0.6))
    return img


C2 = Cam(150, 240, 166, 240)


def s2(t, p):                                                    # an angler standing quietly on the bank
    T = 3 + t
    w = DAWN.render(T)
    d = ImageDraw.Draw(w, "RGBA")
    d.polygon([(40, 338), (110, 326), (200, 328), (250, 340), (60, 344)], fill=(62, 54, 58, 255))   # gravel point
    rng = np.random.default_rng(4)
    for _ in range(140):                                         # stones, lit on top by the low sun
        x_, y_ = rng.uniform(60, 236), rng.uniform(328, 342)
        c_ = int(rng.uniform(70, 110))
        d.point((x_, y_), fill=(c_ + 20, c_ + 6, c_, 255))
        d.point((x_, y_ - 1), fill=(min(255, c_ + 90), c_ + 60, c_ + 30, 200))
    d.line([(110, 326), (200, 328)], fill=(255, 210, 160, 200))
    d.line([(200, 328), (250, 340)], fill=(255, 190, 140, 120))
    hxy = angler(w, "cal_idle", 150, 330, None, t=T, sun_left=False, rim=(255, 196, 140))
    rod(w, hxy, 72 + np.sin(T * 0.9) * 1.5, 50, 1, rim=(255, 200, 150))
    a_ = np.array(silhouette("cal_idle", True, (12, 14, 24), (255, 196, 140), False, False))   # his reflection
    r = a_[::-1].copy()
    r[..., 3] = (r[..., 3] * np.linspace(0.35, 0, r.shape[0])[:, None]).astype(np.uint8)
    for row in range(r.shape[0]):
        r[row] = np.roll(r[row], int(np.sin(T * 4 + row * 0.6) * 1.5), axis=0)
    w.alpha_composite(Image.fromarray(r), (int(150 - a_.shape[1] / 2), 346))
    img = grade(frame_from_world(w, C2, p), sat=0.5, shadow=(12, 16, 34), light=(255, 206, 160))
    reeds(img, T, "right")
    caption(img, ["We're starting", "right here in Ontario."], 112, ease((t - 0.3) / 0.5))
    return img


def s3(t, p):                                                    # insert: the float in the current
    T = 6 + t
    w = FLOAT_W.render(T)
    d = ImageDraw.Draw(w, "RGBA")
    fx, fy = 150 - t * 10, 300 + np.sin(T * 2.4) * 1.2
    for k in range(3):
        age = (t * 0.8 + k / 3) % 1
        r = 8 + age * 30
        d.ellipse([fx - r + age * 8, fy - r / 3.5, fx + r + age * 8, fy + r / 3.5],
                  outline=(240, 226, 204, int(120 * (1 - age))))
    sub = Image.new("RGBA", (12, 30))
    ImageDraw.Draw(sub).rectangle([3, 0, 8, 26], fill=(243, 233, 210, 80))
    w.alpha_composite(sub, (int(fx - 6 + np.sin(T * 6)), int(fy + 2)))
    d.rectangle([fx - 3, fy - 30, fx + 2, fy - 24], fill=(236, 86, 58))
    d.rectangle([fx - 3, fy - 23, fx + 2, fy - 22], fill=(18, 16, 18))
    d.rectangle([fx - 3, fy - 21, fx + 2, fy], fill=(243, 233, 210))
    d.line([fx + 2, fy - 30, fx + 2, fy], fill=(255, 246, 228))
    d.line([fx - 3, fy - 21, fx - 3, fy], fill=(196, 182, 160))
    d.line([(fx, fy - 30), (fx - 40, 150), (fx - 120, -10)], fill=(255, 232, 200, 150))
    d.ellipse([fx - 7, fy - 1, fx + 6, fy + 2], fill=(250, 240, 220, 90))
    r_ = Image.new("RGBA", (6, 22))
    ImageDraw.Draw(r_).rectangle([0, 0, 5, 18], fill=(243, 233, 210, 60))
    w.alpha_composite(r_, (int(fx - 3 + np.sin(T * 4) * 2), int(fy + 3)))
    img = grade(frame_from_world(w, Cam(150 - t * 6, 240), 0), sat=0.55, shadow=(10, 16, 30), light=(255, 214, 170))
    reeds(img, T, "right")
    caption(img, ["We're building FISHWAY", "from the ground up,"], 112, ease((t - 0.2) / 0.4))
    return img


C4 = Cam(230, 240, 196, 240)


def s4(t, p):                                                    # golden morning: two anglers on a gravel bar
    T = 9 + t
    w = BAR.render(T)
    d = ImageDraw.Draw(w, "RGBA")
    bar = tuple(int(v * 0.8) for v in BAR.p["bank"])
    d.polygon([(40, 304), (120, 296), (300, 298), (380, 306), (300, 312), (100, 312)], fill=bar + (255,))
    d.line([(110, 297), (300, 299)], fill=(255, 200, 140, 160))
    angler(w, "brody_think", 150, 304, None, t=T, sun_left=True)
    casting_angler(w, "cal", 250, 304, None, t - 0.4, (330, 290), dur=1.5, power=1.0, t=T, sun_left=True,
                   rod_len=54, drift=-8)
    birds(w, 0.8 + t * 0.4, 120, 200, n=5, dark=(40, 26, 36))
    img = grade(frame_from_world(w, C4, p), sat=0.6, shadow=(18, 14, 30), light=(255, 196, 140))
    reeds(img, T, "left")
    caption(img, ["and we want real anglers", "to help shape", "what comes next."], 104, ease((t - 0.2) / 0.4))
    return img


C5 = Cam(170, 240, 260, 240)


def s5(t, p):                                                    # wide river at dusk - let it breathe
    T = 14 + t
    w = DUSK.render(T)
    birds(w, 1.0 + t * 0.4, 160, 196, n=9, dark=(40, 24, 36))
    hxy = angler(w, "cal_point", 300, 352, 340, t=T, sun_left=True, rim=(255, 170, 110))
    tip = rod(w, hxy, 30 + np.sin(T * 1.2), 54, 1, rim=(255, 180, 120))
    flt = (390 - 20 * t / 4, 330)
    fly_line(w, tip, flt, 14, alpha=170)
    ImageDraw.Draw(w).point(flt, fill=(240, 96, 70))
    img = grade(frame_from_world(w, C5, p), sat=0.6, shadow=(20, 12, 30), light=(255, 186, 120))
    reeds(img, T)
    text(img, "Follow our journey.", 112, 16, CREAM, ease((t - 0.5) / 0.5))
    text(img, "Be part of the beginning.", 134, 16, GOLD, ease((t - 1.9) / 0.5))
    if t > 3.4:
        img = Image.blend(img, Image.new("RGBA", img.size, (6, 10, 18, 255)), ease((t - 3.4) / 0.6))
    return img


# ---- end card
LOGO_RGB = Image.open(LOGO).convert("RGB")
_bg = np.array(LOGO_RGB.getpixel((8, 8)), np.float32)
_la = np.asarray(LOGO_RGB).astype(np.float32)
_alpha = np.clip((np.sqrt(((_la - _bg) ** 2).sum(-1)) - 14) / 26, 0, 1)   # official artwork; only its background keyed out
LOGO_RGBA = Image.fromarray(np.dstack([_la, _alpha * 255]).astype(np.uint8))
LOGO_RGBA = LOGO_RGBA.crop(LOGO_RGBA.getbbox())
LW = 560
LOGO_S = LOGO_RGBA.resize((LW, int(LOGO_RGBA.height * LW / LOGO_RGBA.width)), Image.LANCZOS)


def s6(t, p):
    T = 20 + t
    w = BLUE.render(T)
    img = grade(frame_from_world(w, Cam(150, 240), 0), sat=0.45, shadow=(6, 10, 22), light=(170, 196, 226), amt=0.45)
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(0, 300):                                      # deepen the sky so the logo sits in it
        d.line([0, y, CW, y], fill=(5, 9, 18, int(150 * (1 - y / 300))))
    reeds(img, T)
    k1, k2, k3, k4 = (ease((t - a_) / 0.5) for a_ in (0.6, 0.9, 1.2, 1.6))
    text(img, "BE PART OF THE BEGINNING.", 192, 15, CREAM, k1)
    text(img, "FOLLOW @FISHWAYGEAR", 220, 22, GOLD, k2)          # primary action: biggest, gold
    rule(img, 250, 150, GOLD, k2)
    text(img, "DM US THIS REEL", 262, 15, CREAM, k3)             # secondary action
    text(img, "BUILT WITH ANGLERS. FOR ANGLERS.", 298, 11, (176, 188, 200), k4)
    full = finish(img)
    lk = ease(t / 0.8)
    la = np.array(LOGO_S)
    la[..., 3] = (la[..., 3] * lk).astype(np.uint8)
    logo = Image.fromarray(la)
    full.paste(logo, ((CW * UP - LW) // 2, 250 - int((1 - lk) * 20)), logo)
    ra = np.array(logo.transpose(Image.FLIP_TOP_BOTTOM)).astype(np.float32)   # logo reflected in the water
    ra[..., 3] *= np.linspace(0.16, 0.0, ra.shape[0])[:, None]
    ra = ra.astype(np.uint8)
    for row in range(0, ra.shape[0], 4):
        ra[row:row + 4] = np.roll(ra[row:row + 4], int(np.sin(T * 3 + row * 0.05) * 6), axis=1)
    rimg = Image.fromarray(ra)
    full.paste(rimg, ((CW * UP - LW) // 2, 318 * UP + 14), rimg)
    return full


SHOTS = [Shot(3.0, s1), Shot(3.0, s2), Shot(2.4, s3), Shot(3.6, s4), Shot(4.0, s5), Shot(6.0, s6)]
st = np.cumsum([0] + [s_.seconds for s_ in SHOTS])

# ------------------------------------------------------------------ audio: original ambient score
# Warm, nostalgic, minimal: soft felt-piano notes and low pads in a long reverb, river under it,
# gently building to the logo reveal. Composed here (no third-party track).
dur = st[-1]
N = int(SR * (dur + 3))
music = np.zeros(N, np.float32)


def put(buf, clip, at):
    i = int(at * SR)
    j = min(len(buf), i + len(clip))
    if 0 <= i < len(buf):
        buf[i:j] += clip[: j - i]


def piano(m, vol, length=3.0):
    tt = np.arange(int(SR * length)) / SR
    f = note(m)
    x = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 3)
         + 0.12 * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 5))
    env = np.minimum(1, tt / 0.012) * np.exp(-tt * 1.6)
    return (x * env * vol).astype(np.float32)


def padc(chord, length, vol):
    tt = np.arange(int(SR * length)) / SR
    env = np.minimum(1, tt / 1.5) * np.minimum(1, (length - tt) / 1.5)
    x = sum(np.sin(2 * np.pi * note(m) * tt + 0.3 * np.sin(2 * np.pi * 0.2 * tt))
            + 0.5 * np.sin(2 * np.pi * note(m) * 1.002 * tt) for m in chord)
    return (x * env * vol).astype(np.float32)


build = lambda t_: 0.55 + 0.45 * min(1.0, t_ / 16.0)             # slow build toward the reveal
CHORDS = [([41, 48, 57, 64], 0), ([45, 52, 60, 67], 4), ([38, 50, 57, 65], 8), ([46, 53, 62, 69], 12),
          ([41, 48, 57, 60, 64], 16)]                             # Fmaj7 - Am7 - Dm9 - Bbmaj7 - Fmaj9
for ch, at in CHORDS:
    put(music, padc(ch, 5.5 if at < 16 else 7.0, 0.020 * build(at) * (1.35 if at == 16 else 1)), at)
MEL = [(0.8, 72), (2.3, 69), (3.6, 76), (5.2, 74), (6.4, 72), (7.4, 69), (8.6, 77), (9.9, 76), (11.0, 72),
       (12.4, 74), (13.6, 77), (14.6, 81), (15.4, 79)]
for at, m in MEL:
    put(music, piano(m, 0.050 * build(at)), at)
    put(music, piano(m - 12, 0.022 * build(at)), at + 0.02)
for i, m in enumerate([65, 69, 72, 76, 81]):                      # the reveal: a soft rolled chord
    put(music, piano(m, 0.06, 4.0), 16.2 + i * 0.11)
ir_t = np.arange(int(SR * 2.8)) / SR                             # long, dark reverb
ir = np.random.default_rng(3).standard_normal(len(ir_t)) * np.exp(-ir_t * 2.2)
ir = np.convolve(ir, np.ones(30) / 30, "same").astype(np.float32)
ir[0] = 6.0
from scipy.signal import fftconvolve
music = fftconvolve(music, ir)[:N].astype(np.float32) * 0.35

track = river_bed(dur, 0.12)
# music removed at owner request (2026-12-01): narration + natural river ambience only
# track += music[: len(track)]
for b in [1.2, 2.4, 13.0, 14.2]:
    place(track, bird(3100 + 250 * (b % 1), vol=0.03), b)
place(track, whoosh(0.3, 0.05, 3), st[3] + 0.4 + 1.5 * 0.36)
place(track, plop(0.07), st[3] + 0.4 + 1.5 * 0.84)

# narration: four lines split at the three longest pauses
env = np.convolve(np.abs(NARR), np.ones(2205) / 2205, "same")
q = env < 0.012
runs, i0 = [], None
for i, v in enumerate(q):
    if v and i0 is None:
        i0 = i
    elif not v and i0 is not None:
        runs.append((i - i0, i0, i))
        i0 = None
cuts = sorted(sorted(runs, reverse=True)[:3], key=lambda r: r[1])
bounds = [0] + [(a_ + b_) // 2 for _, a_, b_ in cuts] + [len(NARR)]
LINES = []
for a_, b_ in zip(bounds[:-1], bounds[1:]):
    seg = NARR[a_:b_]
    nz = np.where(np.abs(seg) > 0.01)[0]
    LINES.append(seg[max(0, nz[0] - 600): nz[-1] + 2000] if len(nz) else seg)
print("narration lines:", [round(len(x) / SR, 2) for x in LINES])
for clip, at in zip(LINES, [0.5, st[1] + 0.3, st[2] + 0.2, st[4] + 0.4]):
    place(track, clip * 1.0, at)

out = os.path.join(HERE, "previews" if PREVIEW else "", "FW-CREW_first_crew" + ("_preview" if PREVIEW else "") + ".mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
print(out, round(render(SHOTS, out, track, preview=PREVIEW), 1), "s")
