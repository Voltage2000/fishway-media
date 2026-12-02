"""V2 foreground: cream type + cream line illustrations on a TRANSPARENT 1080x1920 canvas,
laid straight onto the animated scene (no card, no panel).

python3 graphic_v2.py -> FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V2.png
Every stroke uses the same weight (LINE); wording is fixed (approved copy).
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, "..", "..", "library", "brand", "FISHWAY_logo_official.jpg")
COPY_TOP = ["NOT EVERY SUCCESSFUL FISHING", "TRIP ENDS WITH A FISH."]
COPY_BOTTOM = ["SOMETIMES, YOU FIND EXACTLY", "WHAT YOU NEEDED."]
CREAM = (246, 238, 222, 255)
W, H, S = 1080, 1920, 3                   # S = supersampling
LINE = 5                                  # one line weight for every drawing (px at 1080 wide)
FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
TEXT_PX = 40


def bez(pts, n=60):
    out = []
    for u in np.linspace(0, 1, n):
        if len(pts) == 3:
            a, b, c = [np.array(p, float) for p in pts]
            v = (1 - u) ** 2 * a + 2 * (1 - u) * u * b + u * u * c
        else:
            a, b, c, d = [np.array(p, float) for p in pts]
            v = (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u * u * c + u ** 3 * d
        out.append((v[0] * S, v[1] * S))
    return out


def stroke(d, pts, width=LINE):
    d.line(pts, fill=CREAM, width=width * S, joint="curve")
    r = width * S / 2
    for x, y in (pts[0], pts[-1]):                                       # round caps
        d.ellipse([x - r, y - r, x + r, y + r], fill=CREAM)


def dot(d, x, y, r):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=CREAM)


def spaced(d, cx, y, text, size=TEXT_PX, track=0.10):
    f = ImageFont.truetype(FONT, size * S)
    ws = [f.getlength(c) for c in text]
    total = sum(ws) + track * size * S * (len(text) - 1)
    x = cx * S - total / 2
    for c, w in zip(text, ws):
        d.text((x, y * S), c, font=f, fill=CREAM)
        x += w + track * size * S


def steelhead(d, ox, oy, L):
    """Line steelhead facing left: body, gill plate, eye, mouth, dorsal, ADIPOSE, pelvic, anal,
    pectoral, square-ish tail, lateral line, and a few spots on the back and tail."""
    def p(u, v):
        return (ox + u * L, oy + v * L)
    top = bez([p(0.0, 0.215), p(0.07, 0.10), p(0.22, 0.08)]) + bez([p(0.22, 0.08), p(0.48, 0.05), p(0.80, 0.17)])[1:]
    bot = bez([p(0.80, 0.235), p(0.52, 0.335), p(0.28, 0.335)]) + bez([p(0.28, 0.335), p(0.09, 0.33), p(0.0, 0.215)])[1:]
    stroke(d, top)
    stroke(d, bot)
    stroke(d, [top[-1], (p(0.985, 0.075)[0] * S, p(0.985, 0.075)[1] * S)])            # tail
    stroke(d, bez([p(0.985, 0.075), p(0.94, 0.205), p(0.985, 0.335)]))
    stroke(d, [(p(0.985, 0.335)[0] * S, p(0.985, 0.335)[1] * S), bot[0]])
    stroke(d, bez([p(0.37, 0.072), p(0.40, 0.0), p(0.52, 0.02)]) + bez([p(0.52, 0.02), p(0.535, 0.06), p(0.53, 0.098)])[1:])  # dorsal
    stroke(d, bez([p(0.69, 0.142), p(0.715, 0.10), p(0.75, 0.155)]))                    # adipose
    stroke(d, bez([p(0.47, 0.325), p(0.48, 0.39), p(0.54, 0.31)]))                       # pelvic
    stroke(d, bez([p(0.64, 0.29), p(0.66, 0.36), p(0.72, 0.265)]))                       # anal
    stroke(d, bez([p(0.21, 0.255), p(0.27, 0.33), p(0.30, 0.27)]))                       # pectoral
    stroke(d, bez([p(0.16, 0.115), p(0.205, 0.20), p(0.16, 0.30)]))                      # gill plate
    stroke(d, bez([p(0.005, 0.228), p(0.04, 0.24), p(0.08, 0.232)]))                     # mouth
    dot(d, *p(0.075, 0.172), LINE * 1.1)                                                 # eye
    stroke(d, bez([p(0.22, 0.20), p(0.50, 0.175), p(0.78, 0.203)]), width=max(2, LINE - 2))   # lateral line (lighter)
    rng = np.random.default_rng(7)
    for _ in range(26):                                                                  # back spots
        u = rng.uniform(0.25, 0.76)
        v = rng.uniform(0.105 + (u - 0.25) * 0.05, 0.15)
        dot(d, *p(u, v), 2.6)
    for _ in range(9):                                                                   # tail spots
        dot(d, *p(rng.uniform(0.85, 0.95), rng.uniform(0.13, 0.28)), 2.6)


def river(d, x0, y0, w, h):
    """Organic line landscape: rolling woodland (rounded crowns, a few white pines), the sun
    setting behind it with glints on the water, and a river winding toward the viewer."""
    def q(u, v):
        return (x0 + u * w, y0 + v * h)
    hz = 0.42
    # sun: an arc rising out of the treeline
    cx, cy, r = x0 + 0.57 * w, y0 + hz * h - 6, 0.085 * w
    arc = [((cx + np.cos(a) * r) * S, (cy - np.sin(a) * r) * S) for a in np.linspace(0.18, np.pi - 0.18, 40)]
    stroke(d, arc)
    # woodland: one continuous organic crown line, left and right of the river mouth
    rng = np.random.default_rng(12)

    def crowns(u0, u1, base):
        pts, u = [], u0
        while u < u1:
            bw = rng.uniform(0.035, 0.065)
            if rng.random() < 0.22:                                                      # white pine
                pts += bez([q(u, base), q(u + bw * 0.5, base - rng.uniform(0.13, 0.18)), q(u + bw, base)], 10)
            else:
                pts += bez([q(u, base), q(u + bw * 0.5, base - rng.uniform(0.06, 0.11)), q(u + bw, base)], 12)
            u += bw
        return pts
    stroke(d, crowns(0.0, 0.50, hz))
    stroke(d, crowns(0.62, 1.0, hz))
    # river banks: two smooth S-curves widening toward the viewer
    left = bez([q(0.53, hz + 0.01), q(0.40, hz + 0.16), q(0.50, hz + 0.34), q(0.18, 1.0)], 80)
    right = bez([q(0.61, hz + 0.01), q(0.56, hz + 0.18), q(0.86, hz + 0.32), q(0.80, 1.0)], 80)
    stroke(d, left)
    stroke(d, right)
    # glints of the sun on the water, and two soft current lines
    for k, (dv, ww) in enumerate([(0.05, 0.030), (0.10, 0.022), (0.15, 0.015)]):
        stroke(d, [((cx - ww * w) * S, (y0 + (hz + dv) * h) * S), ((cx + ww * w - 10) * S, (y0 + (hz + dv) * h) * S)])
    stroke(d, bez([q(0.50, 0.76), q(0.54, 0.75), q(0.58, 0.77)], 12))
    stroke(d, bez([q(0.42, 0.90), q(0.47, 0.89), q(0.53, 0.91)], 12))


def wordmark(height):
    """Official logo wordmark (FISHWAY letters only), keyed off its dark ground so the cream
    letters stand on their own. The letterforms and colour are the logo's own."""
    lg = np.asarray(Image.open(LOGO).convert("RGB")).astype(np.float32)
    band = lg[700:880, 120:1134]
    bg = np.array([18, 26, 28], np.float32)
    lum = (band - bg).mean(-1)
    alpha = np.clip(lum / (220 - bg.mean()), 0, 1)
    out = np.zeros(band.shape[:2] + (4,), np.uint8)
    out[..., :3] = band.clip(0, 255).astype(np.uint8)
    out[..., 3] = (alpha * 255).astype(np.uint8)
    im = Image.fromarray(out)
    im = im.crop(im.getbbox())
    k = height / im.height
    return im.resize((int(im.width * k), int(height)), Image.LANCZOS)


LAYOUT = dict(t1=300, fish=(250, 470, 580), t2=800, river=(170, 950, 740, 340), mark=1410)


def build():
    img = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    spaced(d, W / 2, LAYOUT["t1"], COPY_TOP[0])
    spaced(d, W / 2, LAYOUT["t1"] + 58, COPY_TOP[1])
    steelhead(d, *LAYOUT["fish"])
    spaced(d, W / 2, LAYOUT["t2"], COPY_BOTTOM[0])
    spaced(d, W / 2, LAYOUT["t2"] + 58, COPY_BOTTOM[1])
    river(d, *LAYOUT["river"])
    out = img.resize((W, H), Image.LANCZOS)
    wm = wordmark(34)
    out.alpha_composite(wm, (W // 2 - wm.width // 2, LAYOUT["mark"]))
    path = os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V2.png")
    out.save(path)
    return path


if __name__ == "__main__":
    print(build())
