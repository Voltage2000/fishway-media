"""V3 foreground: transparent 1080x1920 - bolder cream type, heavier line steelhead and a
designed river emblem, plus the official FISHWAY wordmark. One line weight throughout.

python3 graphic_v3.py -> FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V3.png
Move things with LAYOUT; LINE sets every stroke; TEXT_PX / TRACK set the type.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator

from graphic_v2 import wordmark          # official logo letters, keyed (unchanged)

HERE = os.path.dirname(os.path.abspath(__file__))
COPY_TOP = ["NOT EVERY SUCCESSFUL FISHING", "TRIP ENDS WITH A FISH."]
COPY_BOTTOM = ["SOMETIMES, YOU FIND EXACTLY", "WHAT YOU NEEDED."]
CREAM = (246, 236, 216, 255)
W, H, S = 1080, 1920, 3
LINE = 7
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
TEXT_PX, TRACK, LEAD = 48, 0.03, 66
LAYOUT = dict(t1=330, fish_cx=540, fish_cy=610, fish_len=560, t2=790, river_cy=1150, mark=1440)


# ------------------------------------------------------------------ drawing helpers
def P(x, y):
    return (x * S, y * S)


def stroke(d, pts, width=LINE):
    pts = [P(x, y) for x, y in pts]
    d.line(pts, fill=CREAM, width=int(width * S), joint="curve")
    r = width * S / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=CREAM)


def bez(*pts, n=48):
    pts = [np.array(p, float) for p in pts]
    out = []
    for u in np.linspace(0, 1, n):
        q = pts
        while len(q) > 1:
            q = [(1 - u) * a + u * b for a, b in zip(q, q[1:])]
        out.append(tuple(q[0]))
    return out


def dot(d, x, y, r):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=CREAM)


def text(d, cx, y, s):
    f = ImageFont.truetype(FONT, TEXT_PX * S)
    ws = [f.getlength(c) for c in s]
    gap = TRACK * TEXT_PX * S
    x = cx * S - (sum(ws) + gap * (len(s) - 1)) / 2
    for c, w in zip(s, ws):
        d.text((x, y * S), c, font=f, fill=CREAM)
        x += w + gap


# ------------------------------------------------------------------ steelhead
def steelhead(d, cx, cy, L):
    """Side view, head left. Body from a smooth depth profile (deepest ~1/3 back, slim caudal
    peduncle), slightly forked tail, dorsal, adipose, pectoral, pelvic, anal, gill cover,
    eye, mouth, lateral line and a scatter of spots on the back and tail."""
    x0 = cx - L / 2
    X = lambda u: x0 + u * L
    # upper / lower body profile (fraction of L above / below the mid line), u = 0 snout .. 0.80 peduncle
    uu = [0.0, 0.03, 0.08, 0.16, 0.30, 0.45, 0.60, 0.72, 0.80]
    up = PchipInterpolator(uu, [0.000, 0.040, 0.075, 0.105, 0.120, 0.112, 0.085, 0.058, 0.048])
    dn = PchipInterpolator(uu, [0.000, 0.030, 0.062, 0.090, 0.108, 0.100, 0.075, 0.052, 0.044])
    us = np.linspace(0, 0.80, 120)
    top = [(X(u), cy - up(u) * L) for u in us]
    bot = [(X(u), cy + dn(u) * L) for u in us]
    stroke(d, top[::-1] + bot[1:])                                       # body outline (snout is the join)
    # tail: from the peduncle, out to two lobes, slight fork
    pt, pb = top[-1], bot[-1]
    lob_t, lob_b, notch = (X(0.99), cy - 0.150 * L), (X(0.99), cy + 0.140 * L), (X(0.945), cy)
    stroke(d, bez(pt, (X(0.88), cy - 0.075 * L), lob_t))
    stroke(d, bez(lob_t, (X(0.955), cy - 0.06 * L), notch) + bez(notch, (X(0.955), cy + 0.06 * L), lob_b)[1:])
    stroke(d, bez(lob_b, (X(0.88), cy + 0.072 * L), pb))
    # dorsal fin (between u 0.36 and 0.50)
    a, b = (X(0.36), cy - up(0.36) * L), (X(0.50), cy - up(0.50) * L)
    stroke(d, bez(a, (X(0.40), cy - 0.20 * L), (X(0.47), cy - 0.205 * L)) + bez((X(0.47), cy - 0.205 * L), (X(0.49), cy - 0.16 * L), b)[1:])
    # adipose
    a, b = (X(0.68), cy - up(0.68) * L), (X(0.735), cy - up(0.735) * L)
    stroke(d, bez(a, (X(0.70), cy - 0.105 * L), b))
    # pectoral (just behind the gill, hanging below the belly)
    a, b = (X(0.20), cy + dn(0.20) * L), (X(0.245), cy + dn(0.245) * L)
    stroke(d, bez(a, (X(0.225), cy + 0.15 * L), (X(0.285), cy + 0.155 * L)) + bez((X(0.285), cy + 0.155 * L), (X(0.27), cy + 0.12 * L), b)[1:])
    # pelvic (below the dorsal)
    a, b = (X(0.44), cy + dn(0.44) * L), (X(0.50), cy + dn(0.50) * L)
    stroke(d, bez(a, (X(0.47), cy + 0.17 * L), (X(0.52), cy + 0.16 * L)) + bez((X(0.52), cy + 0.16 * L), (X(0.51), cy + 0.12 * L), b)[1:])
    # anal fin
    a, b = (X(0.62), cy + dn(0.62) * L), (X(0.70), cy + dn(0.70) * L)
    stroke(d, bez(a, (X(0.65), cy + 0.15 * L), (X(0.71), cy + 0.13 * L)) + bez((X(0.71), cy + 0.13 * L), (X(0.705), cy + 0.09 * L), b)[1:])
    # gill cover
    stroke(d, bez((X(0.165), cy - 0.085 * L), (X(0.205), cy - 0.01 * L), (X(0.17), cy + 0.082 * L)))
    # mouth and eye
    stroke(d, bez((X(0.004), cy + 0.004 * L), (X(0.045), cy + 0.012 * L), (X(0.085), cy + 0.026 * L)))
    dot(d, X(0.065), cy - 0.028 * L, LINE * 1.05)
    # lateral line (thinner)
    stroke(d, [(X(u), cy - 0.006 * L + 0.012 * L * np.sin(u * 3)) for u in np.linspace(0.21, 0.78, 40)], width=LINE * 0.55)
    # spots: back above the lateral line, and on the tail
    rng = np.random.default_rng(4)
    for _ in range(34):
        u = rng.uniform(0.26, 0.70)
        v = rng.uniform(0.045, max(0.05, float(up(u)) - 0.024))
        dot(d, X(u), cy - v * L, LINE * 0.42)
    for _ in range(10):
        dot(d, X(rng.uniform(0.86, 0.95)), cy + rng.uniform(-0.09, 0.09) * L, LINE * 0.42)


# ------------------------------------------------------------------ river emblem
def river(img, cx, cy, R=205):
    """Round emblem (like an outdoor-brand badge, no text): a circle frame holding the evening
    sun, a Southern Ontario treeline (pines and rounded hardwoods), and a river winding toward
    the viewer with three flow lines. Everything inside is clipped cleanly to the circle."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    hz = cy + 10                                                            # horizon
    # sun, sitting low above the trees
    r = 34
    stroke(d, [(cx + np.cos(a) * r, hz - 70 - np.sin(a) * r) for a in np.linspace(0, 2 * np.pi, 80)])
    # treeline: pines and rounded hardwoods, taller toward the frame; left half mirrored for balance
    rng = np.random.default_rng(3)
    seq = ["pine", "round", "pine", "pine", "round", "pine", "round"]          # outside -> centre
    half_pts, x, k = [], cx - R - 10, 0
    while x < cx - 80:
        kind = seq[k % len(seq)]; k += 1
        edge = min(1, abs(x - cx) / R)
        h = (38 + 30 * edge) * (1.0 if kind == "pine" else 0.60) * rng.uniform(0.94, 1.06)
        bw = h * 0.80 if kind == "pine" else h * 1.55
        if kind == "pine":
            half_pts += bez((x, hz), (x + bw * 0.40, hz - h * 0.5), (x + bw * 0.5, hz - h), n=10)
            half_pts += bez((x + bw * 0.5, hz - h), (x + bw * 0.60, hz - h * 0.5), (x + bw, hz), n=10)[1:]
        else:
            half_pts += bez((x, hz), (x - bw * 0.04, hz - h * 1.33), (x + bw * 1.04, hz - h * 1.33), (x + bw, hz), n=22)[1:]
        x += bw
    half_pts.append((cx - 28, hz))
    stroke(d, half_pts)
    stroke(d, [(2 * cx - px, py) for px, py in half_pts])
    # river banks: leave the horizon close together and wind down to the front of the frame
    left = bez((cx - 28, hz), (cx - 90, hz + 50), (cx + 30, hz + 110), (cx - 140, hz + R + 20), n=90)
    right = bez((cx + 28, hz), (cx - 40, hz + 50), (cx + 150, hz + 110), (cx + 130, hz + R + 20), n=90)
    stroke(d, left)
    stroke(d, right)
    # flow lines, centred in the channel, longer as they come closer
    for f, ln in [(0.22, 18), (0.45, 34), (0.70, 54)]:
        i = int(f * 89)
        y = left[i][1]
        j = int(np.argmin([abs(p[1] - y) for p in right]))
        mx = (left[i][0] + right[j][0]) / 2
        stroke(d, bez((mx - ln / 2, y + 2), (mx, y - 4), (mx + ln / 2, y + 2), n=14))
    # clip to the circle, then draw the frame
    m = Image.new("L", img.size, 0)
    ri = R - LINE * 0.5
    ImageDraw.Draw(m).ellipse([(cx - ri) * S, (cy - ri) * S, (cx + ri) * S, (cy + ri) * S], fill=255)
    layer.putalpha(Image.fromarray(np.minimum(np.asarray(layer.getchannel("A")), np.asarray(m))))
    img.alpha_composite(layer)
    d = ImageDraw.Draw(img)
    stroke(d, [(cx + np.cos(a) * R, cy + np.sin(a) * R) for a in np.linspace(0, 2 * np.pi, 160)])


def build():
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    text(d, W / 2, LAYOUT["t1"], COPY_TOP[0])
    text(d, W / 2, LAYOUT["t1"] + LEAD, COPY_TOP[1])
    steelhead(d, LAYOUT["fish_cx"], LAYOUT["fish_cy"], LAYOUT["fish_len"])
    text(d, W / 2, LAYOUT["t2"], COPY_BOTTOM[0])
    text(d, W / 2, LAYOUT["t2"] + LEAD, COPY_BOTTOM[1])
    river(img, W / 2, LAYOUT["river_cy"])
    out = img.resize((W, H), Image.LANCZOS)
    wm = wordmark(40)
    out.alpha_composite(wm, (W // 2 - wm.width // 2, LAYOUT["mark"]))
    path = os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V3.png")
    out.save(path)
    return path


if __name__ == "__main__":
    print(build())
