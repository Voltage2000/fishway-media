"""ontario.py - FISHWAY real-world Ontario environment kit (pixel art, same engine as fwworld).

First location: the HUMBER RIVER AT OLD MILL, Toronto (Etienne Brule Park), seen looking UPSTREAM (north).

Reference facts used (text sources, Dec 2026 research; see library/reels/feels_ep02/QA_EP02_V2.md):
  * Old Mill Bridge, 1916: concrete arch bridge with stone facing, 3 main spans, closed spandrel, stone railings
    (historicbridges.org; hikingthegta.com "three arch stone structure").
  * The Old Mill: Tudor Revival hotel / restaurant on the WEST bank by the bridge (ACO Toronto, Wikipedia).
  * A weir about 1.5 m high just upstream (north) of the bridge, where salmon jump in fall (Destination Ontario).
  * Paved multi-use trail along the river through Etienne Brule Park; wooded valley; large oaks on the high east bank
    (City of Toronto Discovery Walk).
  Stone colour, arch profile and inn massing are stylised approximations (no photo could be inspected visually).

World: metres. X across (east = +X), Z upstream/forward (north = +Z), Y up. The river is centred on X = 0 and flows
toward the camera (-Z). The sun rises on the right (east) and sets on the left (west).

Reusable pieces:
  HumberWorld.render(cam, t, tod, actors=[...])  ->  RGBA frame (sky, valley, trees, bridge, weir, inn, water, bars)
  sky(cam, tod), old_mill_bridge(...), tudor_inn(...), willow(seed), oak(seed), weir(...)
  depth(X), WATER_EDGE_E/W, TRAIL_X
"""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import vista as V
import fwworld as F
from fwworld import W, H

# ------------------------------------------------------------------ geography
RIVER_HW = 13.0                        # half width of the water (river ~26 m wide here)
WATER_EDGE_E, WATER_EDGE_W = RIVER_HW, -RIVER_HW
BAR_E = (13.0, 19.0)                   # east gravel bar (shale cobbles)
BAR_W = (-17.0, -13.0)
TRAIL_X = (23.6, 26.2)                 # paved park trail on the east side, running north-south
SLOPE_E, SLOPE_W = 28.5, -22.0         # where the valley walls start
BRIDGE_Z, BRIDGE_D = 74.0, 9.0         # downstream face of the bridge, deck width
WEIR_Z = 96.0
Z0, Z1 = -42.0, 150.0
LOT = (17.5, 28.3, -27.0, -13.0)          # trailhead parking lot on the east side (x0, x1, z0, z1)
ROAD_X = (24.4, 28.2)                     # access road running south from the lot
FOG = {"dawn": (214, 196, 196), "morning": (206, 214, 206), "midday": (204, 216, 214), "afternoon": (214, 210, 186),
       "golden": (230, 196, 150), "sunset": (214, 150, 120)}


def depth(X):
    """Water depth (m): shallow riffle at the edges, ~1 m in the channel."""
    X = np.asarray(X, np.float32)
    return np.clip((RIVER_HW - np.abs(X)) * 0.1, 0, 0.95)


# ------------------------------------------------------------------ sky by time of day
TOD = {
    #            top              mid               horizon           sun x  sun y   sun col          glow
    "dawn":      ((70, 88, 140),  (200, 168, 176), (250, 206, 170), 470, -30, (255, 214, 170), 0.7),
    "morning":   ((96, 150, 210), (170, 204, 226), (226, 230, 216), 470, -170, (255, 248, 226), 0.45),
    "midday":    ((80, 140, 214), (150, 196, 230), (214, 226, 224), 300, -330, (255, 252, 236), 0.35),
    "afternoon": ((96, 146, 204), (180, 200, 214), (236, 224, 196), 120, -190, (255, 240, 206), 0.45),
    "golden":    ((110, 130, 180), (226, 178, 140), (255, 196, 130), 60, -70, (255, 206, 140), 0.75),
    "sunset":    ((62, 52, 110),  (196, 104, 120), (255, 160, 96), 40, -12, (255, 200, 130), 0.9),
}


def sky(cam, tod):
    top, mid, hor, sx, sy, scol, gk = TOD[tod]
    a = V.grad(W, H, [(0, top), (0.32, mid), (cam.hor / H, hor), (1, hor)])
    V.glow(a, sx, cam.hor + sy, 300, scol, gk, 1.4)
    V.glow(a, sx, cam.hor + sy, 22, (255, 250, 230), 1.0 if tod in ("dawn", "sunset", "golden") else 0.5, 1.0)
    return a


def sun_dir(tod):
    """Screen-ish light direction: +1 = light from the right (east), -1 = from the left (west)."""
    return {"dawn": 1, "morning": 0.7, "midday": 0.1, "afternoon": -0.6, "golden": -0.9, "sunset": -1}[tod]


def light_tint(tod):
    return {"dawn": ((255, 196, 170), 0.12), "morning": ((255, 236, 210), 0.05), "midday": ((255, 255, 240), 0.0),
            "afternoon": ((255, 226, 180), 0.08), "golden": ((255, 180, 110), 0.18), "sunset": ((255, 140, 90), 0.26)}[tod]


