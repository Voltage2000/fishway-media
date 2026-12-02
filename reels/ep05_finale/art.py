"""Art for After Dark EP05 'Don't Look Back' (finale), all on EP03's 216x384 art grid.

- Cal and Brody are the EP03 wide-shot sprites, cut into a simple rig (body + two legs) so they
  can really walk and run. Legs swing about the hip; the body leans and bobs. Rotations are
  nearest-neighbour on the art grid, as EP03's own glitch frames were, so no new pixel sizes.
- Fake Cal is the same sprite drained to EP03's impostor grey, with the established hollow eyes
  and grin painted on, and its head held at a wrong angle. It never uses the run cycle.
- New props (fallen tree, pickup truck, road) are drawn here in the EP03 night palette.
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ep04"))
sys.path.insert(0, os.path.join(HERE, "..", "ep05"))
import ep04 as E  # noqa: E402
import ep05 as A  # noqa: E402  (plates, masks, reeds, grades)

W, H = E.W, E.H
WIDE = E.WIDE
BG = A.BG
OUTLINE = np.array([5, 7, 10], np.float32)


# ------------------------------------------------------------------ sprites + rig
class Sprite:
    """An RGBA cut-out on the art grid with a rig: body above `hip`, legs split at `split`."""

    def __init__(self, rgb, mask, box, hip, split, foot):
        x0, y0, x1, y1 = box
        self.rgb = rgb[y0:y1, x0:x1].astype(np.float32)
        self.a = mask[y0:y1, x0:x1].copy()
        self.x0, self.y0 = x0, y0
        self.hip, self.split, self.foot = hip - y0, split - x0, foot - y0
        h, w = self.a.shape
        yy, xx = np.mgrid[0:h, 0:w]
        self.parts = {
            "body": self.a & (yy < self.hip),
            "legL": self.a & (yy >= self.hip) & (xx < self.split),
            "legR": self.a & (yy >= self.hip) & (xx >= self.split),
        }

    def recolour(self, fn):
        s = Sprite.__new__(Sprite)
        s.__dict__ = dict(self.__dict__)
        s.rgb = fn(self.rgb.copy())
        return s


def _rot(rgb, m, deg, pivot):
    if abs(deg) < 0.5:
        return rgb, m
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    mk = Image.fromarray((m * 255).astype(np.uint8))
    r = np.asarray(im.rotate(deg, Image.NEAREST, center=pivot)).astype(np.float32)
    rm = np.asarray(mk.rotate(deg, Image.NEAREST, center=pivot)) > 127
    return r, rm


def pose(sp, legs=(0.0, 0.0), lean=0.0, bob=0, head=0.0, lift=(0, 0), neck=None):
    """Return (rgb, mask, ox, oy) of the posed sprite, padded so rotations are not clipped."""
    h, w = sp.a.shape
    P = 24
    rgb = np.zeros((h + 2 * P, w + 2 * P, 3), np.float32)
    msk = np.zeros((h + 2 * P, w + 2 * P), bool)
    hipy = sp.hip + P
    layers = []
    for name, ang, lf in (("legR", legs[1], lift[1]), ("legL", legs[0], lift[0])):
        m = np.zeros_like(msk)
        m[P:P + h, P:P + w] = sp.parts[name]
        c = np.zeros_like(rgb)
        c[P:P + h, P:P + w] = sp.rgb
        cx = (sp.split - 7 if name == "legL" else sp.split + 7) + P
        c, m = _rot(c, m, ang, (cx, hipy))
        if lf:
            c, m = np.roll(c, -lf, 0), np.roll(m, -lf, 0)
        layers.append((c, m))
    # the leg swinging back is drawn behind the body, the leg swinging forward in front
    back, front = (layers[0], layers[1]) if legs[0] <= legs[1] else (layers[1], layers[0])
    bm = np.zeros_like(msk)
    bm[P:P + h, P:P + w] = sp.parts["body"]
    bc = np.zeros_like(rgb)
    bc[P:P + h, P:P + w] = sp.rgb
    if head and neck is not None:                                    # tilt the head alone
        ny = neck[1] - sp.y0 + P
        hm = bm.copy()
        hm[ny:] = False
        hc, hm2 = _rot(bc, hm, head, (neck[0] - sp.x0 + P, ny))
        bm2 = bm.copy()
        bm2[:ny] = False
        bc = np.where(hm2[..., None], hc, bc)
        bm = bm2 | hm2
    bc, bm = _rot(bc, bm, lean, (sp.split + P, hipy))
    for c, m in (back, (bc, bm), front):
        rgb[m] = c[m]
        msk |= m
    if bob:
        rgb, msk = np.roll(rgb, -bob, 0), np.roll(msk, -bob, 0)
    return rgb, msk, sp.x0 - P, sp.y0 - P


def gait(t, kind="run", rate=None, phase=0.0):
    """Leg angles/lean/bob for a walk or a run (characters face left; travel is to the left)."""
    if kind == "stand":
        return dict(legs=(0, 0), lean=0, bob=0)
    rate = rate or (1.7 if kind == "walk" else 3.4)                  # strides per second
    p = 2 * np.pi * (t * rate + phase)
    amp = 16 if kind == "walk" else 30
    s = np.sin(p)
    legs = (amp * s, -amp * s)
    lift = (int(round(max(0, -s) * (1 if kind == "walk" else 3))), int(round(max(0, s) * (1 if kind == "walk" else 3))))
    bob = int(round(abs(np.cos(p)) * (1 if kind == "walk" else 3)))
    lean = 3 if kind == "walk" else 9                                 # forward = toward the left
    return dict(legs=legs, lean=lean, bob=bob, lift=lift)


def place(base, posed, x, y, alpha=1.0, clip_y=None):
    """Draw a posed sprite with its original foot point moved by (x, y) art pixels.
    clip_y hides everything below that screen row (a character still behind the bank/tree)."""
    rgb, m, ox, oy = posed
    if clip_y is not None:
        m = m.copy()
        rows = np.arange(m.shape[0])[:, None] + int(round(oy + y))
        m &= rows < clip_y
    out = base.copy()
    X, Y = int(round(ox + x)), int(round(oy + y))
    h, w = m.shape
    xs0, ys0 = max(0, -X), max(0, -Y)
    xs1, ys1 = min(w, W - X), min(h, H - Y)
    if xs1 <= xs0 or ys1 <= ys0:
        return out
    sub = m[ys0:ys1, xs0:xs1]
    reg = out[Y + ys0:Y + ys1, X + xs0:X + xs1]
    reg[sub] = reg[sub] * (1 - alpha) + rgb[ys0:ys1, xs0:xs1][sub] * alpha
    return out


def shadow(base, cx, gy, w, k=0.5):
    out = base.copy()
    for dy in range(-1, 2):
        y = gy + dy
        if 0 <= y < H:
            ww = w - abs(dy) * 4
            x0, x1 = int(max(0, cx - ww / 2)), int(min(W, cx + ww / 2))
            out[y, x0:x1] *= (1 - k)
    return out


CAL = Sprite(WIDE, A.CAL_M, (38, 208, 98, 326), hip=296, split=68, foot=322)
BRODY = Sprite(WIDE, A.BRODY_M, (96, 188, 208, 328), hip=284, split=145, foot=322)


def _remove_phone(sp):
    """EP03's wide shot has Brody holding his phone up. This story has no phones:
    paint the screen over with his palm, and drop the dark background fringe the cut-out
    picked up above his hand (it showed as dark spikes when he moves)."""
    b, m = sp.rgb, sp.a
    for y in range(63, 74):
        palm = b[y, 7:10].mean(0)
        for x in range(10, 16):
            if m[y, x] and b[y, x].mean() < 62:
                b[y, x] = palm * (0.92 + 0.08 * ((x + y) % 2))
    for y in range(44, 62):
        for x in range(0, 19):
            if m[y, x] and b[y, x].mean() < 50:
                m[y, x] = False
    sp.parts = {k: v & m for k, v in sp.parts.items()}
    return sp


def _trim_halo(sp, tol=28):
    """Drop cut-out pixels that are really the night background (connected to the outside),
    so no dark patch travels with a character over a new background."""
    from scipy import ndimage as nd
    x0, y0 = sp.x0, sp.y0
    h, w = sp.a.shape
    d = np.abs(WIDE[y0:y0 + h, x0:x0 + w] - BG[y0:y0 + h, x0:x0 + w]).sum(2)
    cand = sp.a & (d < tol)
    free = cand | ~sp.a
    lab, _ = nd.label(free)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    out = np.isin(lab, list(edge)) & cand
    sp.a = sp.a & ~out
    sp.parts = {k: v & sp.a for k, v in sp.parts.items()}
    return sp


BRODY = _trim_halo(_remove_phone(BRODY))

CAL_NECK = (66, 262)
BRODY_NECK = (140, 245)


# ------------------------------------------------------------------ Fake Cal
def _fake_rgb(rgb):
    g = A.impostor(rgb, 1.0) * 1.08
    return g


def _paint_face(sp):
    """EP03's established impostor face on the wide sprite: hollow eyes, the long grin."""
    a = sp.rgb
    ox, oy = sp.x0, sp.y0
    skin = np.array([168, 172, 176], np.float32)
    for y in range(244, 260):                                      # pale, flat skin
        for x in range(55, 79):
            if sp.a[y - oy, x - ox] and E.np.mean(WIDE[y, x]) > 60:
                a[y - oy, x - ox] = skin * (0.9 + 0.1 * ((x + y) % 2))
    hole = np.array([2, 2, 4], np.float32)
    for (ex, ey) in ((57, 245), (67, 245)):                         # eyes: tall black holes
        for dy in range(0, 6):
            for dx in range(0, 5 if dy in (1, 2, 3, 4) else 3):
                xx = ex + dx + (0 if dy in (1, 2, 3, 4) else 1)
                a[ey + dy - oy, xx - ox] = hole
        a[ey + 2 - oy, ex + 2 - ox] = np.array([210, 214, 220])   # a pinpoint of light
    # the grin: too wide, ear to ear, rows of teeth
    pts = [(56, 253), (57, 254), (58, 255)] + [(x, 256) for x in range(59, 75)] + [(75, 255), (76, 254), (77, 253)]
    for (x, y) in pts:
        a[y - oy, x - ox] = hole
        a[y - 2 - oy, x - ox] = hole
    for (x, y) in pts:
        a[y - 1 - oy, x - ox] = np.array([214, 210, 196]) if x % 2 else np.array([120, 118, 112])
    return sp


