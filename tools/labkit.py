"""FISHWAY LAB asset kit - reusable workshop + bead-making pixel art (270x480 game grid).

Everything is drawn procedurally on the same pixel grid as pixelstudio/envlib, so it sits at
the same pixel density as every other FISHWAY reel and can be re-used for future LAB episodes.

    from labkit import bead, bead_on_wood, wood, mould_half, bead_tree, injector, dye_bottle,
                       plastisol_cup, lamp, lamp_glow, tackle_box, BEAD_COLOURS, WoodlandRiver

Objects (all return RGBA sprites; light comes from above / upper-left, the bench lamp):
  bead(d, colour)            translucent spherical bead (rim, transmission glow, specular, hole)
  bead_on_wood(img, x, y, d, colour)   bead + soft contact shadow + coloured caustic on the bench
  wood(w, h, ...)            lamp-lit plank bench top with grain
  mould_half(cols, rows, filled)       aluminium salmon-egg injection mould half: hemispherical
                             cavities, runner channels to a sprue funnel, alignment pins/holes
  bead_tree(n, colour)       prototype beads still on the injection runner
  injector()                 aluminium hand injector (nozzle, barrel, plunger, T-handle)
  dye_bottle(colour, label)  plastisol colourant squeeze bottle
  plastisol_cup()            glass measuring cup of milky liquid plastisol
  lamp(), lamp_glow()        overhead workshop lamp + its warm light pool (multiply/add maps)
  tackle_box()               open tray box with compartments of beads/floats
  WoodlandRiver              envlib.RiverWorld with a woodland-only far bank (no mountains)
"""
import numpy as np
from PIL import Image, ImageDraw

import envlib as E
from pixelstudio import BAYER

# Brief colours: bubblegum pink, fluorescent pink, natural orange, cherry red, milky white.
# (colour, translucency 0..1). Slightly muted from pure hues so they read as plastic, not candy.
BEAD_COLOURS = {
    "bubblegum": ((240, 140, 170), 0.75),
    "fluoro_pink": ((250, 70, 140), 0.70),
    "natural_orange": ((232, 128, 54), 0.70),
    "cherry_red": ((186, 28, 44), 0.65),
    "milky_white": ((234, 226, 212), 0.35),
}
ALU = dict(hi=(214, 218, 222), base=(158, 164, 170), mid=(128, 134, 142), lo=(86, 92, 100), deep=(52, 56, 64))


def _q(a, step=12):
    """Posterize to a pixel-art palette (with a light ordered dither)."""
    h, w = a.shape[:2]
    thr = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w][..., None]
    return np.floor(a / step + thr * 0.6) * step


# ------------------------------------------------------------------ beads
def bead(d, colour, hole=False):
    """Translucent sphere, diameter d px. Lit from the upper-left: darker saturated rim,
    light transmitted through to the lower-right, one small specular, optional threading hole."""
    col, tr = BEAD_COLOURS[colour] if isinstance(colour, str) else (colour, 0.7)
    col = np.array(col, np.float32)
    s = d + 2
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    r = d / 2
    nx, ny = (xx + 0.5 - s / 2) / r, (yy + 0.5 - s / 2) / r
    rr = nx * nx + ny * ny
    inside = rr <= 1.0
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    L = np.array([-0.45, -0.65, 0.62]); L /= np.linalg.norm(L)
    diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    trans = np.clip(nx * 0.55 + ny * 0.75, 0, 1) * (1 - nz * 0.4)       # light leaving the far side
    rim = (1 - nz) ** 2
    a = col[None, None] * (0.50 + 0.45 * diff[..., None])
    a = a * (1 - 0.35 * rim[..., None]) + col * 0.55 * 0 * rim[..., None]
    glow = np.minimum(255, col * 1.25 + 30)
    a = a * (1 - tr * 0.7 * trans[..., None]) + glow * tr * 0.7 * trans[..., None]
    spec = np.exp(-(((nx + 0.38) / 0.17) ** 2 + ((ny + 0.42) / 0.14) ** 2))
    a = a * (1 - spec[..., None]) + 255 * spec[..., None]
    a = _q(a, 14)
    out = np.zeros((s, s, 4), np.uint8)
    out[..., :3] = a.clip(0, 255).astype(np.uint8)
    out[..., 3] = inside * 255
    if hole and d >= 9:                                                   # bead hole, seen end-on
        c = s // 2
        out[c - 1:c + 1, c:c + 2, :3] = (col * 0.35).astype(np.uint8)
    return Image.fromarray(out)


