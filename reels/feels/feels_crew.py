"""FISHWAY - WHAT FISHING FEELS LIKE V2, made in the First Crew house style (13.0 s).

The owner made the FW-CREW "First Crew" reel the standard for FISHWAY videos. This version uses
exactly that look: the envlib river worlds, the crewlook cinematic grade (desaturated,
split-toned, posterised), backlit angler silhouettes at half size with their rippled reflections,
dark swaying foreground reeds and boughs, type set straight into the scene, slow camera moves,
and the pixelstudio finish (ordered-dither grain, vignette, exact 4x).

 S1 0.0-2.0  first light: fog on a glassy river, Cal on a gravel point, birds   "what fishing feels like..."
 S2 2.0-4.0  summer: wading mid-river, a float riding the seam
 S3 4.0-6.0  autumn: gold light, falling leaves, drifting a float from the bank
 S4 6.0-8.0  winter: snowfall, cold breath, a float in the dark current
 S5 8.0-10.0 the good days: Cal and Brody on a log at sunset, rods in a forked stick
 S6 10.0-13.0 nothing else matters: stars over a still lake; first light returns (loops to S1)
No dialogue, no logo outro. FINAL has the original felt-piano cue, NO_MUSIC is nature sound only.

python3 reels/feels/feels_crew.py [--frames t1,t2,...]
"""
import os
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from pixelstudio import CW, CH, UP, CREAM, GOLD, Cam, Shot, frame_from_world, render, finish
from envlib import RiverWorld, birds, ring
from actlib import breath
from crewlook import grade, text, ease, angler, rod, fly_line, reeds, branch
from backview import cal_back, brody_back

OUT = os.path.join(ROOT, "library", "reels", "feels")
FRAMES = "--frames" in sys.argv


# ------------------------------------------------------------------ shared pieces
def drift_float(img, x, y, t, rim=(255, 220, 190)):
    """A float riding the surface: red tip, cream body, small travelling rings."""
    d = ImageDraw.Draw(img, "RGBA")
    d.point((x, y - 2), fill=(240, 96, 70))
    d.point((x, y - 1), fill=(243, 233, 210))
    for k in range(2):
        age = (t * 0.7 + k / 2) % 1
        r = 2 + age * 7
        d.arc([x - r, y - r / 3, x + r, y + r / 3], 0, 360, fill=rim + (int(110 * (1 - age)),))


def title(img, T):
    """The opening line, set into the sky like the First Crew captions: on from the first frame,
    out by 3.0 s."""
    k = 1.0 if T < 2.4 else 1 - ease((T - 2.4) / 0.6)
    text(img, "what fishing feels like…", 112, 16, CREAM, k)


