"""FISHWAY - What Fishing Feels Like EP03 'The One That Got Away' - opening footage / EP02 teaser.

A close rod-and-line shot (2x pixel canvas, 270x480 -> 540x960 native): calm drift, the rod suddenly
loads and bucks, drag screams, the line goes slack and the rod springs back. Ends as Brody's hand
comes off the rod - cut before the reaction (EP03 picks it up from here).

  frame(t, show_face=True) -> RGBA 540x960 native frame, 0 <= t <= 2.6
  sound(sr) -> float32 mono, 2.6 s, the matching rod/line/reel effects
  python3 reels/feels_ep03/teaser.py   renders library/reels/feels_ep03/FISHWAY_EP03_TEASER_FOOTAGE.mp4
"""
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "reels", "feels_anim"))
import vista as V
import actlib as A
import expanded as X

LW, LH = 270, 480
W, H = 540, 960
LEN = 2.6
T_HIT, T_SLACK = 0.62, 1.72
YELLOW = (236, 170, 40)


@lru_cache(None)
def backdrop():
    a = V.grad(LW, LH, [(0, (172, 190, 200)), (0.22, (200, 208, 206)), (0.26, (70, 92, 70)), (0.40, (84, 104, 78)), (0.42, (78, 112, 118)),
                        (1, (46, 80, 88))])
    img = V.to_img(a).convert("RGBA")
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(31)
    for i in range(60):                                                    # far bank, out of focus
        x, y, r = rng.uniform(0, LW), rng.uniform(70, 200), rng.uniform(8, 24)
        d.ellipse([x - r, y - r, x + r, y + r], fill=[(64, 88, 64), (82, 104, 74), (56, 76, 58)][i % 3])
    return img


