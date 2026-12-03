"""FISHWAY - WHAT FISHING FEELS LIKE V3   (13.0 s, First Crew house style, own concept)

The twist: one drift through a whole year. Cal casts at dawn and the same float is carried from
season to season. Every cut is a match cut on the float, which sits at the same spot on screen
in every wide shot, and is centred, close and large in every insert. The title stays on screen
for the whole reel, as in "what X feels like..." posts. In the last second the float dips:
that is what fishing feels like. The loop then lands back on the dawn cast.

 S1 0.0-2.2   dawn, wide: Cal casts from the bank; the float lands
 S2 2.2-4.2   summer, insert: the float riding a sunlit riffle
 S3 4.2-6.2   autumn, wide: same float, leaves falling onto the water, Cal follows the drift
 S4 6.2-8.2   winter, insert: snow settling around the float on a dark current
 S5 8.2-10.2  sunset, wide: Cal & Brody on a log, rods resting in a forked stick, the float out on the lake
 S6 10.2-13.0 night, insert: stars on the water... the float twitches, then goes under

Grounding (owner note: nothing hovering): every angler stands on a bank that runs off the frame
edge, has a contact shadow at the feet, and only casts a reflection when actually standing in
the water. The seated pair rest directly on the log, and the log sits on the shore.

python3 reels/feels/feels_v3.py [--frames t1,t2,...]
"""
import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from pixelstudio import CW, CH, CREAM, Cam, Shot, frame_from_world, render, finish
from envlib import RiverWorld, birds, ring
from actlib import cast, flight_pos
from crewlook import grade, text, ease, angler, silhouette, rod, fly_line, reeds, branch
from backview import cal_back, brody_back

OUT = os.path.join(ROOT, "library", "reels", "feels")
FLOAT_SCREEN = (172, 332)                     # where the float sits in every wide shot (match cuts)
INS = (150, 300)                              # ...and in every close insert


# ------------------------------------------------------------------ helpers
def title(img):
    text(img, "what fishing feels like…", 70, 17, CREAM, 1.0)


def bank(w, x_edge, y, side="left", lit=(255, 200, 150), base=(46, 38, 42), seed=3):
    """Near bank running off the frame edge and down to the bottom, so the angler stands on land."""
    d = ImageDraw.Draw(w, "RGBA")
    H = w.height
    if side == "left":
        pts = [(-40, y - 6), (x_edge - 40, y - 4), (x_edge, y + 2), (x_edge + 10, y + 9), (x_edge - 4, y + 30),
               (x_edge - 40, y + 70), (x_edge - 100, H), (-40, H)]                     # slopes away into the water
        crest = [(-40, y - 6), (x_edge - 40, y - 4), (x_edge, y + 2)]
    else:
        pts = [(w.width + 40, y - 6), (x_edge + 40, y - 4), (x_edge, y + 2), (x_edge - 14, y + 12), (x_edge + 10, H), (w.width + 40, H)]
        crest = [(w.width + 40, y - 6), (x_edge + 40, y - 4), (x_edge, y + 2)]
    d.polygon(pts, fill=base + (255,))
    rng = np.random.default_rng(seed)
    xs = (-40, x_edge + 6) if side == "left" else (x_edge - 10, w.width + 40)
    m = np.zeros((H, w.width), bool)
    mi = Image.new("L", w.size); ImageDraw.Draw(mi).polygon(pts, fill=255); m = np.array(mi) > 0
    for _ in range(420):                                          # gravel and stones (inside the bank only)
        xx, yy = rng.uniform(*xs), rng.uniform(y - 4, H)
        if not (0 <= int(xx) < w.width and m[int(yy) if yy < H else H - 1, int(xx)]):
            continue
        c = int(rng.uniform(56, 96))
        d.point((xx, yy), fill=(c + 14, c + 4, c, 255))
        if rng.random() < 0.5:
            d.point((xx, yy - 1), fill=(min(255, c + 80), c + 54, c + 30, 170))
    d.line(crest, fill=lit + (210,))
    d.line([pts[3], pts[4], pts[5]], fill=tuple(int(c * 0.6) for c in lit) + (150,))   # lit water's edge