# ------------------------------------------------------------------ trees: Ontario species
@lru_cache(None)
def willow(seed):
    """Crack/weeping willow at the water's edge: leaning trunk, arching limbs, curtains of drooping strands."""
    rng = np.random.default_rng(seed)
    P = F.PPM
    hm = rng.uniform(10, 14)
    w, h = int(16 * P), int((hm + 2) * P)
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    cx, base = w / 2, h - 3
    lean = rng.uniform(-0.25, 0.25)
    F.bark(d, cx, base - hm * 0.45 * P, base, 0.3 * P, 0.6 * P, (96, 84, 66), rng, lean)
    pal = [(46, 70, 30), (76, 104, 40), (120, 146, 58), (178, 186, 90)]
    tops = []
    for k in range(7):
        a = np.radians(rng.uniform(-60, 60))
        L = rng.uniform(0.25, 0.45) * hm * P
        bx, by = cx + lean * hm * 0.45 * P, base - hm * 0.45 * P
        ex, ey = bx + np.sin(a) * L, by - np.cos(a) * L * 0.9
        d.line([(bx, by), ((bx + ex) / 2, (by + ey) / 2 - 6), (ex, ey)], fill=(80, 70, 56, 255), width=4)
        tops.append((ex, ey))
    for ex, ey in tops:                                              # leafy domes on the limbs
        m = F.tufted_crown(rng.uniform(3, 4.5), rng.uniform(2, 3), int(rng.integers(0, 1 << 20)), pal)
        img.alpha_composite(m, (int(ex - m.width / 2), int(ey - m.height * 0.6)))
    for k in range(int(w * 0.9)):                                    # drooping strands, longer toward the outside
        x = rng.uniform(w * 0.12, w * 0.88)
        dx = abs(x - cx) / (w / 2)
        y0 = base - hm * P * (0.95 - 0.4 * dx) + rng.uniform(-10, 10)
        L = P * (2.0 + 4.5 * dx) * rng.uniform(0.6, 1.1)
        c = pal[int(rng.integers(0, 4))]
        d.line([(x, y0), (x + rng.uniform(-2, 2), min(base - 6, y0 + L))], fill=c + (255,))
    bb = img.getbbox()
    return img.crop(bb), cx - bb[0], hm


@lru_cache(None)
def oak(seed):
    """Big red/white oak: short thick trunk, wide spreading crown of dark clumps."""
    rng = np.random.default_rng(seed)
    P = F.PPM
    hm = rng.uniform(16, 22)
    w, h = int(22 * P), int((hm + 3) * P)
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    cx, base = w / 2, h - 3
    F.bark(d, cx, base - hm * 0.55 * P, base, 0.5 * P, 0.9 * P, (92, 78, 64), rng, rng.uniform(-0.03, 0.03))
    pal = [(30, 48, 28), (48, 72, 34), (80, 104, 44), (140, 150, 70)]
    for k in range(9):
        a = np.radians(rng.uniform(-75, 75))
        L = rng.uniform(0.3, 0.5) * hm * P
        by = base - hm * P * rng.uniform(0.42, 0.6)
        ex, ey = cx + np.sin(a) * L, by - np.cos(a) * L * 0.75
        d.line([(cx, by), (ex, ey)], fill=(70, 58, 48, 255), width=max(3, int(0.22 * P)))
        m = F.tufted_crown(rng.uniform(4.5, 6.5), rng.uniform(3, 4.2), int(rng.integers(0, 1 << 20)), pal)
        img.alpha_composite(m, (int(ex - m.width / 2), int(ey - m.height * 0.62)))
    m = F.tufted_crown(7, 4.5, seed * 7 + 1, pal)
    img.alpha_composite(m, (int(cx - m.width / 2), int(base - hm * P - 10)))
    bb = img.getbbox()
    return img.crop(bb), cx - bb[0], hm


def tree_master(kind, seed):
    if kind == "willow":
        return willow(seed)
    if kind == "oak":
        return oak(seed)
    return F.tree(kind, seed)


