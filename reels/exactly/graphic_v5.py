"""V5 foreground: the V4 graphic (same type, same cream line work), now COLOURED: the steelhead
and the landscape get solid fills in a muted sunset palette so they stand out against the
scene. The cream outlines are drawn on top of the fills, unchanged.

python3 graphic_v5.py -> FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V5.png
Colours live in PAL.
"""
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator

import graphic_v3 as G
import graphic_v4 as G4
from graphic_v3 import bez, S, W, H, LINE

HERE = G.HERE
L4 = G4.LAYOUT
PAL = dict(
    fish_back=(92, 112, 102), fish_belly=(222, 224, 218), fish_band=(222, 124, 136),
    fish_fin=(150, 146, 138), fish_spot=(42, 50, 46),
    sun=(246, 172, 100), mtn_back=(128, 94, 132), mtn_front=(92, 74, 114),
    trees=(46, 70, 62), ground=(70, 86, 64), river=(98, 138, 168))


def poly(d, pts, col):
    d.polygon([(x * S, y * S) for x, y in pts], fill=col + (255,))


# ------------------------------------------------------------------ steelhead fills
def fish_fill(img, cx, cy, L):
    """Same geometry as graphic_v3.steelhead: fins, tail, then the body with a back-to-belly
    gradient and the pink band along the lateral line."""
    d = ImageDraw.Draw(img)
    x0 = cx - L / 2
    X = lambda u: x0 + u * L
    uu = [0.0, 0.03, 0.08, 0.16, 0.30, 0.45, 0.60, 0.72, 0.80]
    up = PchipInterpolator(uu, [0.000, 0.040, 0.075, 0.105, 0.120, 0.112, 0.085, 0.058, 0.048])
    dn = PchipInterpolator(uu, [0.000, 0.030, 0.062, 0.090, 0.108, 0.100, 0.075, 0.052, 0.044])
    fin = PAL["fish_fin"]
    # fins (their chord sits inside the body, so the body fill tidies the join)
    poly(d, bez((X(0.36), cy - up(0.36) * L), (X(0.40), cy - 0.20 * L), (X(0.47), cy - 0.205 * L))
         + bez((X(0.47), cy - 0.205 * L), (X(0.49), cy - 0.16 * L), (X(0.50), cy - up(0.50) * L)), fin)
    poly(d, bez((X(0.68), cy - up(0.68) * L), (X(0.70), cy - 0.105 * L), (X(0.735), cy - up(0.735) * L)), fin)
    poly(d, bez((X(0.20), cy + dn(0.20) * L), (X(0.225), cy + 0.15 * L), (X(0.285), cy + 0.155 * L))
         + bez((X(0.285), cy + 0.155 * L), (X(0.27), cy + 0.12 * L), (X(0.245), cy + dn(0.245) * L)), fin)
    poly(d, bez((X(0.44), cy + dn(0.44) * L), (X(0.47), cy + 0.17 * L), (X(0.52), cy + 0.16 * L))
         + bez((X(0.52), cy + 0.16 * L), (X(0.51), cy + 0.12 * L), (X(0.50), cy + dn(0.50) * L)), fin)
    poly(d, bez((X(0.62), cy + dn(0.62) * L), (X(0.65), cy + 0.15 * L), (X(0.71), cy + 0.13 * L))
         + bez((X(0.71), cy + 0.13 * L), (X(0.705), cy + 0.09 * L), (X(0.70), cy + dn(0.70) * L)), fin)
    # body + tail mask, coloured by height
    us = np.linspace(0, 0.80, 120)
    top = [(X(u), cy - up(u) * L) for u in us]
    bot = [(X(u), cy + dn(u) * L) for u in us]
    pt, pb = top[-1], bot[-1]
    lob_t, lob_b, notch = (X(0.99), cy - 0.150 * L), (X(0.99), cy + 0.140 * L), (X(0.945), cy)
    tail = bez(pt, (X(0.88), cy - 0.075 * L), lob_t) + bez(lob_t, (X(0.955), cy - 0.06 * L), notch) \
        + bez(notch, (X(0.955), cy + 0.06 * L), lob_b) + bez(lob_b, (X(0.88), cy + 0.072 * L), pb)
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    md.polygon([(x * S, y * S) for x, y in top + tail + bot[::-1]], fill=255)
    y = (np.arange(img.size[1], dtype=np.float32)[:, None] / S)
    k = np.clip((y - (cy - 0.12 * L)) / (0.228 * L), 0, 1)
    k = k * k * (3 - 2 * k)
    col = np.array(PAL["fish_back"], np.float32) * (1 - k[..., None]) + np.array(PAL["fish_belly"], np.float32) * k[..., None]
    band = 0.8 * np.exp(-((y - (cy + 0.004 * L)) / (0.032 * L)) ** 2)
    col = col * (1 - band[..., None]) + np.array(PAL["fish_band"], np.float32) * band[..., None]
    col = np.broadcast_to(col, (img.size[1], img.size[0], 3))
    lay = np.zeros((img.size[1], img.size[0], 4), np.uint8)
    lay[..., :3] = col.astype(np.uint8)
    lay[..., 3] = np.asarray(m)
    img.alpha_composite(Image.fromarray(lay))