def contact(w, x, y, half_w):
    """Soft contact shadow where boots meet the ground (drawn before the figure)."""
    ov = Image.new("RGBA", w.size)
    ImageDraw.Draw(ov).ellipse([x - half_w, y - 2, x + half_w, y + 2], fill=(4, 4, 8, 150))
    w.alpha_composite(ov)


def casting(w, x, feet, tl, land, T, rim, dur=1.4):
    """Cal's overhead cast (actlib cast cycle) as a silhouette, then holding the drift."""
    st = cast("cal", max(0.0, tl), dur, 0.9)
    name = st["pose"] if tl <= dur else "cal_point"
    ang = st["ang"] if tl <= dur else 34 + np.sin(T * 1.1) * 0.8
    contact(w, x, feet, 11)
    hxy = angler(w, name, x, feet, None, True, False, False, T, rim=rim)
    tip = rod(w, hxy, ang, 52, 1, bend=st["bend"], rim=rim)
    land_t = dur * 0.84
    if st["flight"] is None:
        fly_line(w, tip, (tip[0], tip[1] + 8), 0)
        return None
    if tl < land_t:
        fly_line(w, tip, flight_pos(tip, land, st["flight"], 34), -3)
        return None
    age = tl - land_t
    f = (land[0] + 4 * age, land[1])
    fly_line(w, tip, f, 9, alpha=160)
    small_float(w, f, T, age, rim)
    return f


def small_float(w, f, T, age=9.0, rim=(255, 220, 190)):
    d = ImageDraw.Draw(w, "RGBA")
    x, y = f
    d.point((x, y - 2), fill=(240, 96, 70))
    d.point((x, y - 1), fill=(243, 233, 210))
    ring(w, x, y + 1, age % 1.6, 9, 1.6, rim)


def big_float(w, x, y, T, rim=(255, 236, 206), sink=0.0, line_to=(-40, -40)):
    """The FISHWAY balsa stick float up close: red tip, black band, cream body, a moving
    reflection under it, rings travelling downstream, and the line rising out of frame."""
    d = ImageDraw.Draw(w, "RGBA")
    s = int(round(sink))
    for k in range(3):
        age = (T * 0.8 + k / 3) % 1
        r = 8 + age * 30
        d.ellipse([x - r + age * 8, y - r / 3.5, x + r + age * 8, y + r / 3.5], outline=rim + (int(110 * (1 - age)),))
    refl = Image.new("RGBA", (8, 24))
    ImageDraw.Draw(refl).rectangle([1, 0, 6, 20], fill=(243, 233, 210, 60))
    w.alpha_composite(refl, (int(x - 4 + np.sin(T * 4) * 2), int(y + 3)))
    top = y - 30 + s
    if top < y:
        d.rectangle([x - 3, top, x + 2, min(y, top + 6)], fill=(236, 86, 58))
        if top + 7 < y:
            d.rectangle([x - 3, top + 7, x + 2, min(y, top + 8)], fill=(18, 16, 18))
        if top + 9 < y:
            d.rectangle([x - 3, top + 9, x + 2, y], fill=(243, 233, 210))
            d.line([x + 2, top + 9, x + 2, y], fill=(255, 246, 228))
            d.line([x - 3, top + 9, x - 3, y], fill=(196, 182, 160))
    d.ellipse([x - 7, y - 1, x + 6, y + 2], fill=(250, 240, 220, 90))
    d.line([(x, max(top, y - 30)), line_to], fill=(255, 232, 200, 150))


