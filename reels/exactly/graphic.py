"""Foreground print for 'Exactly what you needed': cream field-guide card, steelhead + river.

Drawn as flat vector-style shapes at 4x and downsampled (smooth edges, no pixels).
Output: FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC.png  (1720 x 2480, transparent outside the card)
Edit COPY / colours below and re-run:  python3 graphic.py
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, "..", "..", "library", "brand", "FISHWAY_logo_official.jpg")

COPY_TOP = ["NOT EVERY SUCCESSFUL FISHING", "TRIP ENDS WITH A FISH."]
COPY_BOTTOM = ["SOMETIMES, YOU FIND EXACTLY", "WHAT YOU NEEDED."]

CREAM, PAPER = (243, 236, 221), (236, 228, 210)
INK = (47, 59, 51)
FOREST, FOREST_D, SAGE, SAGE_L = (88, 112, 90), (60, 84, 68), (154, 172, 148), (190, 202, 180)
BLUE, BLUE_L = (160, 184, 190), (196, 212, 212)
OCHRE, OCHRE_L = (208, 160, 82), (230, 196, 128)
ROSE = (198, 142, 130)
BELLY = (233, 226, 208)

W, H = 860, 1240                 # design units
K = 2 * 2                        # 2x output, 2x supersample
FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def P(x, y):
    return (x * K, y * K)


def bez(pts, n=40):
    """Quadratic/cubic bezier through control points (list of 3 or 4)."""
    out = []
    for u in np.linspace(0, 1, n):
        if len(pts) == 3:
            a, b, c = pts
            out.append(tuple((1 - u) ** 2 * np.array(a) + 2 * (1 - u) * u * np.array(b) + u * u * np.array(c)))
        else:
            a, b, c, d = pts
            out.append(tuple((1 - u) ** 3 * np.array(a) + 3 * (1 - u) ** 2 * u * np.array(b)
                             + 3 * (1 - u) * u * u * np.array(c) + u ** 3 * np.array(d)))
    return out


def spaced(d, cx, y, text, size, fill, track=0.09):
    f = ImageFont.truetype(FONT, size * K)
    widths = [f.getlength(c) for c in text]
    total = sum(widths) + track * size * K * (len(text) - 1)
    x = cx * K - total / 2
    for c, w in zip(text, widths):
        d.text((x, y * K), c, font=f, fill=fill)
        x += w + track * size * K


# ------------------------------------------------------------------ steelhead
def steelhead(d, ox, oy, L):
    """Flat steelhead (rainbow trout) facing left: olive back, blue-silver sides, rose band,
    black spots on back, dorsal and tail, adipose fin, slightly forked square tail."""
    def p(u, v):
        return P(ox + u * L, oy + v * L)
    top = bez([p(0.0, 0.215), p(0.06, 0.12), p(0.20, 0.075)], 20) + bez([p(0.20, 0.075), p(0.45, 0.04), p(0.80, 0.165)], 30)
    bot = bez([p(0.80, 0.235), p(0.55, 0.33), p(0.30, 0.335)], 30) + bez([p(0.30, 0.335), p(0.10, 0.33), p(0.0, 0.235)], 20)
    body = top + bot
    tail = [p(0.78, 0.17), p(0.985, 0.07), p(0.955, 0.20), p(0.985, 0.33), p(0.78, 0.235)]
    fins = [
        [p(0.37, 0.12), p(0.42, 0.02), p(0.53, 0.045), p(0.53, 0.12)],          # dorsal
        [p(0.69, 0.17), p(0.725, 0.125), p(0.75, 0.17)],                        # adipose
        [p(0.45, 0.28), p(0.49, 0.36), p(0.535, 0.355), p(0.54, 0.28)],         # pelvic
        [p(0.63, 0.25), p(0.665, 0.325), p(0.715, 0.315), p(0.71, 0.24)],       # anal
        [p(0.20, 0.255), p(0.26, 0.335), p(0.29, 0.31), p(0.25, 0.25)],         # pectoral
    ]
    for f in fins[:1] + fins[2:]:
        d.polygon(f, fill=SAGE)
    d.polygon(fins[1], fill=FOREST)
    d.polygon(tail, fill=SAGE)
    d.polygon(body, fill=BLUE_L)
    # olive back
    back = top + bez([p(0.80, 0.17), p(0.5, 0.15), p(0.0, 0.215)], 30)
    d.polygon(back, fill=FOREST)
    # belly
    belly = bez([p(0.05, 0.26), p(0.3, 0.31), p(0.72, 0.245)], 30) + bot[::-1][:0] + \
        bez([p(0.72, 0.25), p(0.5, 0.33), p(0.06, 0.29)], 30)
    d.polygon(bot + [p(0.0, 0.235)], fill=BLUE_L)
    d.polygon(bez([p(0.04, 0.265), p(0.35, 0.36), p(0.74, 0.24)], 30) + bot[::-1][::-1], fill=BELLY)
    # rose lateral band
    band = bez([p(0.17, 0.19), p(0.45, 0.16), p(0.78, 0.195)], 30) + bez([p(0.78, 0.215), p(0.45, 0.205), p(0.17, 0.225)], 30)
    d.polygon(band, fill=ROSE)
    # gill plate + cheek blush, eye, mouth
    d.line(bez([p(0.155, 0.11), p(0.20, 0.20), p(0.15, 0.295)], 20), fill=FOREST_D, width=int(2.2 * K))
    d.polygon(bez([p(0.07, 0.20), p(0.13, 0.17), p(0.15, 0.23)], 12) + bez([p(0.15, 0.23), p(0.11, 0.27), p(0.07, 0.24)], 12),
              fill=ROSE)
    ex, ey = p(0.07, 0.175)
    r = 0.014 * L * K
    d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=INK)
    d.line(bez([p(0.0, 0.225), p(0.04, 0.235), p(0.075, 0.228)], 10), fill=FOREST_D, width=int(1.6 * K))
    # spots
    rng = np.random.default_rng(3)
    for _ in range(46):
        u = rng.uniform(0.18, 0.80)
        v_top = 0.075 + (u - 0.2) * 0.12 if u > 0.2 else 0.08
        v = rng.uniform(v_top + 0.01, 0.17)
        s = rng.uniform(0.004, 0.008) * L * K
        x, y = p(u, v)
        d.ellipse([x - s, y - s, x + s, y + s], fill=FOREST_D)
    for _ in range(22):                                                     # tail + dorsal spots
        u, v = rng.uniform(0.83, 0.96), rng.uniform(0.12, 0.29)
        s = rng.uniform(0.004, 0.007) * L * K
        x, y = p(u, v)
        d.ellipse([x - s, y - s, x + s, y + s], fill=FOREST_D)
    for _ in range(8):
        u, v = rng.uniform(0.42, 0.51), rng.uniform(0.06, 0.10)
        s = 0.005 * L * K
        x, y = p(u, v)
        d.ellipse([x - s, y - s, x + s, y + s], fill=FOREST_D)


# ------------------------------------------------------------------ river at sunset
def river_scene(img, x0, y0, w, h):
    layer = Image.new("RGB", (w * K, h * K), CREAM)
    d = ImageDraw.Draw(layer)

    def q(x, y):
        return (x * K, y * K)
    hz = h * 0.42                                                           # horizon
    # warm sky: two soft flat bands
    d.rectangle([0, 0, w * K, hz * K], fill=(242, 224, 192))
    d.rectangle([0, hz * 0.55 * K, w * K, hz * K], fill=(238, 212, 168))
    sx, sy, sr = w * 0.56, hz - 4, w * 0.085
    d.ellipse([q(sx - sr, sy - sr), q(sx + sr, sy + sr)], fill=OCHRE)
    # far woodland: low rolling treeline (no mountains)
    rng = np.random.default_rng(11)
    far = [q(0, hz)]
    x = 0
    while x < w:
        bw = rng.uniform(14, 30)
        far += bez([q(x, hz - 6), q(x + bw / 2, hz - rng.uniform(16, 30)), q(x + bw, hz - 6)], 8)
        x += bw
    far += [q(w, hz), q(w, hz + 12), q(0, hz + 12)]
    d.polygon(far, fill=SAGE)
    # mid woodland on both banks: rounded hardwoods + a few pointed white pines
    def treeline(y_base, h0, h1, col, seed, x_from, x_to):
        r = np.random.default_rng(seed)
        x = x_from
        pts = [q(x_from, y_base + 6)]
        while x < x_to:
            if r.random() < 0.28:                                          # conifer
                bw = r.uniform(10, 16)
                pts += [q(x, y_base - h0 * 0.6), q(x + bw / 2, y_base - r.uniform(h0, h1) * 1.25), q(x + bw, y_base - h0 * 0.6)]
            else:
                bw = r.uniform(18, 34)
                pts += bez([q(x, y_base - h0 * 0.5), q(x + bw / 2, y_base - r.uniform(h0, h1) * 1.25), q(x + bw, y_base - h0 * 0.5)], 10)
            x += bw
        pts += [q(x_to, y_base + 6)]
        d.polygon(pts, fill=col)
    # water: winding river widening toward the viewer
    river_l = bez([q(w * 0.50, hz + 2), q(w * 0.30, hz + h * 0.14), q(w * 0.62, h * 0.70), q(w * 0.22, h)], 50)
    river_r = bez([q(w * 0.18 + w * 0.62, h), q(w * 0.98, h * 0.66), q(w * 0.40, hz + h * 0.16), q(w * 0.60, hz + 2)], 50)
    d.polygon([q(0, hz + 6), q(w, hz + 6), q(w, h), q(0, h)], fill=FOREST_D)   # banks
    treeline(hz + 26, 22, 40, FOREST, 5, -10, w + 10)                         # woodland behind the river
    d.rectangle([q(0, hz + 26), q(w, h)], fill=FOREST_D)
    treeline(hz + 74, 26, 46, (52, 76, 60), 7, -10, w * 0.30)                 # nearer trees, left bank
    treeline(hz + 70, 24, 42, (52, 76, 60), 8, w * 0.80, w + 10)              # nearer trees, right bank
    d.polygon(river_l + river_r, fill=BLUE)
    # sun on the water: ochre glints under the sun, fading downstream
    for k, (yy, ww) in enumerate([(hz + 9, 30), (hz + 17, 22), (hz + 26, 15), (hz + 36, 10), (hz + 48, 6)]):
        d.rounded_rectangle([q(sx - ww - 6 * np.sin(k), yy), q(sx + ww - 6 * np.sin(k), yy + 3)], radius=K * 1.5,
                            fill=OCHRE_L if k else OCHRE)
    for k in range(5):                                                      # soft current lines
        y = hz + h * (0.25 + k * 0.1)
        xm = np.interp(y, [p[1] / K for p in river_l], [p[0] / K for p in river_l]) + 24 + k * 8
        d.rounded_rectangle([q(xm, y), q(xm + 30 + k * 6, y + 2)], radius=K, fill=BLUE_L)
    # near bank tall grass tufts at the very bottom (frames the view)
    for side in (0, 1):
        for k in range(9):
            bx = (k * 9 + 4) if side == 0 else w - (k * 9 + 4)
            d.polygon([q(bx - 3, h), q(bx + (2 if side == 0 else -2), h - 16 - (k % 3) * 7), q(bx + 3, h)], fill=(46, 66, 54))
    mask = Image.new("L", layer.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * K, h * K], radius=18 * K, fill=255)
    img.paste(layer, (x0 * K, y0 * K), mask)


def logo_strip(target_h):
    """The official logo's wordmark band (unaltered pixels), on its own dark ground, as a pill."""
    lg = Image.open(LOGO).convert("RGB")
    band = lg.crop((120, 690, 1134, 900))
    k = target_h / band.height
    band = band.resize((int(band.width * k), int(target_h)), Image.LANCZOS)
    pad = int(target_h * 0.35)
    pill = Image.new("RGBA", (band.width + 2 * pad, band.height + pad), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pill)
    pd.rounded_rectangle([0, 0, pill.width - 1, pill.height - 1], radius=pill.height // 2, fill=lg.getpixel((5, 5)) + (255,))
    pill.paste(band, (pad, pad // 2))
    return pill


def build():
    img = Image.new("RGB", (W * K, H * K), CREAM)
    rng = np.random.default_rng(1)
    a = np.asarray(img).astype(np.float32)
    grain = rng.normal(0, 2.2, a.shape[:2])[..., None]                      # paper texture
    fib = np.asarray(Image.fromarray((rng.random((H * K // 8, W * K // 8)) * 255).astype(np.uint8))
                     .resize((W * K, H * K), Image.BICUBIC)).astype(np.float32)[..., None]
    a += grain + (fib - 128) / 128 * 2.0
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    spaced(d, W / 2, 92, COPY_TOP[0], 34, INK)
    spaced(d, W / 2, 140, COPY_TOP[1], 34, INK)
    steelhead(d, 120, 236, 620)
    spaced(d, W / 2, 520, COPY_BOTTOM[0], 34, INK)
    spaced(d, W / 2, 568, COPY_BOTTOM[1], 34, INK)
    river_scene(img, 80, 660, 700, 420)
    lg = logo_strip(30 * K)
    img.paste(lg, (int(W * K / 2 - lg.width / 2), int(1128 * K)), lg)
    out = img.resize((W * 2, H * 2), Image.LANCZOS)
    # card with rounded corners + transparent outside (so it can float over the scene)
    m = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, W * 2 - 1, H * 2 - 1], radius=28, fill=255)
    out = out.convert("RGBA")
    out.putalpha(m)
    path = os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC.png")
    out.save(path)
    return path


if __name__ == "__main__":
    print(build())
