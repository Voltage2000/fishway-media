"""V4 foreground: V3 type + steelhead (unchanged), with the open line landscape brought back
and made clearer: layered mountains, the setting sun between them, a pine/hardwood treeline,
a river winding toward the viewer, and two birds. Lines hide what's behind them (proper
overlap), all at one weight.

python3 graphic_v4.py -> FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V4.png
"""
import os

import numpy as np
from PIL import Image, ImageDraw

import graphic_v3 as G
from graphic_v3 import bez, stroke, S, W, H, LINE

HERE = G.HERE
BASELINES = True                         # ground lines + grass ticks at the front (V5 turns them off)
LAYOUT = dict(G.LAYOUT, scene_cy=1180, scene_w=700, mark=1470)


def _erase(layer, poly):
    """Hide everything already drawn inside poly (so the next outline sits in front)."""
    m = Image.new("L", layer.size, 0)
    ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in poly], fill=255)
    a = np.asarray(layer.getchannel("A")).astype(np.int32)
    layer.putalpha(Image.fromarray((a * (255 - np.asarray(m, np.int32)) // 255).astype(np.uint8)))


def landscape(img, cx, cy, w):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    hw = w / 2
    hz = cy + 10                                                          # horizon / far bank
    # --- sun, setting into the valley between the peaks
    r = 42
    stroke(d, [(cx + 40 + np.cos(a) * r, hz - 92 - np.sin(a) * r) for a in np.linspace(0, 2 * np.pi, 90)])
    # --- mountains: back range, then a lower front range; rounded-off peaks (Chaikin smoothing)
    def ridge(rel):
        pts = [(cx + x, hz + y) for x, y in rel]
        for _ in range(2):
            q = [pts[0]]
            for p0, p1 in zip(pts, pts[1:]):
                q += [(0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]),
                      (0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1])]
            pts = q + [pts[-1]]
        return pts
    for rel in ([(-330, 0), (-235, -100), (-160, -62), (-62, -172), (40, -58), (160, -150), (245, -72), (330, 0)],
                [(-345, 0), (-270, -58), (-200, -32), (-118, -84), (-30, -26), (70, -18), (190, -74), (262, -38), (345, 0)]):
        m = ridge(rel)
        _erase(layer, m)
        stroke(d, m)
    # --- treeline along the far bank (pines and rounded hardwoods), gap where the river comes in
    rng = np.random.default_rng(5)
    seq = ["pine", "round", "pine", "pine", "round", "pine", "round", "round", "pine"]
    def trees(x0, x1):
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
        return pts
    for x0, x1 in [(cx - hw + 10, cx - 34), (cx + 34, cx + hw - 10)]:
        t = trees(x0, x1)
        _erase(layer, t)
        stroke(d, t)
    # --- river: from the gap in the trees, winding to the bottom edge, three flow lines
    depth = 220
    left = bez((cx - 30, hz), (cx - 120, hz + 70), (cx + 40, hz + 130), (cx - 170, hz + depth), n=90)
    right = bez((cx + 30, hz), (cx - 30, hz + 70), (cx + 190, hz + 120), (cx + 140, hz + depth), n=90)
    stroke(d, left)
    stroke(d, right)
    for f, ln in [(0.22, 20), (0.46, 36), (0.72, 58)]:
        i = int(f * 89)
        y = left[i][1]
        j = int(np.argmin([abs(p[1] - y) for p in right]))
        mx = (left[i][0] + right[j][0]) / 2
        stroke(d, bez((mx - ln / 2, y + 2), (mx, y - 4), (mx + ln / 2, y + 2), n=14))
    # near banks: a short ground line either side + a few grass ticks
    for a, b in ([((cx - hw + 60, hz + depth), (cx - 220, hz + depth)), ((cx + 190, hz + depth), (cx + hw - 60, hz + depth))] if BASELINES else []):
        stroke(d, [a, b])
    for gx, gs in [] if not BASELINES else [(cx - 250, -1), (cx - 238, 1), (cx + 222, -1), (cx + 234, 1)]:
        stroke(d, bez((gx, hz + depth), (gx + gs * 2, hz + depth - 14), (gx + gs * 7, hz + depth - 24), n=10))
    # --- two birds in the open sky, left of the sun
    for bx, by, s in [(cx - 150, hz - 182, 1.0), (cx - 104, hz - 202, 0.75)]:
        stroke(d, bez((bx - 22 * s, by - 4 * s), (bx - 10 * s, by - 12 * s), (bx, by), n=12)
               + bez((bx, by), (bx + 10 * s, by - 12 * s), (bx + 22 * s, by - 4 * s), n=12)[1:])
    img.alpha_composite(layer)


def build():
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    L = LAYOUT
    G.text(d, W / 2, L["t1"], G.COPY_TOP[0])
    G.text(d, W / 2, L["t1"] + G.LEAD, G.COPY_TOP[1])
    G.steelhead(d, L["fish_cx"], L["fish_cy"], L["fish_len"])
    G.text(d, W / 2, L["t2"], G.COPY_BOTTOM[0])
    G.text(d, W / 2, L["t2"] + G.LEAD, G.COPY_BOTTOM[1])
    landscape(img, W / 2, L["scene_cy"], L["scene_w"])
    out = img.resize((W, H), Image.LANCZOS)
    wm = G.wordmark(40)
    out.alpha_composite(wm, (W // 2 - wm.width // 2, L["mark"]))
    path = os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V4.png")
    out.save(path)
    return path


if __name__ == "__main__":
    print(build())