def bead_on_wood(img, x, y, d, colour, hole=False):
    """Bead resting on the bench at (x, y) = its centre: contact shadow down-right, and the
    coloured light it focuses onto the wood (what makes a translucent bead read as one)."""
    col, tr = BEAD_COLOURS[colour] if isinstance(colour, str) else (colour, 0.7)
    sh = Image.new("RGBA", img.size)
    sd = ImageDraw.Draw(sh)
    r = d / 2
    sd.ellipse([x - r + 1, y + r * 0.45, x + r + 3, y + r + 2], fill=(10, 6, 6, 140))
    img.alpha_composite(sh)
    sh = Image.new("RGBA", img.size)
    if tr > 0.5:                                                          # focused light, inside the shadow
        ImageDraw.Draw(sh).ellipse([x + r * 0.05, y + r * 0.62, x + r * 0.75, y + r * 0.98], fill=tuple(col) + (90,))
    img.alpha_composite(sh)
    b = bead(d, colour, hole)
    img.alpha_composite(b, (int(x - b.width / 2), int(y - b.height / 2)))


# ------------------------------------------------------------------ surfaces
def wood(w, h, seed=2, base=(112, 70, 42), dark=(70, 42, 26), plank=22, light=None):
    """Plank bench top / wall: planks with seams, grain streaks and knots. `light` = HxW float
    map (0..1.4) to light it by the lamp."""
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w, 3), np.float32) + np.array(base, np.float32)
    for y0 in range(0, h, plank):
        tone = rng.uniform(0.86, 1.08)
        a[y0:y0 + plank] *= tone
        a[y0] = dark
        for _ in range(int(w / 9)):                                       # grain streaks
            gy = y0 + rng.integers(2, plank)
            gx = rng.integers(0, w)
            ln = rng.integers(8, 40)
            a[min(h - 1, gy), gx:gx + ln] *= rng.uniform(0.8, 0.92)
        if rng.random() < 0.5:                                            # a knot
            kx, ky = rng.integers(10, w - 10), y0 + plank // 2
            for k in range(3):
                yy, xx = np.ogrid[:h, :w]
                m = ((xx - kx) / (5 - k)) ** 2 + ((yy - ky) / (2.2 - k * 0.6)) ** 2 <= 1
                a[m] *= 0.9
    if light is not None:
        a *= light[..., None]
    a = _q(a, 8)
    return Image.fromarray(np.dstack([a.clip(0, 255), np.full((h, w), 255)]).astype(np.uint8))