@lru_cache(4096)
def _scaled(kind, seed, w, h, flip, fk, tint):
    m, bx, hm = tree_master(kind, seed)
    im = m.resize((w, h), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.array(im).astype(np.float32)
    if fk:
        k = fk / 20
        a[..., :3] = a[..., :3] * (1 - k) + np.array(tint[0], np.float32) * k
    if tint[2]:
        a[..., :3] = a[..., :3] * (1 - tint[2]) + np.array(tint[1], np.float32) * tint[2]
    return V.to_img(a)


# ------------------------------------------------------------------ the valley: where things grow
def slope_y(X):
    """Ground height on the valley walls (the floor is flat at 0)."""
    if X > SLOPE_E:
        return min(26.0, (X - SLOPE_E) * 0.75)
    if X < SLOPE_W:
        return min(24.0, (SLOPE_W - X) * 0.7)
    return 0.0


def _make_trees():
    rng = np.random.default_rng(2026)
    out = []
    for side in (1, -1):
        for i in range(420):
            Z = rng.uniform(-4.0, Z1)
            if side > 0:
                X = rng.uniform(SLOPE_E - 6, SLOPE_E + 34)
                if TRAIL_X[0] - 1.2 < X < TRAIL_X[1] + 1.2:             # keep the trail clear
                    continue
            else:
                X = rng.uniform(SLOPE_W - 34, SLOPE_W + 3)
            if BRIDGE_Z - 3 < Z < BRIDGE_Z + BRIDGE_D + 3 and abs(X) < 40:  # road on the bridge approaches
                continue
            if side < 0 and BRIDGE_Z - 26 < Z < BRIDGE_Z - 4 and -44 < X < -24:   # the Old Mill's grounds
                continue
            if side > 0 and Z < LOT[3] + 1 and X < SLOPE_E + 1.5:              # keep the lot and access road clear
                continue
            r = rng.random()
            high = abs(X) > 36
            kind = ("oak" if r < 0.45 else "maple" if r < 0.8 else "pine") if high else \
                   ("maple" if r < 0.4 else "oak" if r < 0.6 else "birch" if r < 0.8 else "pine")
            out.append((Z, X, slope_y(X), kind, int(rng.integers(0, 14)), rng.random() < 0.5))
    for side in (1, -1):                                                 # willows along both water edges
        for i in range(34):
            Z = rng.uniform(0.0, Z1)
            if BRIDGE_Z - 4 < Z < BRIDGE_Z + BRIDGE_D + 2:
                continue
            X = (BAR_E[1] + rng.uniform(0.5, 3.5)) if side > 0 else (BAR_W[0] - rng.uniform(0.3, 3))
            if side > 0 and Z < LOT[3] + 1:
                continue
            out.append((Z, X, 0.0, "willow", int(rng.integers(0, 10)), rng.random() < 0.5))
    # the southern stretch by the parking lot and access road (separate stream, so the river layout is unchanged)
    rs = np.random.default_rng(1013)
    for side in (1, -1):
        for i in range(110):
            Z = rs.uniform(Z0 + 2, -4.0)
            X = rs.uniform(SLOPE_E + 0.5, SLOPE_E + 34) if side > 0 else rs.uniform(SLOPE_W - 34, SLOPE_W + 3)
            r = rs.random()
            kind = "oak" if r < 0.4 else "maple" if r < 0.75 else "birch" if r < 0.88 else "pine"
            out.append((Z, X, slope_y(X), kind, int(rs.integers(0, 14)), rs.random() < 0.5))
        for i in range(8):
            Z = rs.uniform(Z0 + 6, -2.0)
            if side > 0:
                X = rs.uniform(14.5, 16.8)                            # willows between the river and the lot
            else:
                X = BAR_W[0] - rs.uniform(0.3, 3)
            out.append((Z, X, 0.0, "willow", int(rs.integers(0, 10)), rs.random() < 0.5))
    return out


TREES = _make_trees()


# ------------------------------------------------------------------ the Old Mill Bridge (1916, three stone-faced arches)
PIERS = (-4.85, 4.85)
PIER_W = 1.8
SPRING, RISE = 0.7, 4.3
DECK, PARA = 7.0, 8.1
HALF_LEN = 30.0                                                         # incl. approach walls into the banks
ARCHES = [(-9.6, 3.85), (0.0, 3.85), (9.6, 3.85)]                       # (centre X, half span)
STONE = (150, 140, 124)


def arch_curve(cx, hs, n=24, spring=SPRING, rise=RISE):
    return [(cx + hs * np.cos(a), spring + rise * np.sin(a)) for a in np.linspace(0, np.pi, n)]


@lru_cache(None)
def bridge_face(ppm=24):
    """Downstream elevation at ppm px/m: rough-faced coursed stone, voussoir rings, string course, stone railing,
    arch openings transparent. Returns (RGBA, x0_m, y_top_m)."""
    rng = np.random.default_rng(1916)
    Wm, Hm = HALF_LEN * 2, PARA + 1.5
    w, h = int(Wm * ppm), int(Hm * ppm)
    X = lambda x: (x + HALF_LEN) * ppm
    Y = lambda y: (PARA - y) * ppm
    a = np.zeros((h, w, 4), np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    xm, ym = xx / ppm - HALF_LEN, PARA - yy / ppm
    face = (ym <= DECK + 0.02) & (ym >= -1.5)
    para = (ym > DECK) & (ym <= PARA)
    ends = np.abs(xm) > HALF_LEN - 0.3
    holes = np.zeros_like(face)
    for cx, hs in ARCHES:
        e = ((xm - cx) / hs) ** 2 + ((ym - SPRING) / RISE) ** 2 < 1
        holes |= (e & (ym >= SPRING)) | ((np.abs(xm - cx) < hs) & (ym < SPRING) & (ym > -1.5))
    solid = (face | para) & ~holes & ~ends
    # coursed rubble: courses 0.42 m, blocks 0.5-1.1 m, each block its own tint; joints darker
    course = np.floor((ym + 2) / 0.42).astype(int)
    off = (course * 0.37) % 1.0
    blockw = 0.55 + 0.45 * ((course * 7919) % 13) / 13
    bx = np.floor((xm + 40 + off) / blockw).astype(int)
    tint = ((bx * 73856093 ^ course * 19349663) % 1000) / 1000.0
    joint = (((ym + 2) % 0.42) < 0.06) | ((((xm + 40 + off) % blockw)) < 0.07)
    base = np.array(STONE, np.float32)
    col = base[None, None] * (0.82 + 0.3 * tint[..., None])
    warm = (tint > 0.82)[..., None]
    col = np.where(warm, col * np.array([1.06, 0.98, 0.88]), col)
    rough = V.noise2d(w, h, 77, cell=3, octaves=2)
    col *= (0.9 + 0.2 * rough[..., None])
    col = np.where(joint[..., None], col * 0.62, col)
    # voussoir rings round each arch (dressed, lighter), radial joints
    for cx, hs in ARCHES:
        ex = ((xm - cx) / (hs + 0.55)) ** 2 + ((ym - SPRING) / (RISE + 0.55)) ** 2
        ring = (ex < 1) & (ym >= SPRING) & ~holes
        ang = np.arctan2(ym - SPRING, (xm - cx) * RISE / hs)
        rad = (np.abs(((ang / np.pi) * 23) % 1 - 0.5) < 0.09)
        col = np.where(ring[..., None], base * 1.12 * (0.95 + 0.1 * rough[..., None]), col)
        col = np.where((ring & rad)[..., None], base * 0.7, col)
    # string course at the deck line and railing coping
    sc = (np.abs(ym - DECK) < 0.14)
    col = np.where(sc[..., None], base * 1.18, col)
    cop = (ym > PARA - 0.18) & (ym <= PARA)
    col = np.where(cop[..., None], base * 1.25, col)
    col = np.where(((ym > PARA - 0.24) & (ym <= PARA - 0.18))[..., None], base * 0.6, col)
    # piers: rounded cutwaters (lit edge) down into the water
    for px in PIERS:
        pe = (np.abs(xm - px) < PIER_W / 2) & (ym < SPRING + 0.4)
        col = np.where((pe & (np.abs(xm - px) > PIER_W / 2 - 0.2))[..., None], col * 0.8, col)
    # weathering: darker water-stained band near the bottom
    stain = np.clip((1.2 - ym) / 1.6, 0, 1)
    col *= (1 - 0.35 * stain[..., None])
    a[..., :3] = col
    a[..., 3] = np.where(solid, 255, 0)
    return V.to_img(a), -HALF_LEN, PARA


def draw_bridge(img, cam, tod, t, refl=None):
    """Composite the bridge: barrel shadows seen through each arch (camera-dependent), then the face."""
    zf = BRIDGE_Z - cam.z
    if zf < 2:
        return
    s = cam.f / zf
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    zb = BRIDGE_Z + BRIDGE_D
    for cx, hs in ARCHES:                                               # the barrel: near arch filled dark, far arch cut
        near = [(cam.sx(x, BRIDGE_Z), cam.sy(y, BRIDGE_Z)) for x, y in arch_curve(cx, hs)]
        far = [(cam.sx(x, zb), cam.sy(y, zb)) for x, y in arch_curve(cx, hs)]
        wl_n = [(cam.sx(cx + hs, BRIDGE_Z), cam.sy(-0.2, BRIDGE_Z)), (cam.sx(cx - hs, BRIDGE_Z), cam.sy(-0.2, BRIDGE_Z))]
        wl_f = [(cam.sx(cx + hs, zb), cam.sy(-0.2, zb)), (cam.sx(cx - hs, zb), cam.sy(-0.2, zb))]
        d.polygon(wl_n[:1] + near + wl_n[1:], fill=(46, 42, 40, 255))
        d.polygon(wl_f[:1] + far + wl_f[1:], fill=(0, 0, 0, 0))
    face, x0, ytop = bridge_face()
    w, h = max(1, int(face.width * s / 24)), max(1, int(face.height * s / 24))
    fi = face.resize((w, h), Image.BOX if s < 24 else Image.NEAREST)
    k_t, k_a = light_tint(tod)
    fa = np.array(fi).astype(np.float32)
    lit = 0.95 + 0.12 * (1 - abs(sun_dir(tod)))
    fa[..., :3] = (fa[..., :3] * lit) * (1 - k_a) + np.array(k_t) * k_a
    fa[..., 3] = np.where(fa[..., 3] > 128, 255, 0)
    fi = V.to_img(fa)
    lay.alpha_composite(fi, (int(round(cam.sx(x0, BRIDGE_Z))), int(round(cam.sy(ytop, BRIDGE_Z)))))
    # the deck edge seen from below / road surface hint, side of the far approach
    img.alpha_composite(lay)
    if refl is not None:                                                # mirrored into the water below
        r = fi.transpose(Image.FLIP_TOP_BOTTOM)
        refl.alpha_composite(r, (int(round(cam.sx(x0, BRIDGE_Z))), int(round(cam.sy(0, BRIDGE_Z) + (cam.sy(0, BRIDGE_Z) - cam.sy(ytop, BRIDGE_Z)) - h))))
        rd = ImageDraw.Draw(refl)
        for cx, hs in ARCHES:                                           # arch openings reflect as dark ovals
            pts = [(cam.sx(x, BRIDGE_Z), 2 * cam.sy(0, BRIDGE_Z) - cam.sy(y, BRIDGE_Z)) for x, y in arch_curve(cx, hs)]
            rd.polygon(pts, fill=(40, 40, 40, 160))


# ------------------------------------------------------------------ the Old Mill (Tudor Revival) on the west bank
@lru_cache(None)
def tudor_inn(ppm=24, lit=False):
    """Front elevation, ~22 m wide: stone ground storey, white stucco + dark half-timbering above, steep slate
    gables, tall chimneys, leaded windows (warm when lit)."""
    rng = np.random.default_rng(1914)
    Wm, Hm = 22, 16
    w, h = Wm * ppm, Hm * ppm
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    M = lambda x, y: (x * ppm, (Hm - y) * ppm)
    stone, plaster, timber, slate = (132, 120, 104), (226, 218, 198), (58, 44, 36), (70, 66, 72)
    win = (250, 214, 140) if lit else (70, 82, 96)
    # main block and two front gables
    d.rectangle([M(1, 9)[0], M(1, 9)[1], M(21, 0)[0], M(21, 0)[1]], fill=plaster)
    d.rectangle([M(1, 3.4)[0], M(1, 3.4)[1], M(21, 0)[0], M(21, 0)[1]], fill=stone)
    for i in range(int(20 * ppm / 9)):                                    # stone courses
        x = M(1, 0)[0] + rng.uniform(0, 20 * ppm)
        y = M(0, rng.uniform(0.2, 3.2))[1]
        d.line([(x, y), (x + rng.uniform(5, 14), y)], fill=(100, 92, 80))
    d.polygon([M(0.4, 9), M(11, 14.5), M(21.6, 9)], fill=slate)            # main roof
    for gx in (4.0, 15.5):                                                # front gables
        d.polygon([M(gx - 3.2, 9.5), M(gx, 14.2), M(gx + 3.2, 9.5)], fill=plaster)
        d.line([M(gx - 3.6, 9.2), M(gx, 14.8), M(gx + 3.6, 9.2)], fill=slate, width=max(2, ppm // 3))
        for k in range(-2, 3):                                            # half-timbering in the gable
            d.line([M(gx + k * 1.1, 9.5), M(gx + k * 1.1 * (1 - 0.0), 9.5 + (3.2 - abs(k * 1.1)) * 1.3)], fill=timber, width=max(1, ppm // 8))
        d.line([M(gx - 2.6, 11), M(gx + 2.6, 11)], fill=timber, width=max(1, ppm // 8))
    for x in np.arange(1.2, 21, 1.15):                                    # upper-storey studs and braces
        d.line([M(x, 3.4), M(x, 9)], fill=timber, width=max(1, ppm // 8))
    d.line([M(1, 6.2), M(21, 6.2)], fill=timber, width=max(1, ppm // 7))
    d.line([M(1, 3.45), M(21, 3.45)], fill=timber, width=max(2, ppm // 5))
    for x in np.arange(1.2, 20, 2.3):
        d.line([M(x, 3.4), M(x + 1.15, 6.2)], fill=timber, width=max(1, ppm // 9))
    for x in np.arange(2, 20, 2.6):                                       # windows (leaded: small grid)
        for y0 in (4.2, 6.9):
            d.rectangle([M(x, y0 + 1.5)[0], M(x, y0 + 1.5)[1], M(x + 1.3, y0)[0], M(x + 1.3, y0)[1]], fill=win, outline=timber)
            d.line([M(x + 0.65, y0), M(x + 0.65, y0 + 1.5)], fill=timber)
        d.rectangle([M(x, 2.4)[0], M(x, 2.4)[1], M(x + 1.3, 0.8)[0], M(x + 1.3, 0.8)[1]], fill=win, outline=(70, 60, 54))
    for cxm in (8.5, 19.0):                                               # chimneys
        d.rectangle([M(cxm, 16)[0], M(cxm, 16)[1], M(cxm + 0.9, 12)[0], M(cxm + 0.9, 12)[1]], fill=(120, 84, 70))
        d.rectangle([M(cxm - 0.15, 16)[0], M(cxm - 0.15, 16)[1], M(cxm + 1.05, 15.6)[0], M(cxm + 1.05, 15.6)[1]], fill=(90, 64, 56))
    return img


INN_X, INN_Z, INN_Y = -40.0, BRIDGE_Z - 12.0, 4.5


def draw_inn(img, cam, tod):
    z = INN_Z - cam.z
    if z < 3:
        return
    lit = tod in ("sunset", "dawn")
    m = tudor_inn(24, lit)
    s = cam.f / z / 24
    w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
    im = m.resize((w, h), Image.BOX)
    k_t, k_a = light_tint(tod)
    a = np.array(im).astype(np.float32)
    fk = float(np.clip((z - 20) / 160, 0, 0.5))
    a[..., :3] = a[..., :3] * (1 - k_a - fk) + np.array(k_t) * k_a + np.array(FOG[tod]) * fk
    a[..., 3] = np.where(a[..., 3] > 100, 255, 0)
    img.alpha_composite(V.to_img(a), (int(cam.sx(INN_X, INN_Z)), int(cam.sy(INN_Y + 16, INN_Z))))


# ------------------------------------------------------------------ ground: top-down maps (far 16 px/m, near 100 px/m)
FPPM, NPPM, UPPM = 16, 60, 140
NX = (4.0, 29.0)
NZ = (Z0, 46.0)
UX = (8.0, 20.0)                      # ultra-detail strip where the characters and low cameras work
UZ = (-30.0, 50.0)


def _classify(X, Z):
    """0 water, 1 east bar, 2 west bar, 3 grass, 4 trail, 5 forest floor."""
    c = np.full(np.broadcast(X, Z).shape, 3, np.int8)
    c[np.abs(X) < RIVER_HW] = 0
    c[(X >= BAR_E[0]) & (X < BAR_E[1])] = 1
    c[(X >= BAR_W[0]) & (X < BAR_W[1])] = 2
    c[(X >= TRAIL_X[0]) & (X < TRAIL_X[1])] = 4
    c[(X > SLOPE_E) | (X < SLOPE_W)] = 5
    lot = (X >= LOT[0]) & (X < LOT[1]) & (Z >= LOT[2]) & (Z < LOT[3])
    road = (X >= ROAD_X[0]) & (X < ROAD_X[1]) & (Z < LOT[2])
    c[lot | road] = 6
    c[(Z < LOT[2]) & (X > ROAD_X[1]) & (X <= SLOPE_E)] = 3
    return c


def _paint(w, h, ppm, x0, z0, seed, near=False):
    X = (np.arange(w) / ppm + x0)[None, :].repeat(h, 0)
    Z = (np.arange(h) / ppm + z0)[:, None].repeat(w, 1)
    # the water's edge wanders a little
    wob = 0.6 * np.sin(Z / 7.0) + 0.35 * np.sin(Z / 2.3 + 1)
    Xe = X - wob * (np.abs(X) > 8)
    cls = _classify(Xe, Z)
    n1 = V.noise2d(w, h, seed, cell=max(4, int(ppm * 1.5)), octaves=3)
    n2 = V.noise2d(w, h, seed + 1, cell=max(2, int(ppm * 0.25)), octaves=2)
    out = np.zeros((h, w, 3), np.float32)
    bed = np.stack([96 + 30 * n1, 92 + 26 * n1, 70 + 20 * n1], -1)               # submerged cobble (olive-brown)
    shale = np.stack([142 + 34 * n1, 136 + 30 * n1, 124 + 26 * n1], -1)          # grey shale bars
    grass = np.stack([78 + 26 * n1, 104 + 30 * n1, 48 + 14 * n1], -1)
    asphalt = np.stack([86 + 10 * n2, 86 + 10 * n2, 90 + 10 * n2], -1)
    floor = np.stack([60 + 20 * n1, 56 + 18 * n1, 40 + 12 * n1], -1)
    lotc = np.stack([78 + 12 * n2 + 6 * n1, 78 + 12 * n2 + 6 * n1, 82 + 12 * n2 + 6 * n1], -1)
    for k, c in ((0, bed), (1, shale), (2, shale), (3, grass), (4, asphalt), (5, floor), (6, lotc)):
        out[cls == k] = c[cls == k]
    # painted parking stalls (white lines along Z, 2.7 m apart) and a curb along the lot edge
    stall = (cls == 6) & (Z > LOT[2] + 4) & (Z < LOT[2] + 9.5) & (np.abs(((X - LOT[0]) % 2.7)) < 0.07) & (X < ROAD_X[0] - 0.3)
    out[stall] = np.array([214, 214, 206])
    curb = (cls == 6) & ((np.abs(Z - LOT[3]) < 0.12) | (np.abs(X - LOT[0]) < 0.12) | ((np.abs(Z - LOT[2]) < 0.12) & (X < ROAD_X[0])))
    out[curb] = np.array([170, 168, 160])
    # trail edges (worn verge) and a faded paint line is NOT used (unverified for this section)
    edge = (np.abs(Xe - TRAIL_X[0]) < 0.12) | (np.abs(Xe - TRAIL_X[1]) < 0.12)
    out[edge] = out[edge] * 0.8 + np.array([150, 140, 110]) * 0.2
    img = Image.fromarray(out.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed + 9)
    SH = [(150, 144, 132), (124, 120, 112), (170, 164, 150), (108, 104, 98), (156, 140, 118), (94, 90, 86), (184, 178, 164)]
    n = int(w * h / (26 if near else 14))
    xs, zs = rng.uniform(0, w, n), rng.uniform(0, h, n)
    for i in range(n):                                                  # flat shale cobbles on bars and bed
        cx, cy = xs[i], zs[i]
        kk = cls[int(cy), int(cx)]
        if kk not in (0, 1, 2):
            continue
        r = rng.uniform(0.025, 0.085) * ppm if near else rng.uniform(0.6, 2.0)
        c = np.array(SH[i % len(SH)], np.float32) * (0.7 if kk == 0 else 1.0)
        d.ellipse([cx - r, cy - r * 0.6, cx + r, cy + r * 0.6], fill=tuple(int(v * 0.74) for v in c))
        d.ellipse([cx - r, cy - r * 0.6, cx + r * 0.5, cy - r * 0.05], fill=tuple(int(v) for v in c))
    if near:                                                            # grass blades / leaf litter on verges
        for i in range(int(w * h / 90)):
            cx, cy = rng.uniform(0, w), rng.uniform(0, h)
            kk = cls[int(cy), int(cx)]
            if kk == 3:
                d.line([(cx, cy), (cx + rng.uniform(-2, 2), cy - rng.uniform(2, 5))], fill=(60, 92, 40))
            elif kk == 4 and rng.random() < 0.08:
                d.point((cx, cy), fill=(110, 108, 104))
    img = img.filter(ImageFilter.BoxBlur(0.6 if near else 0.4))
    return np.asarray(img).astype(np.float32), cls


class HumberGround:
    def __init__(self):
        fw, fh = int((80) * FPPM), int((Z1 - Z0) * FPPM)
        self.far, self.fcls = _paint(fw, fh, FPPM, -40, Z0, 301)
        self.mips = [self.far]
        for _ in range(3):
            m = self.mips[-1]
            hh, ww = m.shape[0] // 2 * 2, m.shape[1] // 2 * 2
            self.mips.append(m[:hh, :ww].reshape(hh // 2, 2, ww // 2, 2, 3).mean((1, 3)))
        nw, nh = int((NX[1] - NX[0]) * NPPM), int((NZ[1] - NZ[0]) * NPPM)
        self.near, self.ncls = _paint(nw, nh, NPPM, NX[0], NZ[0], 401, near=True)
        self.near = self.near.astype(np.uint8)
        uw, uh = int((UX[1] - UX[0]) * UPPM), int((UZ[1] - UZ[0]) * UPPM)
        ul, uc = [], []
        for k in range(4):                                              # painted in bands to keep memory flat
            z0 = UZ[0] + (UZ[1] - UZ[0]) * k / 4
            a_, c_ = _paint(uw, uh // 4, UPPM, UX[0], z0, 501 + k, near=True)
            ul.append(a_.astype(np.uint8)); uc.append(c_)
        self.ultra, self.ucls = np.concatenate(ul, 0), np.concatenate(uc, 0)

    def row(self, X, Zw, z, f):
        """Ground colour + class for one scanline. Three detail levels, cross-faded over a depth band so there is
        no visible seam where the detail changes."""
        lvl = int(np.clip(np.round(np.log2(max(1e-6, FPPM * z / f))), 0, 3))
        m = self.mips[lvl]
        u = ((X + 40) * FPPM / 2 ** lvl).astype(int).clip(0, m.shape[1] - 1)
        v = int(np.clip((Zw - Z0) * FPPM / 2 ** lvl, 0, m.shape[0] - 1))
        uf = ((X + 40) * FPPM).astype(int).clip(0, self.fcls.shape[1] - 1)
        vf = int(np.clip((Zw - Z0) * FPPM, 0, self.fcls.shape[0] - 1))
        rowc = m[v, u].astype(np.float32).copy()
        cl = self.fcls[vf, uf].copy()
        zn, zu = f / NPPM * 1.15, f / UPPM * 1.15
        if z < zn * 1.4 and NZ[0] <= Zw < NZ[1]:
            un = ((X - NX[0]) * NPPM).astype(int)
            ok = (un >= 0) & (un < self.near.shape[1])
            vn = int((Zw - NZ[0]) * NPPM)
            wn = float(np.clip((zn * 1.4 - z) / (zn * 0.6), 0, 1))
            rowc[ok] = rowc[ok] * (1 - wn) + self.near[vn, un[ok]] * wn
            if wn > 0.5:
                cl[ok] = self.ncls[vn, un[ok]]
            if z < zu * 1.4 and UZ[0] <= Zw < UZ[1]:
                uu = ((X - UX[0]) * UPPM).astype(int)
                ok2 = (uu >= 0) & (uu < self.ultra.shape[1])
                vv = min(self.ultra.shape[0] - 1, int((Zw - UZ[0]) * UPPM))
                wu = float(np.clip((zu * 1.4 - z) / (zu * 0.6), 0, 1))
                rowc[ok2] = rowc[ok2] * (1 - wu) + self.ultra[vv, uu[ok2]] * wu
                if wu > 0.5:
                    cl[ok2] = self.ucls[vv, uu[ok2]]
        return rowc, cl


GROUND = None
RW1 = V.aniso_noise(1024, 2048, 501, cx=48, cy=6)             # ripples: long across the flow (X), short along it
RW2 = V.noise2d(1024, 2048, 502, cell=12, octaves=2)
WCOL = np.array([64, 96, 86], np.float32)                    # Humber: green-brown water


def ground():
    global GROUND
    if GROUND is None:
        GROUND = HumberGround()
    return GROUND


# ------------------------------------------------------------------ weir (1.5 m, foam line across the river)
def draw_weir(img, cam, t, tod):
    z = WEIR_Z - cam.z
    if z < 3:
        return
    d = ImageDraw.Draw(img, "RGBA")
    xl, xr = cam.sx(-RIVER_HW, WEIR_Z), cam.sx(RIVER_HW, WEIR_Z)
    y_top, y_bot = cam.sy(1.5, WEIR_Z), cam.sy(0, WEIR_Z)
    d.rectangle([xl, y_top, xr, y_bot], fill=(214, 222, 218, 255))       # the sheet of water over the weir
    rng = np.random.default_rng(int(t * 12))
    for k in range(int((xr - xl) * 0.6)):                                # tumbling foam at the base
        x = rng.uniform(xl, xr)
        d.point((x, y_bot + rng.uniform(-1, 2)), fill=(250, 252, 250, 255))
    d.line([(xl, y_top), (xr, y_top)], fill=(170, 190, 186, 255))


# ------------------------------------------------------------------ the world
class HumberWorld:
    """Renders the Humber at Old Mill for any camera and time of day. actors: list of (z_world, fn(img)) drawn
    in depth order with the trees; ground_fx(img_a, water_mask) is applied before billboards (shadows etc.)."""

    def render(self, cam, t, tod, actors=(), extra_far=None, foliage_k=1.0):
        bd = sky(cam, tod)
        fogc = FOG[tod]
        a = bd.copy()
        # distant valley at the vanishing end: layered forest ridges in haze
        for base, amp, sd, k in ((cam.hor - 26, 12, 601, 0.55), (cam.hor - 10, 7, 602, 0.35)):
            top = tuple(int(v * (1 - k) + c * k) for v, c in zip((60, 82, 50), fogc))
            V.ridge(a, base, amp, sd, top, top, rim=TOD[tod][5], rim_k=0.25 if tod in ("golden", "sunset", "dawn") else 0.0)
        img = V.to_img(V.quant(a, 4)).convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        # valley walls (polygons), far to near, both sides
        zs = np.concatenate([np.linspace(Z1, 30, 18), np.linspace(30, max(cam.z + 0.6, Z0), 10)])
        for side, xb, xt, yt, col in ((1, SLOPE_E, SLOPE_E + 36, 27, (54, 66, 40)), (-1, SLOPE_W, SLOPE_W - 36, 25, (50, 62, 38))):
            for z0_, z1_ in zip(zs[:-1], zs[1:]):
                if z1_ - cam.z < 0.5:
                    continue
                k = float(np.clip((z0_ - cam.z - 8) / 140, 0, 0.75))
                c = tuple(int(v * (1 - k) + fc * k) for v, fc in zip(col, fogc))
                p = [(cam.sx(xb, z0_), cam.sy(0, z0_)), (cam.sx(xt, z0_), cam.sy(yt, z0_)),
                     (cam.sx(xt, z1_), cam.sy(yt, z1_)), (cam.sx(xb, z1_), cam.sy(0, z1_))]
                d.polygon(p, fill=c + (255,))
        if extra_far:
            extra_far(img)
        # ground + water (scanline)
        ga = np.asarray(img.convert("RGB")).astype(np.float32).copy()
        wmask = np.zeros((H, W), bool)
        gr = ground()
        xs = np.arange(W) - cam.cx
        refl = Image.new("RGBA", (W, H))
        # pre-draw reflections of far things (bridge, slopes) so the water can pick them up
        rd = ImageDraw.Draw(refl)
        for side, xb, xt, yt, col in ((1, SLOPE_E, SLOPE_E + 36, 27, (40, 50, 32)), (-1, SLOPE_W, SLOPE_W - 36, 25, (38, 48, 30))):
            for z0_, z1_ in zip(zs[:-1], zs[1:]):
                if z1_ - cam.z < 0.5:
                    continue
                p = [(cam.sx(xb, z0_), cam.sy(0, z0_)), (cam.sx(xt, z0_), 2 * cam.sy(0, z0_) - cam.sy(yt, z0_)),
                     (cam.sx(xt, z1_), 2 * cam.sy(0, z1_) - cam.sy(yt, z1_)), (cam.sx(xb, z1_), cam.sy(0, z1_))]
                rd.polygon(p, fill=col + (255,))
        for (Z, X, Y, kind, seed, flip) in TREES:                      # bank trees mirrored (only those near the water)
            if kind != "willow" and abs(X) > 24:
                continue
            self._tree(refl, cam, Z, X, Y, kind, seed, flip, tod, mirror=True)
        tmp = Image.new("RGBA", (W, H))
        draw_bridge(tmp, cam, tod, t, refl=refl)
        ra = np.asarray(refl).astype(np.float32)
        for y in range(cam.hor + 1, H):
            z = cam.f * cam.h / (y - cam.hor)
            Zw = cam.z + z
            if Zw > Z1:
                continue
            X = xs * z / cam.f + cam.x
            row, cl = gr.row(X, Zw, z, cam.f)
            row = row.copy()
            water = cl == 0
            if water.any():
                dp = depth(X[water])
                sc_ = float(np.clip(0.7 * cam.f / max(z, 0.5), 5, 40))  # ripple map scale follows the pixel footprint (no shimmer)
                u = ((X[water] + 40) * sc_).astype(int) % 1024
                v = int((Zw + t * 0.9) * sc_ * 1.2) % 2048              # ripples travel toward the camera
                n = RW1[v, u]
                n2 = RW2[int((Zw + t * 0.45) * sc_) % 2048, u]
                kd = np.clip(0.5 + dp * 0.6 + z * 0.006, 0, 0.88)[:, None]   # murky green-brown: bed shows only at the edges
                c = row[water] * (1 - kd) + WCOL * kd
                fr = float(np.clip(0.15 + (z - 2) / 14, 0.1, 0.85))
                xi = np.clip(np.nonzero(water)[0] + ((n2 - 0.5) * 4).astype(int), 0, W - 1)
                yj = int(np.clip(y + np.sin(y * 0.8 + t * 4) * 1.2 * min(1.0, 30 / max(z, 1)), 0, H - 1))
                rr = ra[yj, xi]
                sky_r = bd[int(np.clip(2 * cam.hor - yj, 0, H - 1)), xi]
                ka = float(np.clip((z - 4) / 4, 0, 1))                  # very near water mirrors the sky, not far shapes
                al_ = rr[:, 3:4] / 255 * ka
                ref = sky_r * (1 - al_) + rr[:, :3] * al_ * 0.82
                c = c * (1 - fr) + ref * fr
                c = c * (0.92 + 0.16 * n[:, None])
                gl = (n > 0.86 - 0.04 * min(1, z / 30)) & (n2 > 0.6) & (z > 6.0)
                c[gl] = c[gl] * 0.4 + np.array(TOD[tod][5]) * 0.6
                rif = (n > 0.8) & (n2 > 0.6) & (dp < 0.2)                # a few white flecks over the shallowest cobbles
                c[rif] = c[rif] * 0.7 + np.array([226, 232, 228]) * 0.3
                row[water] = c
                wmask[y, water] = True
            k = float(np.clip((z - 10) / 140, 0, 0.7))
            keep = cl == 5
            row = row * (1 - k) + np.array(fogc, np.float32) * k
            row[keep] = ga[y][keep]
            ga[y] = row
        img = V.to_img(V.quant(ga, 4)).convert("RGBA")
        self.wmask = wmask
        # depth-sorted: trees, weir, bridge, inn, actors
        items = [(Z, "t", (Z, X, Y, kind, seed, flip)) for (Z, X, Y, kind, seed, flip) in TREES if Z - cam.z > 0.8]
        items += [(WEIR_Z, "weir", None), (BRIDGE_Z + 0.01, "bridge", None), (INN_Z, "inn", None)]
        items += [(z_, "a", fn) for z_, fn in actors]
        for Z, k, o in sorted(items, key=lambda q: -q[0]):
            if k == "t":
                self._tree(img, cam, *o, tod)
            elif k == "weir":
                draw_weir(img, cam, t, tod)
            elif k == "bridge":
                draw_bridge(img, cam, tod, t)
            elif k == "inn":
                draw_inn(img, cam, tod)
            else:
                o(img)
        return img

    def _tree(self, img, cam, Z, X, Y, kind, seed, flip, tod, mirror=False):
        z = Z - cam.z
        if z < 0.8:
            return
        m, bx, hm = tree_master(kind, seed)
        s = cam.f / z / F.PPM
        w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
        sx = cam.sx(X, Z)
        if sx + w < -20 or sx - w > W + 20 or w * h > 2.5e6:
            return
        fk = int(np.clip((z - 10) / 140, 0, 0.7) * 20)
        lt = light_tint(tod)
        im = _scaled(kind, seed, w, h, flip, fk, (FOG[tod], lt[0], round(lt[1], 2)))
        left = sx - (w - bx * s) if flip else sx - bx * s
        gy = cam.sy(Y, Z)
        if mirror:
            r = im.transpose(Image.FLIP_TOP_BOTTOM)
            img.alpha_composite(r, (int(left), int(gy - 3 * s)))
        else:
            img.alpha_composite(im, (int(left), int(gy - h + 3 * s)))