def fish_spots(img, cx, cy, L):
    """Dark spots at the exact spots of graphic_v3 (same seed), drawn over the cream ones."""
    d = ImageDraw.Draw(img)
    x0 = cx - L / 2
    X = lambda u: x0 + u * L
    up = PchipInterpolator([0.0, 0.03, 0.08, 0.16, 0.30, 0.45, 0.60, 0.72, 0.80],
                           [0.000, 0.040, 0.075, 0.105, 0.120, 0.112, 0.085, 0.058, 0.048])
    r = LINE * 0.5
    rng = np.random.default_rng(4)
    pts = []
    for _ in range(34):
        u = rng.uniform(0.26, 0.70)
        v = rng.uniform(0.045, max(0.05, float(up(u)) - 0.024))
        pts.append((X(u), cy - v * L))
    for _ in range(10):
        pts.append((X(rng.uniform(0.86, 0.95)), cy + rng.uniform(-0.09, 0.09) * L))
    for x, y in pts:
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=PAL["fish_spot"] + (255,))


# ------------------------------------------------------------------ landscape fills
def land_fill(img, cx, cy, w):
    """Same geometry as graphic_v4.landscape, back to front: sun, back range, front range,
    trees, banks, river."""
    d = ImageDraw.Draw(img)
    hw, hz = w / 2, cy + 10
    r = 42
    poly(d, [(cx + 40 + np.cos(a) * r, hz - 92 - np.sin(a) * r) for a in np.linspace(0, 2 * np.pi, 90)], PAL["sun"])

    def ridge(rel):
        pts = [(cx + x, hz + y) for x, y in rel]
        for _ in range(2):
            q = [pts[0]]
            for p0, p1 in zip(pts, pts[1:]):
                q += [(0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]),
                      (0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1])]
            pts = q + [pts[-1]]
        return pts
    for rel, c in [([(-330, 0), (-235, -100), (-160, -62), (-62, -172), (40, -58), (160, -150), (245, -72), (330, 0)], PAL["mtn_back"]),
                   ([(-345, 0), (-270, -58), (-200, -32), (-118, -84), (-30, -26), (70, -18), (190, -74), (262, -38), (345, 0)], PAL["mtn_front"])]:
        poly(d, ridge(rel), c)
    # trees: same generator and seed as graphic_v4
    rng = np.random.default_rng(5)
    seq = ["pine", "round", "pine", "pine", "round", "pine", "round", "round", "pine"]
    for x0, x1 in [(cx - hw + 10, cx - 34), (cx + 34, cx + hw - 10)]:
        pts, x, k = [(x0, hz)], x0, 0
        while x < x1 - 10:
            kind = seq[k % len(seq)]; k += 1
            h = (40 if kind == "pine" else 24) * rng.uniform(0.85, 1.15)
            bw = min(h * (0.78 if kind == "pine" else 1.6), x1 - x)
            if kind == "pine":
                pts += [(x + bw * 0.5, hz - h), (x + bw, hz)]
            else:
                pts += bez((x, hz), (x - bw * 0.04, hz - h * 1.33), (x + bw * 1.04, hz - h * 1.33), (x + bw, hz), n=20)[1:]
            x += bw
        poly(d, pts, PAL["trees"])
    depth = 220
    left = bez((cx - 30, hz), (cx - 120, hz + 70), (cx + 40, hz + 130), (cx - 170, hz + depth), n=90)
    right = bez((cx + 30, hz), (cx - 30, hz + 70), (cx + 190, hz + 120), (cx + 140, hz + depth), n=90)
    # banks: from the treeline ends down to the ground lines, bounded by the river
    lo, ro = bank_edges(cx, cy, w)
    poly(d, lo + left[::-1], PAL["ground"])
    poly(d, right + ro[::-1], PAL["ground"])
    poly(d, left + right[::-1], PAL["river"])


def bank_edges(cx, cy, w):
    """Outer edges of the two banks: from each end of the treeline, a soft curve down to the
    ground line (outlined in cream, so the coloured banks have a drawn edge, not a hard cut)."""
    hw, hz, depth = w / 2, cy + 10, 220
    lo = bez((cx - hw + 10, hz), (cx - hw + 40, hz + depth * 0.75), (cx - 172, hz + depth), n=40)
    ro = bez((cx + hw - 10, hz), (cx + hw - 40, hz + depth * 0.75), (cx + 142, hz + depth), n=40)
    return lo, ro


def build():
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    fish_fill(img, L4["fish_cx"], L4["fish_cy"], L4["fish_len"])
    land_fill(img, W / 2, L4["scene_cy"], L4["scene_w"])
    lines = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lines)
    G.text(d, W / 2, L4["t1"], G.COPY_TOP[0])
    G.text(d, W / 2, L4["t1"] + G.LEAD, G.COPY_TOP[1])
    G.steelhead(d, L4["fish_cx"], L4["fish_cy"], L4["fish_len"])
    G.text(d, W / 2, L4["t2"], G.COPY_BOTTOM[0])
    G.text(d, W / 2, L4["t2"] + G.LEAD, G.COPY_BOTTOM[1])
    G4.BASELINES = False
    G4.landscape(lines, W / 2, L4["scene_cy"], L4["scene_w"])
    G4.BASELINES = False
    for e in bank_edges(W / 2, L4["scene_cy"], L4["scene_w"]):
        G.stroke(d, e)
    gx0, gy = W / 2, L4["scene_cy"] + 10 + 220                       # a few grass ticks on the banks
    for gx, gs in [(gx0 - 236, -1), (gx0 - 224, 1), (gx0 + 200, -1), (gx0 + 212, 1)]:
        G.stroke(d, bez((gx, gy - 30), (gx + gs * 2, gy - 44), (gx + gs * 7, gy - 54), n=10))
    img.alpha_composite(lines)
    fish_spots(img, L4["fish_cx"], L4["fish_cy"], L4["fish_len"])
    out = img.resize((W, H), Image.LANCZOS)
    wm = G.wordmark(40)
    out.alpha_composite(wm, (W // 2 - wm.width // 2, L4["mark"]))
    path = os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V5.png")
    out.save(path)
    return path


if __name__ == "__main__":
    print(build())