def lamp_light(w, h, cx, cy, rx, ry, amb=0.28, peak=1.25):
    """Warm light pool from an overhead lamp: 1 at the centre falling to `amb` (ambient)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
    return amb + (peak - amb) * g


def lamp(w=44):
    """Hanging enamel shade, dark green outside, warm bulb visible underneath."""
    h = w // 2 + 6
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    d.line([w // 2, 0, w // 2, 6], fill=(20, 18, 18), width=1)            # cord
    d.polygon([(w // 2 - 5, 6), (w // 2 + 5, 6), (w - 1, h - 6), (0, h - 6)], fill=(38, 58, 48))
    d.line([(w // 2 - 4, 7), (2, h - 7)], fill=(70, 98, 82))              # highlight edge
    d.line([(0, h - 6), (w - 1, h - 6)], fill=(214, 200, 170))            # enamel lip (white inside)
    d.ellipse([w // 2 - 7, h - 9, w // 2 + 7, h - 1], fill=(255, 226, 150))  # bulb
    d.ellipse([w // 2 - 4, h - 7, w // 2 + 2, h - 3], fill=(255, 248, 220))
    return img


# ------------------------------------------------------------------ bead-making equipment
def mould_half(cols=5, rows=3, cav=10, filled=(), pins="holes", seed=1):
    """One half of an aluminium two-piece salmon-egg (bead) injection mould, face up.
    Hemispherical cavities in a grid, each joined by a runner groove to a central channel that
    runs to the sprue funnel on the top edge (where the injector nozzle seats).
    filled = {(c, r): colour} cavities holding a prototype bead half."""
    pad, gap = 7, 4
    w = pad * 2 + cols * cav + (cols - 1) * gap
    h = pad * 2 + rows * cav + (rows - 1) * gap + 6
    a = np.zeros((h, w, 3), np.float32) + np.array(ALU["base"], np.float32)
    rng = np.random.default_rng(seed)
    a += rng.normal(0, 5, (h, w, 1))                                     # machined / cast speckle
    a[:, :] *= np.linspace(1.06, 0.92, w)[None, :, None]                  # lamp falls off to the right
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], outline=ALU["lo"])
    d.line([(1, 1), (w - 2, 1)], fill=ALU["hi"]); d.line([(1, 1), (1, h - 2)], fill=ALU["hi"])
    d.line([(1, h - 2), (w - 2, h - 2)], fill=ALU["deep"]); d.line([(w - 2, 1), (w - 2, h - 2)], fill=ALU["deep"])
    cx_sprue = w // 2
    top = pad + 6
    # main channel down the middle, sprue funnel at the top edge
    d.polygon([(cx_sprue - 4, 0), (cx_sprue + 4, 0), (cx_sprue + 1, 5), (cx_sprue - 1, 5)], fill=ALU["deep"])
    centres = []
    for r_ in range(rows):
        cy = top + r_ * (cav + gap) + cav // 2
        d.line([(pad, cy), (w - pad, cy)], fill=ALU["mid"])              # runner groove
        d.line([(pad, cy + 1), (w - pad, cy + 1)], fill=ALU["hi"])
        for c_ in range(cols):
            cx = pad + c_ * (cav + gap) + cav // 2
            centres.append((c_, r_, cx, cy))
    d.line([(cx_sprue, 5), (cx_sprue, top + (rows - 1) * (cav + gap) + cav // 2)], fill=ALU["mid"])
    d.line([(cx_sprue + 1, 5), (cx_sprue + 1, top + (rows - 1) * (cav + gap) + cav // 2)], fill=ALU["hi"])
    arr = np.array(img).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for c_, r_, cx, cy in centres:                                         # concave: dark upper-left, lit lower-right
        nx, ny = (xx + 0.5 - cx) / (cav / 2), (yy + 0.5 - cy) / (cav / 2)
        m = nx * nx + ny * ny <= 1
        shade = 0.45 + 0.55 * np.clip(0.5 + 0.6 * (nx * 0.6 + ny * 0.8), 0, 1)
        arr[m, :3] = (np.array(ALU["mid"], np.float32) * shade[m, None])
        ring = m & (nx * nx + ny * ny > 0.72)
        arr[ring & (ny < 0), :3] = ALU["deep"]
        arr[ring & (ny > 0.3), :3] = ALU["hi"]
    img = Image.fromarray(_q(arr[..., :3], 8).clip(0, 255).astype(np.uint8)).convert("RGBA")
    for c_, r_, cx, cy in centres:
        if (c_, r_) in filled:
            b = bead(cav - 1, filled[(c_, r_)])
            img.alpha_composite(b, (int(cx - b.width / 2), int(cy - b.height / 2)))
    d = ImageDraw.Draw(img)
    for px, py in [(3, 3), (w - 5, 3), (3, h - 5), (w - 5, h - 5)]:       # alignment pins / holes
        if pins == "holes":
            d.ellipse([px - 1, py - 1, px + 2, py + 2], fill=ALU["deep"])
        else:
            d.ellipse([px - 1, py - 1, px + 2, py + 2], fill=ALU["hi"], outline=ALU["lo"])
    return img


def mould_side(w, h=9):
    """Thickness of the mould block seen below its face (the front edge)."""
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], fill=ALU["mid"])
    d.line([(0, 0), (w - 1, 0)], fill=ALU["hi"])
    d.line([(0, h - 1), (w - 1, h - 1)], fill=ALU["deep"])
    for x in range(3, w, 11):
        d.point((x, h // 2), fill=ALU["lo"])
    return img


def bead_tree(n=5, colour="natural_orange", d=9, gap=4):
    """Prototype beads fresh out of the mould, still joined by the injection runner + sprue."""
    w = n * d + (n - 1) * gap + 4
    img = Image.new("RGBA", (w, d + 10))
    dr = ImageDraw.Draw(img)
    col = BEAD_COLOURS[colour][0]
    run = tuple(int(c * 0.85) for c in col) + (230,)
    cy = d // 2 + 1
    dr.line([(2, cy), (w - 3, cy)], fill=run, width=2)
    dr.line([(w // 2, cy), (w // 2, d + 8)], fill=run, width=2)            # sprue stub
    dr.polygon([(w // 2 - 2, d + 6), (w // 2 + 3, d + 6), (w // 2 + 4, d + 9), (w // 2 - 3, d + 9)], fill=run)
    for i in range(n):
        b = bead(d, colour)
        img.alpha_composite(b, (2 + i * (d + gap) - 1, 0))
    return img


def injector(L=78):
    """Aluminium hand injector, lying on the bench, nozzle to the left: conical nozzle, barrel
    with a lit band, end cap, plunger rod and T-handle."""
    h = 16
    img = Image.new("RGBA", (L, h))
    d = ImageDraw.Draw(img)
    bx0, bx1 = 10, L - 22
    d.polygon([(0, 7), (10, 3), (10, 12), (0, 9)], fill=ALU["mid"])         # nozzle
    d.line([(1, 7), (10, 4)], fill=ALU["hi"])
    d.rectangle([bx0, 2, bx1, 13], fill=ALU["base"])                        # barrel
    d.line([(bx0, 4), (bx1, 4)], fill=ALU["hi"]); d.line([(bx0, 5), (bx1, 5)], fill=ALU["hi"])
    d.line([(bx0, 12), (bx1, 12)], fill=ALU["lo"]); d.line([(bx0, 13), (bx1, 13)], fill=ALU["deep"])
    for x in (bx0 + 2, bx1 - 3):                                           # crimp rings
        d.line([(x, 2), (x, 13)], fill=ALU["lo"])
    d.rectangle([bx1 + 1, 4, bx1 + 3, 11], fill=ALU["mid"])                 # end cap
    d.rectangle([bx1 + 4, 7, L - 6, 8], fill=(70, 74, 80))                  # plunger rod
    d.line([(bx1 + 4, 7), (L - 6, 7)], fill=ALU["hi"])
    d.rectangle([L - 5, 0, L - 2, 15], fill=(34, 30, 30))                   # T-handle
    d.line([(L - 5, 0), (L - 5, 15)], fill=(80, 70, 64))
    return img


def dye_bottle(colour, h=26):
    """Plastisol colourant squeeze bottle: translucent white body showing the colour inside,
    pointed dispensing cap, plain label band (no invented brand)."""
    col = BEAD_COLOURS[colour][0] if isinstance(colour, str) else colour
    w = 12
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    d.polygon([(5, 0), (7, 0), (8, 5), (4, 5)], fill=tuple(int(c * 0.8) for c in col))   # nozzle cap
    d.rectangle([3, 5, 9, 7], fill=tuple(int(c * 0.65) for c in col))
    d.rounded_rectangle([0, 7, w - 1, h - 1], 2, fill=(222, 218, 210))
    d.rectangle([1, 11, w - 2, h - 2], fill=tuple(int(c * 0.9) for c in col))           # colour seen through
    d.rectangle([1, 15, w - 2, 21], fill=(238, 232, 220))                               # label band
    d.line([(3, 17), (8, 17)], fill=(120, 110, 100)); d.line([(3, 19), (6, 19)], fill=(150, 140, 130))
    d.line([(1, 8), (1, h - 3)], fill=(250, 248, 242))                                  # highlight
    d.line([(w - 1, 9), (w - 1, h - 2)], fill=(150, 146, 140))
    return img


def plastisol_cup(w=22, h=24):
    """Glass measuring cup with warm, milky liquid plastisol; measure marks and a handle."""
    img = Image.new("RGBA", (w + 6, h))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], fill=(200, 214, 220, 70), outline=(220, 232, 236, 190))
    d.rectangle([1, 8, w - 2, h - 2], fill=(232, 222, 206, 235))
    d.line([(1, 8), (w - 2, 8)], fill=(250, 244, 232))
    for y in (6, 12, 18):
        d.line([(w - 6, y), (w - 2, y)], fill=(160, 70, 60, 200))
    d.arc([w - 4, 4, w + 5, 16], -90, 90, fill=(220, 232, 236, 190), width=2)
    d.line([(2, 1), (2, h - 3)], fill=(255, 255, 255, 140))
    return img


def tackle_box(w=64, h=26, seed=4):
    """Open clear-lid tray box with compartments: beads, a few floats, split shot."""
    rng = np.random.default_rng(seed)
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], fill=(44, 60, 66), outline=(24, 32, 36))
    cols_, rows_ = 6, 2
    cw, chh = (w - 4) // cols_, (h - 4) // rows_
    names = list(BEAD_COLOURS)
    for i in range(cols_):
        for j in range(rows_):
            x0, y0 = 2 + i * cw, 2 + j * chh
            d.rectangle([x0, y0, x0 + cw - 2, y0 + chh - 2], fill=(28, 38, 42))
            k = (i + j * cols_) % 7
            if k < 5:
                for _ in range(4):
                    b = bead(4, names[k])
                    img.alpha_composite(b, (int(x0 + rng.integers(0, max(1, cw - 6))), int(y0 + rng.integers(0, max(1, chh - 6)))))
            elif k == 5:                                                  # stick floats
                d.line([(x0 + 2, y0 + 3), (x0 + cw - 4, y0 + 3)], fill=(236, 86, 58))
                d.line([(x0 + 2, y0 + 6), (x0 + cw - 4, y0 + 6)], fill=(243, 233, 210))
            else:                                                         # split shot
                for _ in range(6):
                    d.point((x0 + rng.integers(1, cw - 3), y0 + rng.integers(1, chh - 3)), fill=(120, 124, 130))
    d.line([(1, 1), (w - 2, 1)], fill=(90, 116, 124))
    return img


# ------------------------------------------------------------------ the river (no mountains)
class WoodlandRiver(E.RiverWorld):
    """RiverWorld whose far bank is a rolling hardwood canopy + pines (no ridge/mountain line),
    as Southern Ontario rivers look."""

    def _build_back(self):
        p, w, H = self.p, self.w, self.horizon
        img = Image.fromarray(E.dither_grad(w, H, p["sky"]).clip(0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        sx, sy, sr, scol = p["sun"]
        if sr:
            for k, al in [(3.0, 30), (2.0, 50), (1.4, 80)]:
                d.ellipse([sx - sr * k, sy - sr * k, sx + sr * k, sy + sr * k], fill=scol + (al,))
            d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=scol + (255,))
        for col, base, rmin, rmax, step in [(p["ridge"][0], H - 14, 9, 15, 10), (p["ridge"][1], H - 6, 7, 12, 8)]:
            x = -8
            while x < w + 8:
                r = int(self.rng.integers(rmin, rmax))
                d.ellipse([x - r, base - r, x + r, base + r], fill=col + (255,))
                x += int(self.rng.integers(step - 3, step + 4))
            d.rectangle([0, base, w, H], fill=col + (255,))
        for row, (dark, h0, gap) in enumerate([(p["pine"][0], 30, (14, 34)), (p["pine"][1], 20, (5, 11))]):
            x = -6
            while x < w + 6:
                h = int(h0 + self.rng.integers(-5, 8))
                tr = E.conifer(h, dark, tuple(min(255, v + 14) for v in dark), True)
                img.alpha_composite(tr, (int(x), H - h - 1 + row * 2))
                x += int(self.rng.integers(*gap))
        return img