FAKE = _paint_face(CAL.recolour(_fake_rgb))


# ------------------------------------------------------------------ backgrounds
def forest(dx=0.0, k=0.95):
    """EP03's forest strip (seamless), scrolled by dx art pixels, a little brighter than EP05."""
    tile = A.BGTILE
    n = tile.shape[1]
    x = int(round(dx)) % n
    big = np.concatenate([tile, tile, tile], 1)
    a = big[:, x:x + W].copy()
    return A.night(a, k)


def ground(a, gy=322, col=(22, 26, 30), tex=0.0, dx=0.0):
    """A walkable bank/trail band under the characters, with moonlit grit."""
    out = a.copy()
    rng = np.random.default_rng(7)
    pts = rng.integers(0, 4000, (260, 2))
    for y in range(gy - 4, H):
        k = np.clip((y - gy + 4) / 8, 0, 1)
        out[y] = out[y] * (1 - k) + np.array(col) * k * (1.0 - 0.25 * (y - gy) / (H - gy))
    for (px, py) in pts:
        x = int((px + dx * (0.9 + 0.2 * (py % 3) / 2)) % 4000) * W // 4000
        y = gy + 2 + py % (H - gy - 2)
        out[y, x % W] = out[y, x % W] * 0.5 + np.array([48, 56, 64]) * 0.5
    out[gy - 1:gy + 1] = out[gy - 1:gy + 1] * 0.7 + np.array([34, 42, 52]) * 0.3
    return out


