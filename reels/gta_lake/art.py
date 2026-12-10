"""Pixel-art painters for the lake world. Each returns an RGBA PIL image at its own pixel density.
All painters are seeded, so a layer looks identical in every frame and every render."""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from world import (W, H, HOR, fbm1, fbm2, ramp, quant, dither, to_img, haze, mix, rng0, atmos)


# ------------------------------------------------------------------ edge light helpers
def edge(alpha, dx, dy):
    """Opaque pixels whose neighbour in direction (dx, dy) is transparent."""
    a = alpha > 0
    n = np.zeros_like(a)
    h, w = a.shape
    ys = slice(max(0, -dy), h - max(0, dy))
    xs = slice(max(0, -dx), w - max(0, dx))
    yd = slice(max(0, dy), h - max(0, -dy))
    xd = slice(max(0, dx), w - max(0, -dx))
    n[ys, xs] = a[yd, xd]
    return a & ~n


def rim(rgb, alpha, col, side, top=1.0, sidek=0.8):
    rgb = rgb.copy()
    t = edge(alpha, 0, -1)
    s = edge(alpha, side, 0)
    rgb[t] = rgb[t] * (1 - top) + np.array(col) * top
    rgb[s & ~t] = rgb[s & ~t] * (1 - sidek) + np.array(col) * sidek
    return rgb


# ------------------------------------------------------------------ trees
def spruce(h, seed, w_ratio=0.36):
    """A black spruce / balsam silhouette: narrow, spiky, tiered. Returns an alpha mask (h x w)."""
    r = rng0(seed)
    w = max(3, int(h * w_ratio)) | 1
    m = np.zeros((h, w), bool)
    cx = w // 2
    tier = max(3, int(h / r.uniform(5, 8)))
    for y in range(h):
        rel = y / max(1, h - 1)
        saw = (y % tier) / tier
        half = rel ** 0.85 * w * 0.5 * (0.45 + 0.55 * saw)
        if y < 2:
            half = 0
        half += r.uniform(-0.6, 0.6)
        half = max(0, min(cx, half))
        lo, hi = int(round(cx - half * r.uniform(0.8, 1.1))), int(round(cx + half * r.uniform(0.8, 1.1)))
        m[y, max(0, lo):min(w, hi + 1)] = True
    m[int(h * 0.9):, cx] = True
    return m


def pine_mask(h, seed):
    """Taller, scruffier tree for skylines (white/red pine crowns poking above the spruce)."""
    r = rng0(seed)
    w = int(h * 0.7) | 1
    m = np.zeros((h, w), bool)
    cx = w // 2
    m[int(h * 0.25):, cx] = True
    for k in range(r.integers(3, 5)):
        y = int(h * r.uniform(0.0, 0.55))
        ln = int(w * r.uniform(0.25, 0.5))
        thick = max(2, int(h * r.uniform(0.07, 0.12)))
        dirn = 1 if r.random() < 0.7 else -1
        x0 = cx
        x1 = cx + dirn * ln
        for yy in range(y, min(h, y + thick)):
            a, b = sorted((x0 - dirn * 2, x1))
            m[yy, max(0, a):min(w, b)] = True
    return m