def ease_(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def bend_at(t):
    if t < T_HIT:
        return 0.04 * np.sin(t * 3)
    if t < T_SLACK:
        load = min(1.0, (t - T_HIT) / 0.1)
        return load * (0.85 + 0.12 * np.sin((t - T_HIT) * 19) + 0.05 * np.sin((t - T_HIT) * 43))
    u = t - T_SLACK
    return 0.9 * np.exp(-u * 5.5) * np.cos(u * 26)                         # springs back past straight and settles


def rod_points(t, base=(62, 404), ang=np.radians(-64), L=318):
    b = bend_at(t)
    ca, sa = np.cos(ang), np.sin(ang)
    nx, ny = 0.55, 0.83                                                    # the load pulls the tip down toward the water
    pts = []
    for s in np.linspace(0, 1, 30):
        off = b * L * 0.55 * s ** 2.2
        pts.append((base[0] + ca * L * s + nx * off, base[1] + sa * L * s + ny * off))
    return pts, b


def frame(t, show_face=True):
    img = backdrop().copy()
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(14):                                                    # current glints
        y = 210 + k * 19
        gx = (k * 37 + t * (22 + k * 3)) % (LW + 30) - 15
        d.line([(gx, y), (gx + 10 + k % 3 * 4, y)], fill=(214, 232, 230, 150))
    shake = 0.0
    if T_HIT <= t < T_SLACK:
        shake = 1.6 * (1 - (t - T_HIT) / (T_SLACK - T_HIT) * 0.5)
    sx = int(round(np.sin(t * 61) * shake))
    sy = int(round(np.cos(t * 47) * shake))
    pts, b = rod_points(t)
    pts = [(x + sx, y + sy) for x, y in pts]
    tip = pts[-1]
    entry = (200, 336)                                                     # where the line meets the water
    lay = Image.new("RGBA", img.size)
    ld = ImageDraw.Draw(lay)
    if t < T_HIT:                                                          # a gentle bow down to the drifting float
        ln = [((1 - u) * tip[0] + u * entry[0], (1 - u) * tip[1] + u * entry[1] + np.sin(np.pi * u) * 10) for u in np.linspace(0, 1, 16)]
        ld.line(ln, fill=(250, 246, 236, 190))
    elif t < T_SLACK:                                                      # bar-tight and humming
        vib = np.sin(t * 90) * 1.2
        ex = entry[0] + 30 * np.sin((t - T_HIT) * 3)
        ld.line([tip, (ex + vib, entry[1] + 6)], fill=(255, 252, 244, 255))
        rr = np.random.default_rng(int(t * 30))
        for k in range(12):                                                # spray off the line
            q = rr.random()
            ld.point((tip[0] + (ex - tip[0]) * q + rr.normal(0, 2), tip[1] + (entry[1] - tip[1]) * q + rr.normal(0, 2)), fill=(255, 255, 255, 200))
        ld.ellipse([ex - 14, entry[1] + 2, ex + 14, entry[1] + 10], outline=(240, 248, 248, 220))
    else:                                                                  # slack: the line falls in loose curls
        u0 = t - T_SLACK
        fall = min(1.0, u0 / 0.5)
        ln = []
        for u in np.linspace(0, 1, 40):
            x = tip[0] + (entry[0] + 20 - tip[0]) * u + np.sin(u * 18 + u0 * 6) * 8 * fall * u
            y = tip[1] + (entry[1] - tip[1]) * u + np.sin(np.pi * u) * 70 * fall
            ln.append((x, y))
        ld.line(ln, fill=(250, 246, 236, 200))
        age = u0 / 0.8
        if age < 1:
            r = 8 + age * 40
            ld.ellipse([entry[0] + 20 - r, entry[1] + 4 - r * 0.25, entry[0] + 20 + r, entry[1] + 4 + r * 0.25], outline=(240, 248, 248, int(200 * (1 - age))))
    img.alpha_composite(lay)
    for i in range(len(pts) - 1):                                          # the blank, thick at the butt
        w = max(1, int(round(6 - 5 * i / 29)))
        d.line([pts[i], pts[i + 1]], fill=(20, 18, 20, 255), width=w)
    d.line(pts[1:18], fill=(140, 132, 126, 255))
    for i in (6, 11, 16, 21, 25, 28):                                      # guides
        x, y = pts[i]
        d.ellipse([x - 2, y - 2, x + 2, y + 2], outline=(170, 170, 176, 255))
    gx0, gy0 = pts[0]
    d.line([pts[0], pts[3]], fill=(126, 88, 60, 255), width=8)            # cork grip
    rx, ry = pts[2][0] + 6, pts[2][1] + 12                                 # spinning reel under the rod
    d.rectangle([rx - 2, ry - 10, rx + 3, ry], fill=(36, 36, 40, 255))
    d.ellipse([rx - 14, ry, rx + 14, ry + 22], fill=(64, 66, 74, 255), outline=(18, 18, 22, 255))
    d.ellipse([rx - 8, ry + 5, rx + 8, ry + 17], fill=(212, 218, 222, 255), outline=(18, 18, 22, 255))
    spin = (t * 40) if T_HIT <= t < T_SLACK else t * 0.5                   # drag spinning the spool
    for k in range(3):
        a = spin + k * 2.09
        d.point((rx + np.cos(a) * 6, ry + 11 + np.sin(a) * 4), fill=(60, 60, 66, 255))
    tight = 1.0 if T_HIT <= t < T_SLACK else 0.0
    recoil = 6 * np.exp(-(t - T_SLACK) * 8) if t >= T_SLACK else 0.0
    hx, hy = pts[4][0] + 2 - recoil, pts[4][1] + 4 + recoil
    lift = ease_((t - 2.12) / 0.4)                                         # his hand comes off the rod...
    hx, hy = hx + 30 * lift, hy - 105 * lift
    X.hand_lr(d, hx, hy, side=-1, pinch=(0.4 + 0.6 * tight) * (1 - lift), sleeve=YELLOW, from_xy=(hx + 70 - 20 * lift, LH + 20), k=1.6)
    lhx, lhy = gx0 + 2, gy0 + 8 + recoil
    X.hand_lr(d, lhx, lhy, side=1, pinch=0.8, sleeve=YELLOW, from_xy=(lhx - 30, LH + 30), k=1.6)
    out = img.resize((W, H), Image.NEAREST)
    if False and show_face and t > 2.25:                                             # Brody starts to turn in... cut.
        b_ = A.sprite("brody_bust_neutral")
        b_ = b_.resize((b_.width * 4, b_.height * 4), Image.NEAREST)
        q = min(1.0, (t - 2.25) / 0.35)
        out.alpha_composite(b_, (int(W - b_.width * 0.45 * q), 300))
    return out


def sound(sr):
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    n = int(LEN * sr)
    au = np.zeros(n, np.float32)
    au += F1.river(n, 41, 0.7) * 0.12
    tt = np.arange(n) / sr
    i0, i1 = int(T_HIT * sr), int(T_SLACK * sr)
    clicks = np.zeros(n, np.float32)                                       # drag: fast clicking ratchet
    rate = 34
    for k in range(int((T_SLACK - T_HIT) * rate)):
        at = int((T_HIT + k / rate + 0.004 * np.sin(k)) * sr)
        m = int(0.006 * sr)
        clicks[at:at + m] += F1._noise(m, 200 + k) * np.exp(-np.arange(m) / sr * 900) * 0.35
    au += clicks
    m = int(0.35 * sr)                                                     # the rod loading: a woody creak + swish
    sw = F1._noise(m, 210)
    sw = (sw - F1.fast_lp(sw, 3)) * np.exp(-np.arange(m) / sr * 7) * 0.4
    F1.place(au, sw, T_HIT - 0.02)
    hum = np.sin(2 * np.pi * 180 * tt) * 0.02 * ((tt > T_HIT) & (tt < T_SLACK))
    au += hum.astype(np.float32)
    m = int(0.25 * sr)                                                     # the line letting go: a dry tick and a whip
    tk = F1._noise(m, 220)
    F1.place(au, (tk - F1.fast_lp(tk, 6)) * np.exp(-np.arange(m) / sr * 30) * 0.5, T_SLACK)
    m = int(0.5 * sr)
    sp = F1._noise(m, 230)
    F1.place(au, F1.fast_lp(sp, 5) * np.exp(-np.arange(m) / sr * 7) * 0.3, T_SLACK + 0.05)   # splash
    return au


if __name__ == "__main__":
    out = os.path.join(ROOT, "library", "reels", "feels_ep03")
    os.makedirs(out, exist_ok=True)
    vid = os.path.join(out, "_t.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}", "-r", "30",
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", vid], stdin=subprocess.PIPE)
    for k in range(int(LEN * 30)):
        p.stdin.write(frame(k / 30).convert("RGB").resize((W * 2, H * 2), Image.NEAREST).tobytes())
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    wav = os.path.join(out, "_t.wav")
    F1.write_wav(wav, sound(F1.SR))
    F1.loud_mux(vid, wav, os.path.join(out, "FISHWAY_EP03_TEASER_FOOTAGE.mp4"), -16)
    os.remove(vid); os.remove(wav)
    print("done")