@lru_cache(None)
def flat_sil(which, half=True, col=(12, 14, 24), rim=(255, 190, 130), sun_left=False):
    """Seated silhouettes (Cal / Brody from behind, on a log), same treatment as crewlook.silhouette."""
    src = cal_back(True) if which == "cal" else brody_back(True)
    a = np.array(src)[..., 3] > 0
    if half:
        h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        a = a[:h, :w].reshape(h // 2, 2, w // 2, 2).max(axis=(1, 3))
    out = np.zeros(a.shape + (4,), np.uint8)
    out[a] = col + (255,)
    edge = a & ~np.roll(a, 1 if sun_left else -1, axis=1)
    out[edge, :3] = rim
    top = a & ~np.roll(a, 1, axis=0)
    out[top, :3] = (np.array(col) * 0.4 + np.array(rim) * 0.6).astype(np.uint8)
    return Image.fromarray(out)


def leaves(img, t, n=26, seed=4):
    """Maple leaves falling through the frame (drawn after the grade, in restrained autumn tones)."""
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


# ------------------------------------------------------------------ worlds
DAWN = RiverWorld(500, "dawn", seed=31, horizon=238, bank_y=472, water="glassy", far="cedars",
                  boulders=[(150, 300, 5)], weather="fog")
SUMMER = RiverWorld(420, "day", seed=52, horizon=226, bank_y=472, water="riffle", far="pines",
                    boulders=[(96, 330, 6), (330, 300, 4)])
AUTUMN = RiverWorld(440, "dusk", seed=63, horizon=232, bank_y=472, water="riffle", far="hills",
                    boulders=[(300, 318, 5)])
WINTER = RiverWorld(420, "snow", seed=74, horizon=230, bank_y=472, water="riffle", far="pines",
                    boulders=[(250, 312, 5), (340, 296, 4)], weather="snow")
SUNSET = RiverWorld(470, "dusk", seed=33, horizon=232, bank_y=472, water="glassy", far="pines")
NIGHT = RiverWorld(360, "night", seed=7, horizon=318, bank_y=472, water="glassy", far="hills", weather="fog")


def gravel(w, x0, x1, y, lit=(255, 210, 160), seed=4, base=(62, 54, 58)):
    """A low gravel point for an angler to stand on (as in First Crew S2)."""
    d = ImageDraw.Draw(w, "RGBA")
    d.polygon([(x0, y + 8), (x0 + 50, y - 4), (x1 - 50, y - 2), (x1, y + 10), (x0 + 20, y + 14)], fill=base + (255,))
    rng = np.random.default_rng(seed)
    for _ in range(140):
        xx, yy = rng.uniform(x0 + 20, x1 - 14), rng.uniform(y - 2, y + 12)
        c = int(rng.uniform(70, 110))
        d.point((xx, yy), fill=(c + 20, c + 6, c, 255))
        d.point((xx, yy - 1), fill=(min(255, c + 90), c + 60, c + 30, 200))
    d.line([(x0 + 50, y - 4), (x1 - 50, y - 2)], fill=lit + (200,))


def reflection(w, name, x, y0, T, alpha=0.35, sil=None):
    from crewlook import silhouette
    a_ = np.array(sil if sil is not None else silhouette(name, True, (12, 14, 24), (255, 196, 140), False, False))
    r = a_[::-1].copy()
    r[..., 3] = (r[..., 3] * np.linspace(alpha, 0, r.shape[0])[:, None]).astype(np.uint8)
    for row in range(r.shape[0]):
        r[row] = np.roll(r[row], int(np.sin(T * 4 + row * 0.6) * 1.5), axis=0)
    w.alpha_composite(Image.fromarray(r), (int(x - a_.shape[1] / 2), int(y0)))


# ------------------------------------------------------------------ shots
def s1(t, p):                                                    # first light, fog, standing on the point
    T = t
    w = DAWN.render(T)
    birds(w, 0.6 + t * 0.5, 430, 186, n=6, dark=(30, 26, 40))
    gravel(w, 80, 290, 330)
    hxy = angler(w, "cal_idle", 180, 330, None, t=T, rim=(255, 196, 140))
    rod(w, hxy, 74 + np.sin(T * 0.9) * 1.2, 50, 1, rim=(255, 200, 150))
    reflection(w, "cal_idle", 180, 346, T)
    img = grade(frame_from_world(w, Cam(196, 240, 206, 240), p), sat=0.5, shadow=(12, 16, 34), light=(255, 206, 160))
    reeds(img, T)
    branch(img, T)
    title(img, T)
    return img


def s2(t, p):                                                    # summer: wading, the perfect drift
    T = 2 + t
    w = SUMMER.render(T)
    hxy = angler(w, "cal_point", 170, 352, 338, t=T, rim=(255, 236, 200))
    tip = rod(w, hxy, 32 + np.sin(T * 1.1) * 0.8, 56, 1, rim=(255, 240, 210))
    flt = (262 + 9 * t, 328 + np.sin(T * 2.2) * 0.6)                 # rides the current downstream (right)
    fly_line(w, tip, flt, 10, col=(255, 246, 226), alpha=170)
    drift_float(w, *flt, T, rim=(236, 246, 246))
    birds(w, 1.2 + t * 0.4, 330, 150, n=3, dark=(40, 56, 60))
    img = grade(frame_from_world(w, Cam(196, 240, 204, 240), p), sat=0.62, shadow=(10, 24, 30), light=(255, 236, 196), amt=0.3)
    reeds(img, T, "left")
    branch(img, T, (8, 14, 12))
    title(img, T)
    return img


def s3(t, p):                                                    # autumn: gold light, leaves, a drift from the bank
    T = 4 + t
    w = AUTUMN.render(T)
    gravel(w, 60, 270, 344, lit=(255, 190, 120), seed=9, base=(70, 52, 44))
    hxy = angler(w, "cal_point", 160, 344, None, t=T, sun_left=True, rim=(255, 176, 110))
    tip = rod(w, hxy, 30 + np.sin(T * 1.2) * 1.0, 54, 1, rim=(255, 186, 120))
    flt = (250 + 8 * t, 318)
    fly_line(w, tip, flt, 12, alpha=170)
    drift_float(w, *flt, T, rim=(255, 200, 150))
    reflection(w, "cal_point", 160, 360, T, 0.3)
    img = grade(frame_from_world(w, Cam(200, 240, 210, 240), p), sat=0.72, shadow=(26, 14, 18), light=(255, 176, 96), amt=0.4)
    leaves(img, T)
    reeds(img, T, "right", (14, 8, 6))
    return img


def s4(t, p):                                                    # winter: snowfall, breath, a dark current
    T = 6 + t
    w = WINTER.render(T)
    hxy = angler(w, "cal_point", 160, 352, None, t=T, col=(16, 20, 28), rim=(236, 242, 250))
    tip = rod(w, hxy, 30 + np.sin(T * 1.0) * 0.8, 54, 1, col=(16, 20, 28), rim=(236, 242, 250))
    flt = (248 + 7 * t, 324)
    fly_line(w, tip, flt, 12, col=(236, 242, 250), alpha=170)
    drift_float(w, *flt, T, rim=(220, 232, 240))
    breath(w, 166, 302, T, period=2.4)
    img = grade(frame_from_world(w, Cam(196, 240, 204, 240), p), sat=0.45, shadow=(14, 20, 34), light=(226, 236, 248), amt=0.3)
    reeds(img, T, "left", (10, 12, 18))
    return img


def s5(t, p):                                                    # the good days: Cal & Brody on a log
    T = 8 + t
    w = SUNSET.render(T)
    birds(w, 1.0 + t * 0.4, 150, 196, n=7, dark=(40, 24, 36))
    d = ImageDraw.Draw(w, "RGBA")
    d.polygon([(90, 352), (150, 338), (330, 338), (400, 354), (330, 364), (150, 364)], fill=(40, 26, 34, 255))   # shore
    d.line([(150, 338), (330, 338)], fill=(255, 170, 110, 200))
    d.rounded_rectangle([168, 336, 300, 344], 4, fill=(22, 14, 22, 255))                                           # the log
    d.line([(170, 336), (298, 336)], fill=(255, 160, 100, 220))
    rim = (255, 170, 110)
    for who, x in [("brody", 260), ("cal", 206)]:
        s = flat_sil(who, True, (12, 14, 24), rim, True)
        lift = 1 if np.sin(T * 1.6 + (0 if who == "cal" else 2)) > 0.6 else 0                    # breathing
        w.alpha_composite(s, (int(x - s.width / 2), 337 - s.height - lift))
    for butt, ang in [((310, 340), 40), ((316, 341), 34)]:                                         # rods in a forked stick
        tip = rod(w, butt, ang, 52, 1, rim=(255, 180, 120))
        fly_line(w, tip, (tip[0] + 6, 352), 4, alpha=120)
    d.line([(312, 344), (312, 334)], fill=(18, 12, 18, 255), width=2)
    d.line([(312, 336), (308, 330)], fill=(18, 12, 18, 255))
    d.line([(312, 336), (316, 330)], fill=(18, 12, 18, 255))
    img = grade(frame_from_world(w, Cam(236, 240, 244, 240), p), sat=0.62, shadow=(20, 12, 30), light=(255, 186, 120))
    reeds(img, T)
    return img


STARS = [(np.random.default_rng(91 + i).uniform(0, 360), np.random.default_rng(191 + i).uniform(0, 300),
          np.random.default_rng(291 + i).uniform(0.3, 1.0)) for i in range(420)]


def s6(t, p):                                                    # stars over a still lake, then first light
    T = 10 + t
    w = NIGHT.render(T)
    d = ImageDraw.Draw(w, "RGBA")
    for i, (x, y, b) in enumerate(STARS):                        # star field + a soft Milky Way band
        band = np.exp(-((y - (300 - x * 0.75)) / 40) ** 2)
        k = b * (0.75 + 0.25 * np.sin(T * (2 + i % 5) + i))
        if np.random.default_rng(i).random() < 0.35 + 0.65 * band:
            c = int(150 + 105 * k)
            d.point((x, y), fill=(c, c, min(255, c + 16), 255))
    for i in range(160):
        rng = np.random.default_rng(500 + i)
        x = rng.uniform(0, 360)
        y = 300 - x * 0.75 + rng.normal(0, 18)
        if 0 < y < 316:
            d.point((x, y), fill=(150, 150, 190, 90))
    hxy = angler(w, "cal_idle", 180, 360, 346, t=T, col=(8, 10, 18), rim=(150, 176, 226))
    rod(w, hxy, 76, 50, 1, col=(8, 10, 18), rim=(150, 176, 226))
    if t > 2.3:                                                   # the first light that becomes S1's dawn
        u = ease((t - 2.3) / 0.7)
        ov = Image.new("RGBA", w.size)
        ImageDraw.Draw(ov).rectangle([0, 0, w.width, 318], fill=(150, 80, 96, int(70 * u)))
        a_ = np.array(ov)
        a_[..., 3] = (a_[..., 3] * np.clip((np.arange(w.height)[:, None] - 120) / 200, 0, 1)).astype(np.uint8)
        w.alpha_composite(Image.fromarray(a_))
    img = grade(frame_from_world(w, Cam(180, 240, 186, 240), p), sat=0.5, shadow=(6, 10, 22), light=(170, 196, 226), amt=0.4)
    reeds(img, T)
    return img


SHOTS = [Shot(2.0, s1), Shot(2.0, s2), Shot(2.0, s3), Shot(2.0, s4), Shot(2.0, s5), Shot(3.0, s6)]
STARTS = [0, 2, 4, 6, 8, 10]

if __name__ == "__main__":
    if FRAMES:
        os.makedirs("/tmp/v2", exist_ok=True)
        for T in [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]:
            i = max(k for k, s0 in enumerate(STARTS) if T >= s0)
            tl = T - STARTS[i]
            finish(SHOTS[i].draw(tl, tl / SHOTS[i].seconds)).save(f"/tmp/v2/fc_{T:05.2f}.png")
        sys.exit()
    import feels as V1                                             # same nature bed + original cue as V1
    nat, mus = V1.nature(), V1.music()
    base = os.path.join(OUT, "_crew_video.mp4")
    render(SHOTS, base, nat)
    for name, mix, lufs in [("V2", nat + mus, -14), ("V2_NO_MUSIC", nat, -18)]:
        wav = os.path.join(OUT, f"_{name}.wav")
        V1.write_wav(wav, mix)
        V1.loud_mux(base, wav, os.path.join(OUT, f"FISHWAY_WHAT_FISHING_FEELS_LIKE_{name}.mp4"), lufs)
        os.remove(wav)
    os.remove(base)
    finish(s1(1.0, 0.5)).save(os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_V2_COVER.jpg"), quality=94)
    print("done")