def moon(a, x=150, y=60, k=0.25):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - x) / 160.0) ** 2 + ((yy - y) / 240.0) ** 2)
    g = np.clip(1 - d, 0, 1)[..., None]
    return a * (1 + g * k) + g * np.array([10, 16, 26]) * k


def headlamp(a, x, y, k=1.0, r=46):
    """Brody's headlamp: a warm pool that makes the faces readable."""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - x) / r) ** 2 + ((yy - y) / (r * 1.4)) ** 2)
    g = (np.clip(1 - d, 0, 1) ** 1.5)[..., None] * k
    return a * (1 + g * 0.9) + g * np.array([40, 32, 18])


# ------------------------------------------------------------------ fallen tree
def fallen_tree(w=236, h=44, seed=3):
    """A big fallen trunk lying along the bank: moonlit bark on top, black underside,
    a root plate at the left end and broken branches. Shaded with EP03-style dither."""
    rng = np.random.default_rng(seed)
    top = 22
    rgb = np.zeros((h + top + 4, w, 3), np.float32)
    m = np.zeros((h + top + 4, w), bool)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    bark = np.array([44, 44, 46], np.float32)
    tones = np.array([0.25, 0.45, 0.7, 1.0, 1.4])
    for x in range(14, w):
        th = int(round(h * (1.0 - 0.22 * (x - 14) / (w - 14))))
        y0 = top + (h - th) + int(round(np.sin(x * 0.025) * 1.2))
        for y in range(y0, top + h):
            u = (y - y0) / max(1, th - 1)
            v = 1.25 - 1.1 * u ** 0.8                                     # round: lit top, dark belly
            if ((x * 5 + (y - y0) * 17) // 7) % 6 == 0:                   # long bark grooves
                v -= 0.35
            q = int(np.clip(round((v - 0.25) / 1.15 * 4 + bayer[y % 4, x % 4] - 0.5), 0, 4))
            c = bark * tones[q]
            if u < 0.22 and ((x // 5) * 3 + y) % 7 < 2:
                c = c * 0.6 + np.array([26, 40, 30])                        # moss on top
            rgb[y, x] = c
            m[y, x] = True
        rgb[y0, x] = np.array([96, 104, 112])                                 # moonlit rim
        rgb[top + h - 1, x] = OUTLINE
    # root plate (left end): a ragged disc of roots and earth, taller than the trunk
    cy = top + h // 2 + 2
    for y in range(0, top + h + 2):
        for x in range(0, 22):
            r = np.hypot((x - 12) / 12.0, (y - cy) / (h * 0.85))
            if r < 1.0 and rng.random() < 0.92 - r * 0.4:
                rgb[y, x] = np.array([30, 27, 25]) * (1.15 - 0.6 * (y / (top + h)))
                m[y, x] = True
    for k in range(5):                                                       # root tendrils
        x, y = 4 + k * 3, cy + int(rng.integers(-16, 16))
        for j in range(8):
            xx = x - j
            if 0 <= xx < w and 0 <= y < m.shape[0]:
                rgb[y, xx] = np.array([34, 30, 28])
                m[y, xx] = True
            y += int(rng.integers(-1, 2))
    # broken branches sticking up
    for bx, ln, lean in ((80, 20, 0.35), (150, 14, -0.25), (196, 10, 0.4)):
        for k in range(ln):
            x, y = int(bx + k * lean), top + 2 - k + 6
            if 0 <= y:
                rgb[y, x:x + 3] = np.array([38, 36, 36])
                rgb[y, x] = np.array([84, 90, 98])
                m[y, x:x + 3] = True
    return rgb, m


LOG = fallen_tree()


def put_log(base, x, gy):
    rgb, m = LOG
    out = base.copy()
    h, w = m.shape
    y = gy - h + 2
    x0, x1 = max(0, x), min(W, x + w)
    if x1 <= x0:
        return out
    sub = m[:, x0 - x:x1 - x]
    reg = out[y:y + h, x0:x1]
    reg[sub] = rgb[:, x0 - x:x1 - x][sub]
    return out


# ------------------------------------------------------------------ pickup truck (faces left)
TRUCK_W, TRUCK_H = 290, 118


def _truck():
    w, h = TRUCK_W, TRUCK_H
    rgb = np.zeros((h, w, 3), np.float32)
    m = np.zeros((h, w), bool)
    body = np.array([36, 58, 50], np.float32)                       # deep forest green
    gy = h - 1
    wr = 19
    wheels = [(52, gy - wr), (232, gy - wr)]
    yy, xx = np.mgrid[0:h, 0:w]

    def fill(mask, col):
        rgb[mask] = col
        m[mask] = True

    # silhouette (front at left): hood x 2-78, cab x 78-170, bed x 170-288
    hood = (xx >= 2) & (xx < 80) & (yy >= 40 + (80 - xx) * 0.08) & (yy < gy - 14)
    cab = (xx >= 78) & (xx < 172) & (yy >= 8 + np.clip((110 - xx) * 0.9, 0, 30)) & (yy < gy - 14)
    bed = (xx >= 170) & (xx < 288) & (yy >= 42) & (yy < gy - 14)
    sh = hood | cab | bed
    # shading in the EP03 manner: a few flat tones mixed by an ordered dither, not a smooth ramp
    v = 1.2 - 0.75 * (yy - 8) / (h - 8)
    v = v + 0.32 * ((yy >= 54) & (yy < 57)) - 0.18 * ((yy >= 57) & (yy < 60))      # body crease
    v = v - 0.28 * (yy >= gy - 30)                                                 # rocker panel
    v = v + 0.10 * np.sin(xx * 0.05)                                               # slow reflections
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    tones = np.array([0.42, 0.62, 0.84, 1.08, 1.42])
    q = np.clip((v - 0.42) / (1.42 - 0.42) * 4 + bayer[yy % 4, xx % 4] - 0.5, 0, 4).round().astype(int)
    fill(sh, (body[None, None, :] * tones[q][..., None])[sh])
    mud = sh & (yy >= gy - 26) & (np.random.default_rng(5).random((h, w)) < 0.22)
    rgb[mud] = np.array([30, 28, 24])
    # wheel arches cut out
    for (cx, cy) in wheels:
        arch = (xx - cx) ** 2 + (yy - cy) ** 2 < (wr + 4) ** 2
        rgb[arch & sh] = np.array([8, 10, 12])
    # windows
    win = (xx >= 86) & (xx < 166) & (yy >= 14 + np.clip((114 - xx) * 0.9, 0, 30)) & (yy < 44)
    fill(win, np.array([14, 20, 26]))
    pillar = win & (xx >= 124) & (xx < 129)
    rgb[pillar] = body * 0.7
    refl = win & (((xx - yy) % 23) < 3)
    rgb[refl] = np.array([38, 50, 62])
    # outline
    edge = sh & ~(np.roll(sh, 1, 0) & np.roll(sh, -1, 0) & np.roll(sh, 1, 1) & np.roll(sh, -1, 1))
    rgb[edge] = OUTLINE
    # moonlit top edges
    topedge = sh & ~np.roll(sh, 1, 0)
    rgb[np.roll(topedge, 1, 0) & sh] = body * 1.9
    # details: door seams, handle, mirror, bed rail, bumper, lights
    for x in (124, 168):
        rgb[46:gy - 16, x] = body * 0.45
    rgb[54:56, 132:140] = np.array([120, 128, 132])
    rgb[52:56, 92:100] = np.array([100, 108, 112])
    fill((xx >= 74) & (xx < 84) & (yy >= 34) & (yy < 42), body * 0.8)               # mirror
    rgb[42:44, 172:286] = body * 1.6
    fill((xx >= 0) & (xx < 14) & (yy >= gy - 24) & (yy < gy - 16), np.array([120, 126, 130]))  # front bumper
    fill((xx >= 278) & (xx < 290) & (yy >= gy - 24) & (yy < gy - 16), np.array([100, 106, 110]))
    fill((xx >= 2) & (xx < 8) & (yy >= 50) & (yy < 60), np.array([70, 74, 70]))     # headlight (off)
    fill((xx >= 284) & (xx < 288) & (yy >= 48) & (yy < 64), np.array([70, 20, 20]))  # tail light (off)
    rgb[60:62, 186:270] = body * 0.6                                               # FISHWAY-free plain flank
    return rgb, m, wheels, wr


TRUCK = _truck()


def put_truck(base, x, gy, t_wheel=0.0, lights=False, brake=False, dome=0.0, heads=None):
    rgb, m, wheels, wr = TRUCK
    rgb = rgb.copy()
    m = m.copy()
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w]
    for (cx, cy) in wheels:                                          # tyres + turning hubs
        tyre = (xx - cx) ** 2 + (yy - cy) ** 2 < wr ** 2
        rgb[tyre] = np.array([10, 11, 13])
        m[tyre] = True
        hub = (xx - cx) ** 2 + (yy - cy) ** 2 < 8 ** 2
        rgb[hub] = np.array([70, 76, 82])
        ang = np.arctan2(yy - cy, xx - cx) - t_wheel
        spoke = hub & ((np.mod(ang, np.pi / 2.5) < 0.35)) & ((xx - cx) ** 2 + (yy - cy) ** 2 > 4)
        rgb[spoke] = np.array([30, 34, 38])
        rim = ((xx - cx) ** 2 + (yy - cy) ** 2 < (wr) ** 2) & ((xx - cx) ** 2 + (yy - cy) ** 2 >= (wr - 2) ** 2) & (yy < cy)
        rgb[rim] = np.array([34, 38, 44])
    if dome > 0:                                                     # cab light on: who's inside
        win = (xx >= 86) & (xx < 166) & (yy >= 14 + np.clip((114 - xx) * 0.9, 0, 30)) & (yy < 44)
        rgb[win] = rgb[win] * (1 - dome) + np.array([120, 104, 70]) * dome
    if heads is not None and dome > 0:
        win = (xx >= 86) & (xx < 166) & (yy >= 14 + np.clip((114 - xx) * 0.9, 0, 30)) & (yy < 44)
        for (hx, hrgb, hm) in heads:                                 # head silhouettes in the window
            hh, hw = hm.shape
            y0 = 46 - hh
            hw = min(hw, w - hx)
            wsub = win[y0:y0 + hh, hx:hx + hw] & hm[:, :hw]
            reg = rgb[y0:y0 + hh, hx:hx + hw]
            reg[wsub] = hrgb[:, :hw][wsub]
    if lights:
        rgb[50:60, 2:8] = np.array([255, 246, 210])
    if brake or lights:
        rgb[48:64, 284:288] = np.array([255, 60, 50]) if brake else np.array([200, 40, 36])
    out = base.copy()
    if lights:                                                       # headlight beam onto the road (left)
        Y, X = np.mgrid[0:H, 0:W]
        bx, by = x + 4, gy - h + 55
        dxp = bx - X
        cone = (dxp > 0) & (np.abs(Y - by - dxp * 0.18) < 6 + dxp * 0.22)
        g = np.clip(1 - dxp / 220.0, 0, 1) * cone
        out = out * (1 + g[..., None] * 1.3) + g[..., None] * np.array([40, 38, 30])
    if brake or lights:
        Y, X = np.mgrid[0:H, 0:W]
        d = np.sqrt(((X - (x + 288)) / 40.0) ** 2 + ((Y - (gy - h + 56)) / 30.0) ** 2)
        g = np.clip(1 - d, 0, 1)[..., None] * (0.9 if brake else 0.5)
        out = out * (1 + g * 0.6) + g * np.array([70, 6, 6])
    X0, Y0 = int(round(x)), gy - h + 1
    xs0, xs1 = max(0, -X0), min(w, W - X0)
    if xs1 > xs0:
        sub = m[:, xs0:xs1]
        reg = out[Y0:Y0 + h, X0 + xs0:X0 + xs1]
        reg[sub] = rgb[:, xs0:xs1][sub]
        # shadow under the truck
        out[gy - 1:gy + 2, max(0, X0 + 6):max(0, min(W, X0 + w - 4))] *= 0.45
    return out


def flip(sp):
    """Mirror a sprite in place (same box): Cal/Brody turning to face right."""
    s = Sprite.__new__(Sprite)
    s.__dict__ = dict(sp.__dict__)
    s.rgb = sp.rgb[:, ::-1].copy()
    s.a = sp.a[:, ::-1].copy()
    w = sp.a.shape[1]
    s.split = w - sp.split
    s.parts = {"body": sp.parts["body"][:, ::-1].copy(), "legL": sp.parts["legR"][:, ::-1].copy(),
               "legR": sp.parts["legL"][:, ::-1].copy()}
    return s


def mirror_neck(sp, neck):
    return (sp.x0 + (sp.a.shape[1] - 1 - (neck[0] - sp.x0)), neck[1])


CAL_R, BRODY_R = flip(CAL), flip(BRODY)

FEW = A._blades(21, 5, sides=False)


# ================================================================== revision: depth, light, escape
def _trunks(seed=17, n=14, span=900):
    rng = np.random.default_rng(seed)
    lo, hi = (10, 24) if n > 6 else (20, 36)
    return [dict(x=rng.uniform(0, span), w=int(rng.integers(lo, hi)), lean=rng.uniform(-0.04, 0.04),
                 tone=rng.uniform(0.6, 1.0)) for _ in range(n)]


TRUNKS_MID = _trunks(17, 11)
TRUNKS_NEAR = _trunks(29, 4)
_BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def _draw_trunks(a, trunks, dx, par, gy, dark, rim, span=900):
    yy = np.arange(H)
    out = a
    for tr in trunks:
        x0 = (tr["x"] + dx * par) % span - 60
        if x0 > W + 20 or x0 < -40:
            continue
        for y in range(0, gy):
            cx = x0 + tr["lean"] * (gy - y)
            flare = 1.0 + 0.5 * max(0.0, (y - (gy - 30)) / 30.0)            # roots spread at the base
            xa, xb = int(round(cx - tr["w"] * (flare - 1) / 2)), int(round(cx + tr["w"] * (flare + 1) / 2))
            if xb < 0 or xa >= W:
                continue
            xa2, xb2 = max(0, xa), min(W, xb)
            if xb2 - xa2 < 5:                                  # no thin slivers at the frame edge
                continue
            seg = np.array(dark, np.float32) * tr["tone"]
            row = out[y, xa2:xb2]
            row[:] = seg
            for x in range(xa2, xb2):                          # bark dither
                if _BAY[y % 4, x % 4] < 0.25 and (x - xa) > 1:
                    out[y, x] = seg * 0.7
            if 0 <= xb - 1 < W:                                # moon rim on the right edge
                out[y, xb - 1] = np.array(rim, np.float32) * (0.6 + 0.4 * (y / gy))
    return out


def deep_forest(dx=0.0, gy=322, mist=1.0, t=0.0):
    """EP03's forest with depth: far trees in mist, moon shafts, mid and near trunks with rim light
    (each layer at its own parallax), and ground fog. Same palette, same pixel grid."""
    far = forest(dx * 0.35, 0.62)
    yy = np.arange(H)[:, None, None]
    haze = np.clip(1 - np.abs(yy - 230) / 120.0, 0, 1) * 0.55 * mist
    a = far * (1 - haze) + np.array([30, 42, 58]) * haze
    # moon shafts falling from the upper right
    Y, X = np.mgrid[0:H, 0:W]
    shaft = np.zeros((H, W))
    for k, (x0, wd) in enumerate(((150, 16), (100, 9), (40, 12))):
        d = np.abs((X - x0 - (dx * 0.35) % 60 * 0) + (Y * 0.42) - 60)
        shaft += np.clip(1 - d / wd, 0, 1) * (0.10 + 0.04 * k) * np.clip(1 - Y / 330.0, 0, 1)
    a = a + shaft[..., None] * np.array([70, 90, 120])
    a = _draw_trunks(a, TRUNKS_MID, dx, 0.7, gy - 10, (14, 18, 24), (52, 66, 86))
    a = ground(a, gy, col=(20, 24, 28), dx=dx)
    # ground fog drifting
    fog = np.clip(1 - np.abs(yy - (gy - 6)) / 26.0, 0, 1)[..., 0]
    wav = 0.6 + 0.4 * np.sin(X * 0.05 + t * 0.8 + dx * 0.02) * np.sin(X * 0.013 - t * 0.5)
    f = (fog * wav * 0.35 * mist)[..., None]
    a = a * (1 - f) + np.array([60, 74, 92]) * f
    return a


def near_trunks(a, dx, gy=322):
    return _draw_trunks(a, TRUNKS_NEAR, dx, 1.6, H, (5, 6, 9), (34, 44, 58))


# ------------------------------------------------------------------ the truck from behind
def truck_rear(a, cx, bottom, w, brake=1.0, heads=True):
    """The pickup seen from behind, drawn at any size directly on the grid (no resampling)."""
    out = a.copy()
    w = max(6, int(round(w)))
    h = int(round(w * 0.62))
    x0, y0 = int(round(cx - w / 2)), int(round(bottom - h))
    body = np.array([30, 48, 42], np.float32)

    def rect(xa, ya, xb, yb, col):
        xa, xb = max(0, int(xa)), min(W, int(xb))
        ya, yb = max(0, int(ya)), min(H, int(yb))
        if xb > xa and yb > ya:
            out[ya:yb, xa:xb] = col

    # glow from the tail lights onto the road first
    Y, X = np.mgrid[0:H, 0:W]
    for lx in (x0 + w * 0.06, x0 + w * 0.94):
        d = np.sqrt(((X - lx) / (w * 0.9 + 6)) ** 2 + ((Y - (y0 + h * 0.5)) / (w * 0.6 + 6)) ** 2)
        g = np.clip(1 - d, 0, 1)[..., None] * 0.9 * brake
        out = out * (1 + g * 0.5) + g * np.array([90, 6, 6])
    cab_top = y0
    rect(x0 + w * 0.16, cab_top, x0 + w * 0.84, y0 + h * 0.42, body * 0.9)          # cab
    rect(x0 + w * 0.22, cab_top + h * 0.06, x0 + w * 0.78, y0 + h * 0.36, (16, 20, 24))  # rear window
    if heads and w > 30:
        for hx in (0.36, 0.64):                                                  # two heads inside
            r = w * 0.08
            hcx, hcy = x0 + w * hx, y0 + h * 0.33
            m = ((X - hcx) / r) ** 2 + ((Y - hcy) / (r * 1.1)) ** 2 < 1
            m &= Y < y0 + h * 0.36
            out[m] = np.array([6, 6, 8])
    rect(x0, y0 + h * 0.40, x0 + w, y0 + h * 0.80, body)                           # tailgate + bed sides
    rect(x0, y0 + h * 0.40, x0 + w, y0 + h * 0.43, body * 1.7)
    rect(x0 + w * 0.3, y0 + h * 0.55, x0 + w * 0.7, y0 + h * 0.6, body * 0.6)
    rect(x0 - 1, y0 + h * 0.80, x0 + w + 1, y0 + h * 0.88, (70, 74, 78))           # bumper
    rect(x0 + w * 0.04, y0 + h * 0.86, x0 + w * 0.24, bottom, (6, 7, 8))            # tyres
    rect(x0 + w * 0.76, y0 + h * 0.86, x0 + w * 0.96, bottom, (6, 7, 8))
    lc = np.array([255, 70, 56]) * (0.55 + 0.45 * brake)
    rect(x0, y0 + h * 0.44, x0 + max(2, w * 0.09), y0 + h * 0.72, lc)              # tail lights
    rect(x0 + w - max(2, w * 0.09), y0 + h * 0.44, x0 + w, y0 + h * 0.72, lc)
    return out


def silhouette(posed, rim=(150, 20, 20), side=-1):
    """A posed sprite as a black shape with a red rim (back-lit by the tail lights)."""
    rgb, m, ox, oy = posed
    s = np.zeros_like(rgb) + np.array([3, 2, 3])
    edge = m & ~np.roll(m, side, 1)
    top = m & ~np.roll(m, 1, 0)
    s[edge | top] = rim
    return s, m, ox, oy