def plant(alpha_canvas, mask, x, ybase):
    """Stamp a tree mask with its base at (x, ybase) (OR into a bool canvas)."""
    h, w = mask.shape
    x0, y0 = int(x - w // 2), int(ybase - h)
    H_, W_ = alpha_canvas.shape
    xs, ys = max(0, x0), max(0, y0)
    xe, ye = min(W_, x0 + w), min(H_, y0 + h)
    if xs < xe and ys < ye:
        alpha_canvas[ys:ye, xs:xe] |= mask[ys - y0:ye - y0, xs - x0:xe - x0]


def treeline(width, height, profile, tree_h, seed, density=0.7, pines=0.06, floor=None):
    """Dense boreal forest: spruce spires stamped along a ground profile (row per column). Returns bool mask.
    floor: how deep the solid forest mass reaches below the profile (None = to the bottom of the image)."""
    r = rng0(seed)
    m = np.zeros((height, width), bool)
    for x in range(width):                                    # the forest floor mass
        y0 = int(profile[x]) - max(1, int(tree_h * 0.25))
        y1 = height if floor is None else int(profile[x]) + floor
        m[max(0, y0):max(0, y1), x] = True
    x = 0.0
    while x < width:
        xi = int(x)
        th = int(tree_h * r.uniform(0.55, 1.35))
        if r.random() < pines:
            plant(m, pine_mask(int(th * 1.5), int(r.integers(1e9))), xi, profile[xi] + 1)
        else:
            plant(m, spruce(max(4, th), int(r.integers(1e9))), xi, profile[xi] + 1)
        x += max(1.0, tree_h * r.uniform(0.12, 0.32) / density)
    return m


# ------------------------------------------------------------------ sky and sun
def sky(look, seed=1):
    h = HOR + 2
    y = np.arange(h, dtype=np.float32)[:, None] / HOR
    v = np.repeat(y, W, 1)
    yy, xx = np.mgrid[0:h, 0:W].astype(np.float32)
    sx, sy = W * look.sun_x, HOR - 30
    dist = np.sqrt(((xx - sx) / 1.0) ** 2 + ((yy - sy) * 1.6) ** 2)
    glow = np.exp(-dist / 150.0)
    v = np.clip(v + glow * 0.16, 0, 1)
    rgb = ramp(look.sky, quant(v, 46, dither(h, W) * 0.9))
    halo = np.exp(-dist / 46.0)
    rgb = rgb + (np.array([255, 236, 190]) - rgb) * (quant(halo, 8, dither(h, W)) * 0.75)[..., None]
    sun = dist < 20
    rgb[sun] = (255, 246, 214)
    rgb[(dist >= 20) & (dist < 22)] = (255, 226, 160)
    return to_img(rgb, np.full((h, W), 255))


def clouds(look, seed, width, ybands, thick, coverage, light_from, scale=26, stretch=5):
    """A strip of sunset clouds: long soft banks with lit pink-gold undersides and lavender tops.
    ybands: [(row, weight)] in canvas rows; returns RGBA (HOR x width)."""
    h = HOR
    lw = max(8, width // stretch)
    n = fbm2(h, lw, seed, scale=scale, octaves=3)
    n = cv2.resize(n, (width, h), interpolation=cv2.INTER_CUBIC)          # stretched: long horizontal banks
    n2 = fbm2(h, width, seed + 7, scale=6, octaves=2)
    band = np.zeros((h, 1), np.float32)
    rows = np.arange(h)[:, None]
    for yb, wgt in ybands:
        band += wgt * np.exp(-((rows - yb) / thick) ** 2)
    dens = n * 1.1 + n2 * 0.08 + band - (1 - coverage)
    a = dens > 0.0
    # how far each cloud pixel is above the cloud's bottom edge -> lit underside
    under = np.zeros_like(dens)
    for k in range(1, 9):
        under += np.vstack([dens[k:], np.full((k, width), -1, np.float32)]) <= 0
    under = under / 8.0
    yy, xx = np.mgrid[0:h, 0:width].astype(np.float32)
    near = np.exp(-np.abs(xx - light_from) / 300.0) * np.clip(yy / h, 0.2, 1) ** 0.7
    lit = quant(np.clip(under * 0.85 + near * 0.55, 0, 1), 5, dither(h, width) * 0.2)
    top_col = np.array((92, 64, 128), np.float32)
    pink = np.array((232, 120, 148), np.float32)
    gold = np.array((255, 206, 146), np.float32)
    col = top_col * (1 - lit[..., None]) + pink * lit[..., None]
    col = col + (gold - col) * np.clip(near * lit * 1.3, 0, 1)[..., None]
    col = col * (0.8 + 0.2 * (yy / h))[..., None]
    alpha = np.where(a, 255, 0)
    return to_img(col, alpha)


# ------------------------------------------------------------------ distant land
def ridge(width, height, seed, base_row, amp, col, look, d, trees=0, rimk=0.6, side=1):
    """Far ridge / hills silhouette with an optional spiky tree skyline."""
    prof = base_row + fbm1(width, seed, 5, 60) * amp
    if trees:
        m = treeline(width, height, prof, trees, seed + 1, density=1.2, pines=0.0)
    else:
        m = np.zeros((height, width), bool)
        for x in range(width):
            m[int(prof[x]):, x] = True
    rgb = np.zeros((height, width, 3), np.float32) + np.array(col, np.float32)
    yy = np.arange(height)[:, None]
    rgb = rgb * (1 - 0.12 * (yy / height))[..., None] + 0
    rgb = rim(rgb, m * 255, look.rim, side, top=rimk * 0.6, sidek=rimk * 0.3)
    rgb = haze(rgb, atmos(d), look.haze_far)
    return to_img(rgb, m * 255)


def island(width, seed, look, d, rock_h, tree_h, side=1, rock_col=(96, 70, 86), cliff=False):
    """A Shield island: a low granite hump (or a small cliff) crowned with dense spruce."""
    r = rng0(seed)
    height = rock_h + int(tree_h * 2.2) + 4
    xs = np.arange(width)
    u = xs / (width - 1)
    hump = np.sin(np.pi * np.clip(u, 0, 1)) ** (0.35 if cliff else 0.7)
    rock_top = height - rock_h * hump - fbm1(width, seed, 4, 20) * rock_h * 0.25
    rock = np.zeros((height, width), bool)
    for x in range(width):
        rock[int(rock_top[x]):, x] = hump[x] > 0.04
    inner = np.clip((u - 0.06) / 0.88, 0, 1)
    tprof = rock_top + 2
    trees = treeline(width, height, tprof, tree_h, seed + 3, density=1.0, pines=0.0, floor=3)
    trees &= (np.sin(np.pi * inner) > 0.18)[None, :]
    m = rock | trees
    rgb = np.zeros((height, width, 3), np.float32)
    rgb[rock] = rock_col
    yy = np.arange(height)[:, None].repeat(width, 1)
    rgb[rock] = rgb[rock] * (0.8 + 0.3 * ((yy[rock] - rock_top.min()) / max(1, rock_h)) * -0.4 + 0.3)[:, None]
    rgb[trees & ~rock] = look.tree
    rgb = rim(rgb, m * 255, look.rim, side, top=0.55, sidek=0.35)
    rgb = haze(rgb, atmos(d), look.haze)
    return to_img(rgb, m * 255)


# ------------------------------------------------------------------ granite (Canadian Shield)
GRANITE = [(0.0, (40, 30, 52)), (0.25, (74, 54, 76)), (0.45, (116, 82, 96)), (0.65, (166, 112, 112)),
           (0.82, (214, 148, 122)), (1.0, (250, 196, 140))]


def granite(h, w, mask, seed, light_side, lit_band=10, warm=1.0, joints=17, base=0.32, streaks=0):
    """Shade a granite mass: blocky facets, near-horizontal sheeting joints, cracks, lichen, warm light on the
    edge that faces the sun. Returns RGB float."""
    r = rng0(seed)
    n = cv2.resize(fbm2(h, max(4, w // 3), seed, scale=22, octaves=2), (w, h), interpolation=cv2.INTER_CUBIC)   # stretched: rock sheets run sideways
    n2 = fbm2(h, w, seed + 11, scale=9, octaves=2)
    gx = np.zeros_like(n)
    gx[:, 1:-1] = n[:, 2:] - n[:, :-2]
    gy = np.zeros_like(n)
    gy[1:-1] = n[2:] - n[:-2]
    # chiselled facets: posterise a large-scale noise into flat plates, each plate gets its own tone,
    # and the plate boundaries become fracture lines
    lev = np.floor((n + 1) * 4.5 + n2 * 0.6).astype(int)
    facet = ((lev * 0.618 + (gx * light_side > 0) * 0.35) % 1.0)
    facet = 0.25 + 0.5 * facet
    bnd = np.zeros_like(mask)
    bnd[:, 1:] |= lev[:, 1:] != lev[:, :-1]
    bnd[1:] |= lev[1:] != lev[:-1]
    # distance from the sunward edge -> warm light band
    m8 = mask.astype(np.uint8)
    if light_side > 0:
        dist = cv2.distanceTransform(np.pad(m8, ((0, 0), (0, 1)), constant_values=0), cv2.DIST_L1, 3)[:, :-1]
    else:
        dist = cv2.distanceTransform(np.pad(m8, ((0, 0), (1, 0)), constant_values=0), cv2.DIST_L1, 3)[:, 1:]
    topd = cv2.distanceTransform(np.pad(m8, ((1, 0), (0, 0)), constant_values=0), cv2.DIST_L1, 3)[1:]
    sunlit = np.clip(1 - (dist + n2 * 6) / lit_band, 0, 1)
    toplit = np.clip(1 - (topd + n2 * 3) / 5, 0, 1)
    v = base + 0.22 * facet + 0.42 * sunlit * warm + 0.22 * toplit + 0.02 * n2
    v = np.where(bnd & mask, v - 0.10, v)
    yy = np.arange(h)[:, None] / h
    v -= 0.10 * yy                                           # bases sit in shadow
    jl = ((np.arange(h)[:, None] + n * 9 + n2 * 2) % joints) < 1.0
    v = np.where(jl & mask, v - 0.2, v)
    v = quant(np.clip(v, 0, 1), 7, dither(h, w) * 0.25)
    rgb = ramp(GRANITE, v)
    # plate-to-plate colour variety: some plates pinker (feldspar), some greyer, a few with a green-grey lichen cast
    hsh = (lev * 0.7548776662) % 1.0
    tint = np.stack([1 + 0.10 * (hsh - 0.5), 1 - 0.04 * (hsh - 0.5), 1 - 0.10 * (hsh - 0.5)], -1)
    rgb = rgb * tint
    grey = (hsh > 0.82)
    rgb[grey & mask] = rgb[grey & mask] * 0.75 + rgb[grey & mask].mean(-1, keepdims=True) * 0.25
    # dark water streaks running down the face below ledges (very typical of Shield cliffs)
    for _ in range(streaks):
        x, y0 = int(r.integers(0, w)), int(r.integers(0, max(1, h // 2)))
        ln, wd = int(r.integers(h // 8, h // 3)), int(r.integers(1, 4))
        for y in range(y0, min(h, y0 + ln)):
            fade = 1 - (y - y0) / ln
            xs_ = slice(max(0, x), min(w, x + wd))
            mm = mask[y, xs_]
            rgb[y, xs_][mm] = rgb[y, xs_][mm] * (1 - 0.28 * fade)
            if r.random() < 0.15:
                x += r.choice([-1, 1])
    # cracks: short vertical-ish dark walks
    for _ in range(int(w * h / 900)):
        x, y = r.integers(0, w), r.integers(0, h)
        for k in range(r.integers(4, 16)):
            if 0 <= y < h and 0 <= x < w and mask[y, x]:
                rgb[y, x] = rgb[y, x] * 0.55
            y += 1
            x += r.choice([-1, 0, 0, 0, 1])
    # lichen: dark crustose spots in shade, orange on lit rock
    sp = r.random((h, w))
    rgb[(sp < 0.012) & mask & (v < 0.5)] = (34, 40, 36)
    rgb[(sp > 0.994) & mask & (v >= 0.55)] = (226, 132, 56)
    return rgb


def cliff(width, height, side, seed, look, d, face_frac=0.6, top_frac=0.22, tree_h=16, ledges=4, warm=1.0):
    """A towering Shield cliff rising out of the lake: highest at the lake edge, its shoulder rolling back into
    the forest, stepped ledges down the face, a talus apron at the water.
    side=-1: rock on the left, face looking right (toward the lake centre); side=+1 mirrored."""
    r = rng0(seed)
    h, w = height, width
    rows = np.arange(h)
    stp = np.round(fbm1(h, seed, 4, 14) * 9 / 3) * 3                       # ledges: the face steps in and out
    lean = (rows / h) * w * 0.10                                         # face leans back a little toward the top
    talus = np.clip((rows - h * 0.80) / (h * 0.20), 0, 1) ** 0.8 * w * 0.07
    face = w * face_frac + stp - (w * 0.10 - lean) + talus                # distance of the face from the land side
    xr = np.arange(w)
    dist_from_face = (w * face_frac - xr) / w if side < 0 else (xr - (w - w * face_frac)) / w
    dist_from_face = np.clip(dist_from_face, 0, 1)
    top = h * top_frac + np.clip(dist_from_face / 0.55, 0, 1) ** 1.8 * h * 0.55 + fbm1(w, seed + 2, 5, 26) * h * 0.035
    xs = xr[None, :]
    rock = (xs < face[:, None]) if side < 0 else (xs > (w - face)[:, None])
    rock &= rows[:, None] >= top[None, :]
    rock = cv2.morphologyEx(rock.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)   # no slivers
    rgb = granite(h, w, rock, seed, -side, lit_band=14, warm=warm, streaks=int(w * 0.25))
    first = np.argmax(rock, 0)
    prof = np.where(rock.any(0), first, h + 5).astype(float)
    trees = treeline(w, h, prof + 2, tree_h, seed + 5, density=1.0, pines=0.0, floor=int(tree_h * 0.8))
    trees &= np.repeat(rock.any(0)[None, :], h, 0)
    trees &= ~(rock & (rows[:, None] > prof[None, :] + tree_h * 0.9))
    trees &= (rows[:, None] <= prof[None, :] + tree_h)
    tmask = np.zeros((h, w), bool)
    for _ in range(ledges * 6):                                          # small spruce clinging to ledges
        y = int(r.uniform(top.min() + 20, h * 0.8))
        xe = int(face[y])
        x = (xe - r.integers(2, 20)) if side < 0 else (w - xe + r.integers(2, 20))
        if 0 <= x < w and rock[min(h - 1, y), x]:
            plant(tmask, spruce(max(4, int(tree_h * r.uniform(0.4, 0.8))), int(r.integers(1e9))), x, y)
    trees_all = trees | tmask
    out = np.where(trees_all[..., None], np.array(look.tree, np.float32), rgb)
    m = rock | trees_all
    out = rim(out, m * 255, look.rim, -side, top=0.6, sidek=0.25)
    out = haze(out, atmos(d) * 0.9, look.haze)
    out[h - 2:] *= 0.6
    return to_img(out, m * 255)


def shore_forest(width, height, seed, look, d, side=1, tree_h=18, rock_h=10):
    """A long forested shoreline with granite outcrops at the water."""
    r = rng0(seed)
    prof = height - rock_h - 4 - np.abs(fbm1(width, seed, 4, 40)) * rock_h * 1.6
    rock = np.zeros((height, width), bool)
    for x in range(width):
        rock[int(prof[x]):, x] = True
    rgb = granite(height, width, rock, seed, -side, lit_band=5, warm=0.8, joints=9, base=0.26)
    trees = treeline(width, height, prof + 3, tree_h, seed + 9, density=1.1, pines=0.0, floor=3)
    out = np.where((trees & ~rock)[..., None], np.array(look.tree, np.float32), rgb)
    m = rock | trees
    out = rim(out, m * 255, look.rim, -side, top=0.55, sidek=0.2)
    out = haze(out, atmos(d), look.haze)
    out[height - 1:] *= 0.6
    return to_img(out, m * 255)


def mist(width, height, seed, col, alpha_max=150):
    n = fbm2(height, width // 2, seed, scale=12, octaves=3)
    n = cv2.resize(n, (width, height), interpolation=cv2.INTER_CUBIC)
    yy = np.arange(height)[:, None] / height
    prof = np.exp(-((yy - 0.6) / 0.28) ** 2)
    a = np.clip((n * 0.8 + 0.45) * prof, 0, 1)
    a = quant(a, 6, dither(height, width)) * alpha_max
    rgb = np.zeros((height, width, 3), np.float32) + np.array(col, np.float32)
    return to_img(rgb, a)


# ------------------------------------------------------------------ the near shore (same pixel density as Cal/Brody)
def whaleback(width, height, seed, look, humps, wet=True, shrubs=0.5):
    """Glacier-smoothed granite (a 'whaleback') where someone can stand. humps: [(cx, cy, rx, ry)] in image px.
    Returns (image, top_row_per_column)."""
    r = rng0(seed)
    m = np.zeros((height, width), np.uint8)
    for cx, cy, rx, ry in humps:
        cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m[height - 1:] = 0
    m = m.astype(bool)
    # rough up the outline a touch
    n = fbm2(height, width, seed, scale=8, octaves=2)
    dist = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3)
    m = m & ~((dist < 2.5) & (n < -0.25))
    dist = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3)
    roundness = np.clip(dist / 14.0, 0, 1)
    topd = cv2.distanceTransform(np.pad(m.astype(np.uint8), ((1, 0), (0, 0))), cv2.DIST_L1, 3)[1:]
    rgb = granite(height, width, m, seed, +1, lit_band=8, warm=0.6, joints=13, base=0.34)
    # rounded top catches the warm sky: brighten near the top surface, dark toward the base
    v = np.clip(1 - topd / 22.0, 0, 1)
    warmsky = np.array((232, 150, 120), np.float32)
    rgb = rgb * (0.78 + 0.22 * roundness)[..., None]
    rgb = rgb + (warmsky - rgb) * (quant(v, 4, dither(height, width)) * 0.42)[..., None]
    # shrubs: low blueberry / juniper clumps in the cracks; sedge tufts
    top_row = np.argmax(m, 0).astype(int)
    top_row[~m.any(0)] = height
    extra = np.zeros((height, width), bool)
    col_extra = np.zeros((height, width, 3), np.float32)
    for x in range(2, width - 2):
        if top_row[x] < height and r.random() < shrubs * 0.12:
            y = top_row[x] + 1
            kind = r.random()
            rad = r.integers(2, 5)
            for yy in range(y - rad, y + 1):
                for xx in range(x - rad - 1, x + rad + 2):
                    if 0 <= yy < height and 0 <= xx < width and (xx - x) ** 2 / (rad + 1) ** 2 + (yy - y) ** 2 / rad ** 2 <= 1:
                        if r.random() < 0.85:
                            extra[yy, xx] = True
                            if kind < 0.5:                                  # blueberry going red in autumn
                                col_extra[yy, xx] = r.choice([(120, 40, 44), (164, 60, 50), (90, 30, 40), (196, 92, 60)])
                            else:                                           # juniper
                                col_extra[yy, xx] = r.choice([(34, 64, 54), (48, 84, 66), (24, 44, 42), (88, 112, 80)])
    rgb = np.where(extra[..., None], col_extra, rgb)
    alpha = (m | extra)
    if wet:                                                     # dark wet line where the rock meets the lake
        wl = np.zeros_like(m)
        wl[height - 3:] = True
        rgb[wl & m] *= 0.62
    rgb = rim(rgb, alpha * 255, look.rim, -1, top=0.35, sidek=0.15)
    return to_img(rgb, alpha * 255), top_row


def grass_tufts(width, height, top_row, seed, n):
    """Sedge/grass tufts sitting on a rock top. Returned as a list of (x, y, blades) for per-frame sway."""
    r = rng0(seed)
    out = []
    xs = [x for x in range(width) if top_row[x] < height - 6]
    for _ in range(n):
        x = int(r.choice(xs))
        blades = [(r.uniform(-2.5, 2.5), r.integers(4, 9), tuple(int(c) for c in r.choice(
            [(196, 168, 92), (164, 140, 72), (220, 190, 110), (128, 110, 60)]))) for _ in range(r.integers(4, 8))]
        out.append((x, int(top_row[x]) + 1, blades))
    return out


def white_pine(height, seed, look, lean=1):
    """The iconic windswept Ontario white pine (Group of Seven): a leaning trunk and flat, wind-combed branch
    tiers streaming to one side. Returns RGBA."""
    r = rng0(seed)
    w = int(height * 0.9)
    img = Image.new("RGBA", (w, height))
    d = ImageDraw.Draw(img)
    base_x = w * (0.30 if lean > 0 else 0.70)
    pts = []
    for k in range(25):
        u = k / 24
        x = base_x + lean * (math.sin(u * 2.4) * height * 0.05 + u * u * height * 0.06)
        pts.append((x, height - 1 - u * height * 0.97))
    tiers = sorted(list(r.uniform(0.34, 0.97, 10)) + [0.99])
    dark, mid, light = (20, 36, 34), (30, 52, 44), (46, 72, 54)
    for j, tu in enumerate(tiers):                                   # branch masses (drawn before the trunk top)
        i = int(tu * 24)
        tx, ty = pts[i]
        ln = height * r.uniform(0.18, 0.36) * (1.2 - 0.6 * tu)
        back = ln * r.uniform(0.10, 0.25)
        thick = height * r.uniform(0.05, 0.075)
        d.line([(tx, ty), (tx + lean * ln * 0.85, ty - thick * 0.3)], fill=(40, 26, 24), width=3)
        nclump = int(r.integers(3, 6))
        for c in range(nclump):                                  # separate needle clumps along the branch, with gaps
            u0 = c / nclump + r.uniform(0, 0.12)
            cl = ln / nclump * r.uniform(0.75, 1.1)
            cy0 = ty - thick * 0.5 * u0 + r.uniform(-thick * 0.4, thick * 0.4)
            for k in range(max(2, int(cl / 2.5))):
                u = k / max(1, cl / 2.5)
                cx = tx - lean * back + lean * ((ln + back) * u0 + cl * u)
                cy = cy0 - math.sin(math.pi * u) * thick * 0.35 + r.uniform(-1, 1)
                rx = thick * r.uniform(0.5, 0.9) * (1 - 0.3 * u0)
                ry = thick * r.uniform(0.35, 0.6) * math.sin(math.pi * (0.15 + 0.7 * u)) + 1.5
                d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=dark)
    for i in range(len(pts) - 1):                                    # trunk
        wdt = max(2, int(12 * (1 - i / 24) + 2))
        d.line([pts[i], pts[i + 1]], fill=(44, 28, 26), width=wdt)
    a = np.asarray(img).astype(np.float32)
    al = a[..., 3]
    rgb = a[..., :3]
    n = fbm2(height, w, seed, scale=4, octaves=2)
    leaf = (al > 0) & (rgb[..., 1] > rgb[..., 0] + 4)
    up = edge(al, 0, -1)
    # needle clumps: tops of each mass catch the light, undersides go darker
    tex = np.where(n > 0.15, 1, np.where(n < -0.2, -1, 0))
    rgb[leaf & (tex > 0)] = mid
    rgb[leaf & (tex < 0)] = (14, 26, 26)
    below = np.zeros_like(al, bool)
    for k in range(1, 4):
        below |= np.vstack([np.zeros((k, w), bool), up[:-k]])
    rgb[leaf & below] = light
    # needle strokes: short horizontal dashes of lighter green and a few warm-lit tips
    rr = rng0(seed + 5)
    ys_, xs_ = np.nonzero(leaf)
    for i in rr.choice(len(ys_), size=len(ys_) // 9, replace=False):
        y, x = ys_[i], xs_[i]
        c = (58, 88, 60) if rr.random() < 0.8 else (176, 140, 80)
        for dx in range(int(rr.integers(1, 4))):
            if x + dx < w and leaf[y, x + dx]:
                rgb[y, x + dx] = c
    trunk = (al > 0) & ~leaf
    tside = edge(al * trunk, -lean, 0) & trunk
    rgb[tside] = (150, 86, 56)
    rgb = rim(rgb, al, look.rim, -lean, top=0.5, sidek=0.3)
    return to_img(rgb, al)


def lerp_(a, b, u):
    return a + (b - a) * u


def fore_shelf(width, height, seed, look, boulders=6, base=26, amp=14):
    """Foreground shoreline the camera retreats over: a low granite shelf in evening shadow, a warm rim of light
    along its top, boulders, sedge, blueberry and juniper. Returns (image, top_row)."""
    r = rng0(seed)
    prof = base + fbm1(width, seed, 4, 70) * amp + fbm1(width, seed + 1, 3, 18) * 3
    m = np.zeros((height, width), np.uint8)
    for x in range(width):
        m[int(prof[x]):, x] = 1
    for _ in range(boulders):
        cx, rx = r.uniform(30, width - 30), r.uniform(14, 34)
        ry = rx * r.uniform(0.5, 0.75)
        cy = prof[int(cx)] + ry * 0.35
        cv2.ellipse(m, (int(cx), int(cy)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
    m = m.astype(bool)
    rgb = granite(height, width, m, seed, -1, lit_band=3, warm=0.5, joints=19, base=0.22)
    topd = cv2.distanceTransform(np.pad(m.astype(np.uint8), ((1, 0), (0, 0))), cv2.DIST_L1, 3)[1:]
    shade = np.clip(0.55 + 0.45 * np.clip(1 - topd / 26.0, 0, 1), 0, 1)
    rgb = rgb * quant(shade, 5, dither(height, width) * 0.3)[..., None]
    rgb = haze(rgb, 0.0, look.haze)
    top_row = np.argmax(m, 0)
    veg = np.zeros((height, width), bool)
    vcol = np.zeros((height, width, 3), np.float32)
    for x in range(1, width - 1):                                # patches of blueberry / juniper / moss on the top
        if r.random() < 0.10:
            rad = int(r.integers(3, 9))
            kind = r.random()
            y0 = top_row[x]
            for yy in range(y0 - rad // 2, y0 + rad):
                for xx in range(x - rad, x + rad + 1):
                    if 0 <= yy < height and 0 <= xx < width and ((xx - x) / rad) ** 2 + ((yy - y0 - rad * 0.3) / (rad * 0.6)) ** 2 < 1 and r.random() < 0.9:
                        veg[yy, xx] = True
                        if kind < 0.45:
                            vcol[yy, xx] = r.choice([(110, 34, 42), (150, 52, 46), (84, 26, 38), (180, 80, 54)])
                        elif kind < 0.8:
                            vcol[yy, xx] = r.choice([(26, 48, 44), (36, 62, 50), (20, 36, 36), (70, 92, 64)])
                        else:
                            vcol[yy, xx] = r.choice([(120, 112, 60), (92, 88, 50), (150, 132, 70)])
    rgb = np.where(veg[..., None], vcol, rgb)
    al = m | veg
    rgb = rim(rgb, al * 255, look.rim, -1, top=0.75, sidek=0.2)
    rgb[height - 3:] *= 0.6
    return to_img(rgb, al * 255), np.argmax(al, 0)


def forest_edge(width, height, seed, look, d, side, tree_h):
    """The boreal forest edge standing back from the shore rock: a dense wall of spruce and fir, its sunward
    tips lit, its base in deep shadow. side = which shore (-1 left, +1 right)."""
    r = rng0(seed)
    prof = height - 3 - np.abs(fbm1(width, seed, 4, 30)) * tree_h * 0.35
    m = treeline(width, height, prof, tree_h, seed + 1, density=1.25, pines=0.0)
    hh = np.arange(height)[:, None] / height
    rgb = np.zeros((height, width, 3), np.float32) + np.array(look.tree, np.float32)
    n = fbm2(height, width, seed + 2, scale=3, octaves=2)
    rgb[(n > 0.25) & m] = (30, 50, 46)
    rgb *= (1.05 - 0.45 * hh)[..., None]
    # fade the edge nearest the lake so the trees thin out onto the rock instead of ending in a straight cut
    xs = np.arange(width)[None, :]
    edge_x = xs if side > 0 else (width - 1 - xs)
    thin = r.random((height, width)) < np.clip(1 - edge_x / (width * 0.08), 0, 1) * 0.9
    m = m & ~thin
    rgb = rim(rgb, m * 255, look.rim, -side, top=0.6, sidek=0.4)
    rgb = haze(rgb, atmos(d), look.haze)
    return to_img(rgb, m * 255)


def mountains(width, height, seed, look, d, peaks, base_col, sun_x_img, detail=0.12):
    """A distant mountain range: peaks [(x_frac, height_frac, width_frac)], sunlit faces warm, shadow faces
    violet, gullies running down the slopes, mist pooling at the base."""
    xs = np.arange(width, dtype=np.float32)
    prof = np.zeros(width, np.float32)
    for xf, hf, wf in peaks:
        u = np.abs(xs / width - xf) / wf
        prof = np.maximum(prof, hf * np.clip(1 - u, 0, 1) ** 1.15)
    prof += fbm1(width, seed, 6, 10) * detail * prof.max() * 0.35 + fbm1(width, seed + 1, 4, 3) * 0.01
    top = height - prof * height
    rows = np.arange(height, dtype=np.float32)[:, None]
    m = rows >= top[None, :]
    slope = np.gradient(top)                                       # >0: going down to the right
    # light: faces turned toward the sun (which sits at sun_x_img) are lit
    toward = np.sign(sun_x_img - xs)                               # +1 if the sun is to the right
    face = -slope * toward
    gx = np.clip(xs[None, :] + (rows - top[None, :]) * 0.55 * np.sign(slope)[None, :], 0, width - 1).astype(int)
    lit = np.clip(0.5 + 1.6 * face[gx], 0, 1)
    gul = cv2.resize(fbm2(max(4, height // 6), width, seed + 3, scale=3, octaves=2), (width, height),
                     interpolation=cv2.INTER_CUBIC)                # vertical gullies
    lit = np.clip(lit + gul * 0.25, 0, 1)
    depth = np.clip((rows - top[None, :]) / (height * 0.5), 0, 1)
    shade_c = np.array((96, 62, 120), np.float32)
    lit_c = np.array((232, 150, 124), np.float32)
    base = np.array(base_col, np.float32)
    v = quant(lit, 5, dither(height, width) * 0.4)
    rgb = shade_c * (1 - v[..., None]) + lit_c * v[..., None]
    rgb = rgb * 0.55 + base * 0.45
    mist_c = np.array(look.haze, np.float32)
    rgb = rgb * (1 - depth[..., None] * 0.75) + mist_c * (depth[..., None] * 0.75)   # haze pooling low
    rgb = rim(rgb, m * 255, look.rim, 1 if sun_x_img > width / 2 else -1, top=0.45, sidek=0.0)
    rgb = haze(rgb, atmos(d) * 0.55, look.haze_far)
    return to_img(rgb, m * 255)


def backlit_rock(w, h, seed, look, pts=None):
    """A large, individually shaped shoreline boulder, backlit by the low sun: cool shadowed body, a golden rim
    along its top, a sky-lit top surface and a little moss."""
    r = rng0(seed)
    if pts is None:
        k = 9
        ang = np.linspace(np.pi, 2 * np.pi, k)
        rad = r.uniform(0.75, 1.0, k)
        pts = [((0.5 + 0.5 * math.cos(a) * rr) * (w - 1), (1 + math.sin(a) * rr) * (h - 1)) for a, rr in zip(ang, rad)]
        pts = [(0, h - 1)] + pts + [(w - 1, h - 1)]
    big = Image.new("L", (w * 4, h * 4))
    ImageDraw.Draw(big).polygon([(x * 4, y * 4) for x, y in pts], fill=255)
    big = big.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(5))
    m = np.asarray(big.resize((w, h), Image.BOX)) > 110
    dist = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3)
    dome = np.sqrt(np.clip(dist / max(1, dist.max()), 0, 1))
    topd = cv2.distanceTransform(np.pad(m.astype(np.uint8), ((1, 0), (0, 0))), cv2.DIST_L1, 3)[1:]
    sky = np.clip(1 - topd / (h * 0.35), 0, 1) * dome
    n = fbm2(h, w, seed, scale=6, octaves=2)
    v = 0.22 + 0.35 * sky + 0.12 * dome + 0.06 * n
    v = quant(np.clip(v, 0, 1), 7, dither(h, w) * 0.35)
    stops = [(0.0, (40, 28, 52)), (0.3, (76, 54, 82)), (0.5, (124, 88, 104)), (0.7, (188, 132, 120)), (1.0, (244, 196, 150))]
    rgb = ramp(stops, v)
    moss = (n > 0.25) & (topd < h * 0.25) & m
    rgb[moss] = rgb[moss] * 0.5 + np.array((70, 96, 52)) * 0.5
    crack = (np.abs(fbm2(h, w, seed + 1, scale=10, octaves=1)) < 0.03) & (dist > 2)
    rgb[crack & m] *= 0.6
    rgb = rim(rgb, m * 255, (255, 206, 130), 1, top=0.9, sidek=0.5)
    out_edge = m & ~cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    rgb[out_edge & ~edge(m * 255, 0, -1)] = rgb[out_edge & ~edge(m * 255, 0, -1)] * 0.6
    return to_img(rgb, m * 255)


def silhouette_spruce(h, seed, look, w_ratio=0.34):
    """Backlit spruce: a near-silhouette with golden needle tips along its sunward edges."""
    m = spruce(h, seed, w_ratio)
    hh, ww = m.shape
    rgb = np.zeros((hh, ww, 3), np.float32) + np.array((22, 30, 40), np.float32)
    n = fbm2(hh, ww, seed, scale=2.2, octaves=1)
    rgb[(n > 0.3) & m] = (34, 44, 52)
    rgb = rim(rgb, m * 255, (246, 176, 100), 1, top=0.85, sidek=0.55)
    rgb = rim(rgb, m * 255, (200, 120, 90), -1, top=0.0, sidek=0.35)
    return to_img(rgb, m * 255)
