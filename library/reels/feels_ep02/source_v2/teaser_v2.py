"""FISHWAY - What Fishing Feels Like EP03 'The One That Got Away' - opening footage V2 (EP02 V2 teaser).

First-person on the Humber at Old Mill (same location as EP02): articulated arms (tools/fparm.py), a float rod
that loads under a running fish, bucks, goes slack and springs back. The line leaves the spinning reel's spool,
runs through every guide to the tip-top and out to the water. Cut before the reaction.

  frame(t) -> RGBA 540x960 native frame, 0 <= t <= LEN
  sound(sr) -> float32 mono, LEN s (same timings as V1: reel, drag, rod tension, slack)
  python3 reels/feels_ep03/teaser_v2.py   renders library/reels/feels_ep03/FISHWAY_EP03_TEASER_FOOTAGE_V2.mp4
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
sys.path.insert(0, HERE)
import vista as V
import ontario as O
import fparm as FA
from fwworld import Camera
import teaser as T1                                   # V1: timings and sound are kept

W, H = 540, 960
LEN, T_HIT, T_SLACK = T1.LEN, T1.T_HIT, T1.T_SLACK
WORLD = O.HumberWorld()
BLANK, BLANK_L = (30, 26, 28), (96, 88, 90)
CORK = (196, 160, 110)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


bend_at = T1.bend_at


def lift_at(t):
    """Rod angle change: the hookset lifts the rod; after the slack it drops a little."""
    if t < T_HIT:
        return 0.0
    if t < T_SLACK:
        return ease((t - T_HIT) / 0.18) * 0.16
    return 0.16 - 0.1 * ease((t - T_SLACK) / 0.3)


def recoil_at(t):
    """Hands jerk back toward the body when the line parts, then settle."""
    if t < T_SLACK:
        return 0.0
    u = t - T_SLACK
    return 22 * np.exp(-u * 6) * np.cos(u * 14) if u > 0 else 0


WATER_PT = (124, 452)                                     # where the line enters the water (fish below)


def rod_geom(t):
    """Returns blank points (s from butt to tip), the perpendicular, and guide positions."""
    base = np.array([346.0, 1000.0 + recoil_at(t) * 0.6])
    ang = np.radians(-108) - lift_at(t)                   # pointing up and to the left, away from the camera
    L = 860.0
    d = np.array([np.cos(ang), np.sin(ang)])
    to_line = np.array(WATER_PT) - (base + d * L)
    perp = np.array([-d[1], d[0]])
    if np.dot(perp, to_line) < 0:
        perp = -perp
    b = bend_at(t)
    pts = []
    for s in np.linspace(0, 1, 60):
        off = b * L * 0.33 * s ** 2.2
        along = L * (s - 0.3 * s * s) / 0.7 * (1 - 0.18 * abs(b) * s ** 2)   # foreshortened: the far blank is compressed
        pts.append(base + d * along + perp * off)
    return np.array(pts), d, perp


GUIDES = [0.34, 0.46, 0.57, 0.66, 0.74, 0.81, 0.87, 0.92, 0.96, 1.0]


def draw_rod(img, t):
    pts, d, perp = rod_geom(t)
    dr = ImageDraw.Draw(img)
    n = len(pts)
    idx = lambda s: min(n - 1, int(round(s * (n - 1))))
    # line: spool -> guides (hanging under the blank) -> tip -> water
    reel_c = pts[idx(0.15)] - perp * 0 + np.array([0, 0]) + (pts[idx(0.15)] - pts[idx(0.14)]) * 0
    down = np.array([d[1], -d[0]]) if d[1] * 0 + 1 else None
    side = np.array([d[1], -d[0]])                                      # guides and reel hang on the underside (screen-left)
    spool = pts[idx(0.15)] + side * 30
    gp = [pts[idx(s)] + side * (9 - 6 * s) for s in GUIDES]
    line = [spool] + gp
    lay = Image.new("RGBA", img.size)
    ld = ImageDraw.Draw(lay)
    ld.line([tuple(p) for p in line], fill=(245, 242, 232, 210), width=1)
    tip = gp[-1]
    if t < T_SLACK:
        tight = ease((t - T_HIT) / 0.08) if t >= T_HIT else 0.0
        mid = (tip + np.array(WATER_PT)) / 2 + np.array([0, 40 * (1 - tight)])
        lp = [tuple(tip + (np.array(WATER_PT) - tip) * u + (mid - (tip + np.array(WATER_PT)) / 2) * 4 * u * (1 - u))
              for u in np.linspace(0, 1, 24)]
        ld.line(lp, fill=(245, 242, 232, 230 if tight > 0.5 else 170), width=1)
    else:                                                               # slack: the line falls in curls
        u = t - T_SLACK
        lp = []
        for k, s in enumerate(np.linspace(0, 1, 40)):
            x = tip[0] + (WATER_PT[0] - tip[0] + 30) * s + np.sin(s * 9 + u * 3) * 16 * s * min(1, u * 3)
            y = tip[1] + (WATER_PT[1] + 120 - tip[1]) * s + 260 * s * (1 - s) * min(1, u * 2.5)
            lp.append((x, y))
        ld.line(lp, fill=(245, 242, 232, 170), width=1)
    img.alpha_composite(lay)
    # blank: tapered, highlighted
    for i in range(n - 1):
        s = i / (n - 1)
        wdt = max(1, int(round(11 - 10 * s ** 0.6)))
        dr.line([tuple(pts[i]), tuple(pts[i + 1])], fill=BLANK, width=wdt)
        if wdt >= 3:
            dr.line([tuple(pts[i] - perp * wdt * 0.25), tuple(pts[i + 1] - perp * wdt * 0.25)], fill=BLANK_L, width=1)
    for s, g in zip(GUIDES, gp):                                        # guides: feet on the blank, ring round the line
        r = max(1.5, 5 - 3.5 * s)
        foot = pts[idx(s)]
        dr.line([tuple(foot), tuple(g)], fill=(150, 150, 156), width=1)
        dr.ellipse([g[0] - r, g[1] - r, g[0] + r, g[1] + r], outline=(186, 186, 192))
    # cork grips (fore grip at the reel seat, rear grip at the butt)
    for s0, s1 in ((0.0, 0.1), (0.17, 0.27)):
        a, b = pts[idx(s0)], pts[idx(s1)]
        dr.line([tuple(a), tuple(b)], fill=(90, 70, 50), width=22)
        dr.line([tuple(a), tuple(b)], fill=CORK, width=19)
        dr.line([tuple(a - perp * 5), tuple(b - perp * 5)], fill=(226, 196, 150), width=3)
        for k in range(6):
            c = a + (b - a) * (k + 0.5) / 6
            dr.point(tuple(c + perp * 3), fill=(150, 116, 80))
    # spinning reel under the seat: stem, body, spool (turning when the drag gives line), bail
    seat = pts[idx(0.14)]
    body = seat + side * 22
    dr.line([tuple(seat), tuple(body)], fill=(40, 40, 46), width=5)
    dr.ellipse([body[0] - 15, body[1] - 12, body[0] + 15, body[1] + 12], fill=(48, 48, 56), outline=(14, 14, 18))
    sp = spool
    dr.ellipse([sp[0] - 12, sp[1] - 9, sp[0] + 12, sp[1] + 9], fill=(214, 120, 40), outline=(14, 14, 18))
    spin = (t - T_HIT) * 40 if T_HIT < t < T_SLACK else 0.0
    for k in range(3):
        a = spin + k * 2.1
        dr.line([tuple(sp), (sp[0] + np.cos(a) * 9, sp[1] + np.sin(a) * 6)], fill=(250, 200, 120))
    dr.arc([sp[0] - 16, sp[1] - 13, sp[0] + 16, sp[1] + 13], 200, 340, fill=(200, 200, 206), width=2)
    return pts, perp, idx, tip


def frame(t):
    sway = np.sin(t * 1.3) * 0.15
    cam = Camera(x=10.4 + sway * 0.1, z=12.5, h=1.6, f=340, hor=300 + int(4 * np.sin(t * 1.1)))
    img = WORLD.render(cam, 4.0 + t, "morning")
    d = ImageDraw.Draw(lay_w := Image.new("RGBA", img.size))
    # where the line cuts the water: a wake while the fish runs, rings after it's gone
    wx, wy = WATER_PT
    if T_HIT <= t < T_SLACK:
        for k in range(10):
            u = (t * 2.3 + k / 10) % 1
            d.line([(wx - 4 - u * 30, wy + 2 + u * 4), (wx - 4 - u * 46, wy + 3 + u * 6)], fill=(236, 244, 240, int(200 * (1 - u))))
        rng = np.random.default_rng(int(t * 30))
        for k in range(12):
            d.point((wx + rng.uniform(-10, 10), wy - rng.uniform(0, 12)), fill=(250, 252, 250, 230))
    elif t >= T_SLACK:
        u = t - T_SLACK
        for k in range(2):
            r = 6 + (u + k * 0.25) * 60
            d.ellipse([wx - r, wy - r * 0.22, wx + r, wy + r * 0.22], outline=(236, 244, 240, int(max(0, 200 * (1 - u / 0.9)))))
    img.alpha_composite(lay_w)
    pts, perp, idx, tip = draw_rod(img, t)
    rc = recoil_at(t)
    # left hand on the rear grip (lower), right hand round the fore grip with the reel stem between the fingers
    lh = pts[idx(0.06)] + np.array([0, rc * 0.5])
    rh = pts[idx(0.215)] + np.array([0, rc])
    FA.arm_to(img, (-200, 1300), lh, 330, 280, (110, 86, 58), FA.BRODY, side=1, grip="rod", light_side=1, wrist=0.0, reach=0.55)
    FA.arm_to(img, (760, 1200), rh, 330, 280, (110, 86, 58), FA.BRODY, side=-1, grip="rod", light_side=-1, wrist=0.0, reach=0.55)
    return img


sound = T1.sound


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels_anim"))
    import poc02 as P2
    from crewlook import grade
    out = os.path.join(ROOT, "library", "reels", "feels_ep03")
    os.makedirs(out, exist_ok=True)
    if "--still" in sys.argv:
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            P2.finish(grade(frame(T), sat=0.95, shadow=(24, 30, 34), light=(230, 236, 236), amt=0.1, levels=40)).resize((W, H), Image.NEAREST).save(f"/tmp/e2/tz_{T:.2f}.png")
        sys.exit()
    base = os.path.join(out, "_tz.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}", "-r", "30",
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", base], stdin=subprocess.PIPE)
    for k in range(int(LEN * 30)):
        im = grade(frame(k / 30), sat=0.95, shadow=(24, 30, 34), light=(230, 236, 236), amt=0.1, levels=40)
        p.stdin.write(P2.finish(im).tobytes())
    p.stdin.close(); p.wait()
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as F1
    wav = os.path.join(out, "_tz.wav")
    F1.write_wav(wav, sound(F1.SR))
    F1.loud_mux(base, wav, os.path.join(out, "FISHWAY_EP03_TEASER_FOOTAGE_V2.mp4"), -16)
    os.remove(wav); os.remove(base)
    print("done")