@lru_cache(None)
def seated(which, rim):
    src = cal_back(True) if which == "cal" else brody_back(True)
    a = np.array(src)[..., 3] > 0
    h, wd = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
    a = a[:h, :wd].reshape(h // 2, 2, wd // 2, 2).max(axis=(1, 3))
    out = np.zeros(a.shape + (4,), np.uint8)
    out[a] = (12, 14, 24, 255)
    edge = a & ~np.roll(a, 1, axis=1)
    out[edge, :3] = rim
    top = a & ~np.roll(a, 1, axis=0)
    out[top, :3] = (np.array((12, 14, 24)) * 0.4 + np.array(rim) * 0.6).astype(np.uint8)
    return Image.fromarray(out)


def leaves(img, t, seed=4, n=22):
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(seed)
    cols = [(214, 104, 50), (196, 70, 44), (226, 158, 66), (170, 84, 46)]
    for i in range(n):
        x0, y0, sp, ph = rng.uniform(0, CW), rng.uniform(-40, CH), rng.uniform(0.6, 1.3), rng.uniform(0, 6.3)
        y = (y0 + t * 34 * sp) % (CH + 40) - 20
        x = (x0 + t * 10 * sp + 9 * np.sin(t * 1.6 * sp + ph)) % CW
        c = cols[i % 4]
        if int(t * 7 * sp + ph) % 2:
            d.rectangle([x, y, x + 1, y], fill=c + (230,))
        else:
            d.rectangle([x, y, x, y + 1], fill=c + (230,))


def world_xy(cam, screen, p=0.0):
    cx, cy = cam.at(p)
    return screen[0] + cx - CW / 2, screen[1] + cy - CH / 2


# ------------------------------------------------------------------ worlds (new seeds and layouts, not First Crew's)
W_DAWN = RiverWorld(420, "dawn", seed=81, horizon=252, bank_y=472, water="glassy", far="pines", weather="fog")
W_SUMMER = RiverWorld(320, "day", seed=82, horizon=104, bank_y=472, water="riffle", far="pines")
W_AUTUMN = RiverWorld(420, "dusk", seed=83, horizon=244, bank_y=472, water="riffle", far="hills", boulders=[(300, 306, 4)])
W_WINTER = RiverWorld(320, "snow", seed=84, horizon=110, bank_y=472, water="riffle", far="pines", weather="snow")
W_SUNSET = RiverWorld(420, "dusk", seed=85, horizon=246, bank_y=472, water="glassy", far="pines")
W_NIGHT = RiverWorld(420, "night", seed=86, horizon=150, bank_y=472, water="glassy", far="hills")

CAM1 = Cam(210, 240, 214, 240)
CAM3 = Cam(210, 240, 216, 240)
CAM5 = Cam(210, 240, 214, 240)


def s1(t, p):                                                    # dawn: the cast
    T = t
    w = W_DAWN.render(T)
    birds(w, 0.5 + t * 0.5, 330, 196, n=5, dark=(30, 26, 40))
    land = world_xy(CAM1, FLOAT_SCREEN, 1.0)
    bank(w, 196, 336, "left")
    casting(w, 158, 336, t - 0.15, land, T, (255, 196, 140))
    img = grade(frame_from_world(w, CAM1, p), sat=0.5, shadow=(12, 16, 34), light=(255, 206, 160))
    reeds(img, T, "left")
    branch(img, T)
    title(img)
    return img


def s2(t, p):                                                    # summer insert: the same float, sunlit riffle
    T = 2.2 + t
    w = W_SUMMER.render(T)
    cx = 160
    x = cx - CW / 2 + INS[0] + 5 * t
    big_float(w, x, INS[1] + np.sin(T * 2.4), T, rim=(236, 246, 240), line_to=(x - 130, -20))
    img = grade(frame_from_world(w, Cam(cx + 4 * t, 240), 0), sat=0.62, shadow=(10, 24, 30), light=(255, 236, 196), amt=0.3)
    reeds(img, T, "right", (8, 14, 12))
    title(img)
    return img


def s3(t, p):                                                    # autumn wide: following the drift
    T = 4.2 + t
    w = W_AUTUMN.render(T)
    bank(w, 196, 340, "left", lit=(255, 186, 120), base=(56, 40, 36), seed=7)
    contact(w, 158, 340, 11)
    hxy = angler(w, "cal_point", 158, 340, None, t=T, rim=(255, 176, 110))
    tip = rod(w, hxy, 32 + np.sin(T * 1.2) * 0.8, 54, 1, rim=(255, 186, 120))
    f = world_xy(CAM3, FLOAT_SCREEN, p)
    f = (f[0] + 4 * t, f[1])
    fly_line(w, tip, f, 10, alpha=160)
    small_float(w, f, T, 9, (255, 200, 150))
    lt = (t * 0.9) % 1.6                                          # a leaf settling on the water beside it
    lx, ly = f[0] + 18 - lt * 3, f[1] - 40 + min(1, lt / 0.9) * 40
    d = ImageDraw.Draw(w, "RGBA")
    d.rectangle([lx, ly, lx + 1, ly], fill=(214, 104, 50, 255))
    if lt > 0.9:
        ring(w, lx, f[1] + 1, lt - 0.9, 6, 0.7, (255, 200, 150))
    img = grade(frame_from_world(w, CAM3, p), sat=0.72, shadow=(26, 14, 18), light=(255, 176, 96), amt=0.4)
    leaves(img, T)
    reeds(img, T, "right", (14, 8, 6))
    title(img)
    return img


def s4(t, p):                                                    # winter insert: snow settling on the current
    T = 6.2 + t
    w = W_WINTER.render(T)
    cx = 160
    x = cx - CW / 2 + INS[0] + 5 * t
    big_float(w, x, INS[1] + np.sin(T * 2.0), T, rim=(220, 232, 244), line_to=(x - 130, -20))
    rng = np.random.default_rng(9)
    for i in range(6):                                            # flakes touching the water: tiny rings
        age = (T * 0.6 + i / 6) % 1
        ring(w, rng.uniform(60, 280), rng.uniform(200, 440), age, 4, 1.0, (230, 238, 246))
    img = grade(frame_from_world(w, Cam(cx + 4 * t, 240), 0), sat=0.45, shadow=(14, 20, 34), light=(226, 236, 248), amt=0.3)
    reeds(img, T, "left", (10, 12, 18))
    title(img)
    return img


def s5(t, p):                                                    # sunset wide: the good days, together
    T = 8.2 + t
    w = W_SUNSET.render(T)
    birds(w, 1.0 + t * 0.4, 300, 200, n=7, dark=(40, 24, 36))
    bank(w, 232, 344, "left", lit=(255, 170, 110), base=(40, 26, 34), seed=11)
    d = ImageDraw.Draw(w, "RGBA")
    # the log lies ON the shore (its shadow underneath), they sit ON the log
    ov = Image.new("RGBA", w.size)
    ImageDraw.Draw(ov).ellipse([110, 348, 230, 354], fill=(4, 4, 8, 150))
    w.alpha_composite(ov)
    d.rounded_rectangle([114, 340, 226, 350], 4, fill=(24, 14, 22, 255))
    d.line([(116, 340), (224, 340)], fill=(255, 160, 100, 230))
    d.ellipse([220, 340, 230, 350], fill=(60, 36, 34, 255))
    rim = (255, 170, 110)
    for who, x in [("brody", 192), ("cal", 144)]:
        s = seated(who, rim)
        lift = 1 if np.sin(T * 1.6 + (0 if who == "cal" else 2)) > 0.6 else 0
        w.alpha_composite(s, (int(x - s.width / 2), 341 - s.height - lift))
    f = world_xy(CAM5, FLOAT_SCREEN, p)                            # rods resting in a forked stick, one float out
    stick = (240, 350)
    d.line([stick, (stick[0], stick[1] - 12)], fill=(18, 12, 18, 255), width=2)
    d.line([(stick[0], stick[1] - 10), (stick[0] - 4, stick[1] - 16)], fill=(18, 12, 18, 255))
    d.line([(stick[0], stick[1] - 10), (stick[0] + 4, stick[1] - 16)], fill=(18, 12, 18, 255))
    for butt, ang, end in [((228, 351), 36, f), ((230, 352), 30, (f[0] + 40, f[1] + 6))]:
        tip = rod(w, butt, ang, 56, 1, rim=(255, 180, 120))
        fly_line(w, tip, end, 10, alpha=130)
        small_float(w, end, T, 9, (255, 190, 140))
    img = grade(frame_from_world(w, CAM5, p), sat=0.62, shadow=(20, 12, 30), light=(255, 186, 120))
    reeds(img, T, "left")
    title(img)
    return img


STARS = [(np.random.default_rng(910 + i).uniform(0, 420), np.random.default_rng(1910 + i).uniform(0, 146),
          np.random.default_rng(2910 + i).uniform(0.3, 1.0)) for i in range(260)]


def s6(t, p):                                                    # night insert: ...and then it goes under
    T = 10.2 + t
    w = W_NIGHT.render(T)
    d = ImageDraw.Draw(w, "RGBA")
    for i, (x, y, b) in enumerate(STARS):
        k = b * (0.75 + 0.25 * np.sin(T * (2 + i % 5) + i))
        c = int(150 + 105 * k)
        d.point((x, y), fill=(c, c, min(255, c + 16), 255))
        if y < 140:                                               # their reflection, broken by the surface
            ry = 2 * 150 - y + 6
            if int(T * 3 + i) % 3:
                d.point((x + np.sin(T * 3 + ry) * 1.2, ry), fill=(c // 2, c // 2, c // 2 + 20, 255))
    cx = 262                                                     # moon kept out of frame, clear of the title
    x = cx - CW / 2 + INS[0] + 2 * t
    sink = 0.0
    if t > 1.6:                                                   # two twitches...
        sink = 3 * max(0, np.sin((t - 1.6) * 18)) if t < 2.1 else 0
    if t > 2.15:                                                  # ...then it goes under
        sink = min(34, (t - 2.15) * 90)
    big_float(w, x, INS[1] + np.sin(T * 2.0) * 0.6, T, rim=(170, 196, 236), sink=sink,
              line_to=(x - 130 + (14 if t > 2.15 else 0), -20))
    if t > 2.15:
        ring(w, x, INS[1] + 1, (t - 2.15), 26, 1.0, (200, 220, 250))
    img = grade(frame_from_world(w, Cam(cx + 2 * t, 240), 0), sat=0.5, shadow=(6, 10, 22), light=(170, 196, 226), amt=0.4)
    reeds(img, T)
    title(img)
    return img


SHOTS = [Shot(2.2, s1), Shot(2.0, s2), Shot(2.0, s3), Shot(2.0, s4), Shot(2.0, s5), Shot(2.8, s6)]
STARTS = [0, 2.2, 4.2, 6.2, 8.2, 10.2]

if __name__ == "__main__":
    if "--frames" in sys.argv:
        os.makedirs("/tmp/v2", exist_ok=True)
        for T in [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]:
            i = max(k for k, s0 in enumerate(STARTS) if T >= s0)
            tl = T - STARTS[i]
            finish(SHOTS[i].draw(tl, tl / SHOTS[i].seconds)).save(f"/tmp/v2/f3_{T:05.2f}.png")
        sys.exit()
    import feels as V1
    nat, mus = V1.nature(), V1.music()
    # the take: a soft plop as the float goes under (no comedy effect), the music drops out around it
    n0 = int((10.2 + 2.15) * V1.SR)
    blip = np.random.default_rng(3).normal(0, 1, int(0.25 * V1.SR)).astype(np.float32)
    blip = V1.fast_lp(blip, 8) * np.exp(-np.arange(len(blip)) / V1.SR * 14) * 0.5
    nat[n0:n0 + len(blip)] += blip[: len(nat) - n0]
    duck = np.ones_like(mus)
    k0 = int(11.9 * V1.SR)
    duck[k0:] = np.clip(1 - (np.arange(len(duck) - k0) / V1.SR) / 0.25, 0.15, 1)
    base = os.path.join(OUT, "_v3_video.mp4")
    render(SHOTS, base, nat)
    for name, mix, lufs in [("V3", nat + mus * duck, -14), ("V3_NO_MUSIC", nat, -18)]:
        wav = os.path.join(OUT, f"_{name}.wav")
        V1.write_wav(wav, mix)
        V1.loud_mux(base, wav, os.path.join(OUT, f"FISHWAY_WHAT_FISHING_FEELS_LIKE_{name}.mp4"), lufs)
        os.remove(wav)
    os.remove(base)
    finish(s1(1.6, 0.7)).save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_V3_COVER.jpg"), quality=94)
    print("done")
