"""FISHWAY ANIMATION POC 01 - Cal and Brody walking a forest trail, third-person tracking camera (3.0 s).

Architecture (reusable; see ARCHITECTURE.md):
  * 2.5D world in metres: X across, Z down the trail. One pinhole camera (no pitch) follows
    the pair at walking speed, 3.7 m behind them and 2.4 m up. Everything (ground, trees,
    ferns, feet) is placed with the same projection, so depth, scale and parallax agree.
  * Ground: a painted top-down map of the trail (dirt, roots, stones, needles, moss, dappled
    sun), drawn per scanline in perspective (mip-mapped for distance), then dithered back to
    pixel-art tones. It flows toward the camera at exactly the walking speed.
  * Trees: master sprites (bark trunk + vista spruce crown, backlit) placed at world positions,
    scaled by distance, depth sorted and fogged. They grow and slide past the camera.
  * Ferns: drawn as geometry at native resolution every frame, so they stay crisp as they pass
    the camera.
  * Characters: tools/walkrig.py articulated rear-view walk cycles (scissoring legs, arm swing,
    bob, weight shift, Brody's backpack lagging the bob). Feet come from the same projection, so
    no foot sliding. Grounded with contact shadows and long shadows thrown toward the camera by the
    low sun ahead. They're rim-lit, with leaf-dappled light sliding over them as they walk.
  * Cal's rod is held in his right hand at a carry angle, its tip ahead of him, swaying with his arm.
  * Grade + finish in the house style (crewlook grade, ordered-dither grain, vignette), 540x960
    native -> exact 2x to 1080x1920.

python3 reels/feels_anim/poc01.py [--still t]
"""
import os
import subprocess
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vista as V
from walkrig import WalkRig, Proj
from crewlook import grade

W, H, FPS, DUR = 540, 960, 30, 3.0
HOR = 600                                   # horizon row
CX = W // 2
P = Proj(f=313.0, h=2.4, z=3.7)
STRIDE_T = 0.9                              # seconds per stride (two steps)
SPEED = 2 * 0.40 / STRIDE_T                 # m/s - matches Cal's step length (no foot sliding)
OUT = os.path.join(ROOT, "library", "reels", "feels_anim")
os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
FOG = np.array([196, 170, 140], np.float32)


def trail_x(z):
    return 0.35 * np.sin(z / 7.0) + 0.15 * np.sin(z / 2.9)


# ------------------------------------------------------------------ the ground map (top-down, 40 px per metre)
PPM = 40
GX0, GX1, GZ = -12.0, 12.0, 60.0


def build_ground():
    w, h = int((GX1 - GX0) * PPM), int(GZ * PPM)
    rng = np.random.default_rng(7)
    X = (np.arange(w) / PPM + GX0)[None, :]
    Z = (np.arange(h) / PPM)[:, None]
    n1 = V.noise2d(w, h, 11, cell=40, octaves=3)
    n2 = V.noise2d(w, h, 12, cell=8, octaves=2)
    floor = np.stack([70 + 30 * n1, 62 + 34 * n1, 40 + 16 * n1], -1)                      # needles / earth
    moss = (n2 > 0.58)[..., None]
    floor = np.where(moss, floor * 0.6 + np.array([56, 86, 40]) * 0.4, floor)
    off = np.abs(X - trail_x(Z))
    edge = 0.72 + 0.12 * (V.noise2d(w, h, 13, cell=30, octaves=2) - 0.5)
    on = off < edge
    dirt = np.stack([136 + 26 * n2, 108 + 20 * n2, 76 + 14 * n2], -1)
    dirt = np.where((off < edge * 0.45)[..., None], dirt * 1.07, dirt)                   # worn centre line
    g = np.where(on[..., None], dirt, floor)
    rim = (off >= edge) & (off < edge + 0.18)
    g[rim] = g[rim] * 0.7 + np.array([70, 96, 46]) * 0.3                                  # grassy verge
    img = Image.fromarray(g.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for i in range(70):                                                                   # roots across the trail
        z0 = rng.uniform(1, GZ - 1)
        x0 = trail_x(z0) + rng.uniform(-1.4, -0.3)
        x1 = trail_x(z0) + rng.uniform(0.3, 1.4)
        z1 = z0 + rng.uniform(-0.3, 0.3)
        pts = [((x0 - GX0) * PPM, z0 * PPM), (((x0 + x1) / 2 - GX0) * PPM, (z0 + z1) / 2 * PPM + rng.uniform(-6, 6)),
               ((x1 - GX0) * PPM, z1 * PPM)]
        d.line(pts, fill=(64, 46, 34), width=int(rng.integers(2, 4)))
        d.line([(p[0], p[1] - 1) for p in pts], fill=(150, 116, 80), width=1)
    for i in range(900):                                                                  # stones and pebbles
        z0 = rng.uniform(0, GZ)
        x0 = trail_x(z0) + rng.normal(0, 0.9)
        r = rng.uniform(1, 4)
        c = int(rng.uniform(100, 150))
        cx, cy = (x0 - GX0) * PPM, z0 * PPM
        d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=(c, c - 6, c - 14))
        d.point((cx - r * 0.3, cy - r * 0.3), fill=(c + 50, c + 40, c + 26))
    for i in range(2400):                                                                 # fallen needles / leaves
        z0, x0 = rng.uniform(0, GZ), rng.uniform(GX0, GX1)
        cx, cy = (x0 - GX0) * PPM, z0 * PPM
        d.point((cx, cy), fill=[(166, 110, 54), (120, 84, 44), (190, 150, 80)][i % 3])
    a = np.asarray(img).astype(np.float32)
    sun = V.noise2d(w, h, 14, cell=26, octaves=2)                                         # dappled sunlight
    k = np.clip((sun - 0.55) * 5, 0, 1)[..., None]
    a = a * (1 - 0.35 * k) + np.array([255, 214, 150]) * 0.35 * k
    a *= (0.80 + 0.20 * np.clip((sun - 0.3) * 3, 0, 1))[..., None]        # canopy shade between the light patches
    mips = [a]
    for _ in range(3):
        m = mips[-1]
        hh, ww = m.shape[0] // 2 * 2, m.shape[1] // 2 * 2
        mips.append(m[:hh, :ww].reshape(hh // 2, 2, ww // 2, 2, 3).mean((1, 3)))
    return mips


MIPS = build_ground()
NPPM, NX0, NX1, NZ = 120, -5.0, 5.0, 16.0


def build_near():
    """Close-up detail map for the first 16 m (120 px/m) so the ground right in front of the
    camera stays as crisp as the characters: dirt grain, pebbles, roots, needles, moss."""
    w, h = int((NX1 - NX0) * NPPM), int(NZ * NPPM)
    far = MIPS[0]
    xs = ((np.arange(w) / NPPM + NX0 - GX0) * PPM).astype(int)
    zs = (np.arange(h) / NPPM * PPM).astype(int)
    base = far[zs][:, xs].copy()
    n = V.noise2d(w, h, 41, cell=6, octaves=2)
    base *= (0.9 + 0.2 * n)[..., None]
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(42)
    for i in range(9000):
        z0 = rng.uniform(0, NZ)
        x0 = trail_x(z0) + rng.normal(0, 1.2)
        cx, cy = (x0 - NX0) * NPPM, z0 * NPPM
        on = abs(x0 - trail_x(z0)) < 0.7
        if on and rng.random() < 0.5:                                  # grit and pebbles on the trail
            r = rng.uniform(1, 3.5)
            c = int(rng.uniform(110, 170))
            d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=(c, c - 8, c - 18))
            d.point((cx - r * 0.4, cy - r * 0.4), fill=(min(255, c + 50), c + 36, c + 20))
        else:                                                          # needles off the trail
            a = rng.uniform(0, np.pi)
            L = rng.uniform(3, 8)
            d.line([(cx, cy), (cx + np.cos(a) * L, cy + np.sin(a) * L * 0.5)],
                   fill=[(150, 98, 50), (110, 76, 42), (176, 130, 70), (70, 96, 44)][i % 4])
    return np.asarray(img).astype(np.float32)


NEAR = build_near()


def ground(cam_x, cam_z):
    """Perspective scanline render of the ground below the horizon."""
    out = np.zeros((H, W, 3), np.float32)
    xs = np.arange(W) - CX
    for y in range(HOR + 1, H):
        z = P.f * P.h / (y - HOR)
        if z > 58:
            out[y] = FOG
            continue
        X = xs * z / P.f + cam_x
        Zw = cam_z + z
        if z < 7.5:                                                    # near: the 120 px/m detail map
            u = ((X - NX0) * NPPM).astype(int).clip(0, NEAR.shape[1] - 1)
            v = int(np.clip(Zw * NPPM, 0, NEAR.shape[0] - 1))
            out[y] = NEAR[v, u]
            continue
        lvl = int(np.clip(np.floor(np.log2(max(1e-6, PPM * z / P.f))), 0, 3))
        m = MIPS[lvl]
        u = ((X - GX0) * PPM / (2 ** lvl)).astype(int).clip(0, m.shape[1] - 1)
        v = int(np.clip(Zw * PPM / (2 ** lvl), 0, m.shape[0] - 1))
        row = m[v, u]
        k = np.clip((z - 5) / 45, 0, 0.88)
        out[y] = row * (1 - k) + FOG * k
    return out


# ------------------------------------------------------------------ trees
TREE_PPM = 50                                       # master sprite resolution (px per metre)


@lru_cache(None)
def tree_master(kind, seed):
    rng = np.random.default_rng(seed)
    Hm = {"spruce": rng.uniform(14, 22), "pine": rng.uniform(17, 24), "broad": rng.uniform(10, 15)}[kind]
    hpx = int(Hm * TREE_PPM)
    crown_start = {"spruce": rng.uniform(1.6, 3.2), "pine": rng.uniform(7, 10), "broad": rng.uniform(4.5, 6.5)}[kind]
    trunk_w = max(6, int(rng.uniform(0.28, 0.45) * TREE_PPM))
    if kind == "pine":                                                # tufted white-pine crown: stacked leafy masses
        cw = int(rng.uniform(4.5, 6.5) * TREE_PPM)
        chh = int((Hm - crown_start + 0.5) * TREE_PPM)
        crown = Image.new("RGBA", (cw, chh))
        pal = [(26, 38, 30), (38, 56, 38), (56, 78, 46), (96, 112, 62)]
        for k in range(int(rng.integers(4, 7))):
            r = int(rng.uniform(0.18, 0.3) * cw)
            tuft = V.broadleaf(r, pal, seed=seed * 10 + k, light=(0.2, -1.0), trunk=None, clumps=12, squash=0.55)
            tuft = tuft.resize((tuft.width, int(tuft.height * 0.6)), Image.NEAREST)
            x = int(rng.uniform(0, cw - tuft.width))
            y = int(k / 6 * (chh - tuft.height))
            crown.alpha_composite(tuft, (max(0, x), max(0, y)))
    elif kind == "spruce":
        crown = V.conifer(int((Hm - crown_start + 0.5) * TREE_PPM), (30, 40, 34), (44, 58, 44), (70, 86, 58),
                          seed=seed, lit_right=False, rim=(236, 190, 130))
    else:
        r = int(rng.uniform(2.2, 3.2) * TREE_PPM)
        crown = V.broadleaf(r, [(34, 52, 30), (50, 76, 36), (76, 106, 46), (128, 150, 70)], seed=seed,
                            light=(0.3, -0.9), trunk=None, clumps=18)
    w = max(crown.width, trunk_w + 8)
    img = Image.new("RGBA", (w, hpx + 4))
    d = ImageDraw.Draw(img)
    cx = w // 2
    for x in range(-trunk_w // 2, trunk_w // 2 + 1):                    # bark: rounded light, vertical streaks
        u = (x + trunk_w / 2) / trunk_w
        base = 60 + 40 * max(0.0, np.sin(np.pi * min(1.0, max(0.0, u)))) ** 0.7 - 18 * (u > 0.7)
        col = (int(base * 0.95), int(base * 0.82), int(base * 0.70), 255)
        d.line([(cx + x, hpx - int(crown_start * TREE_PPM) - 20), (cx + x, hpx + 3)], fill=col)
    for k in range(int(hpx / 6)):
        y = rng.uniform(hpx - crown_start * TREE_PPM - 10, hpx)
        x = cx + rng.uniform(-trunk_w / 2, trunk_w / 2)
        d.line([(x, y), (x, y + rng.uniform(3, 9))], fill=(36, 28, 24, 255))
    d.line([(cx - trunk_w // 2, hpx - 6), (cx - trunk_w // 2 - 6, hpx + 3)], fill=(56, 42, 32, 255), width=3)   # root flare
    d.line([(cx + trunk_w // 2, hpx - 6), (cx + trunk_w // 2 + 6, hpx + 3)], fill=(56, 42, 32, 255), width=3)
    cy = hpx - int(crown_start * TREE_PPM) - crown.height + 4
    img.alpha_composite(crown, (cx - crown.width // 2, max(0, cy)))
    return img, Hm


def make_forest():
    rng = np.random.default_rng(21)
    trees = []
    z = 1.5
    while z < 62:
        for side in (-1, 1):
            for k in range(4):                                         # several rows deep on each side
                if rng.random() < 0.8:
                    X = trail_x(z) + side * (1.9 + k * 2.4 + rng.uniform(0, 2.0) + rng.exponential(0.6))
                    near = abs(X - trail_x(z)) < 7.0
                    kind = ("pine" if rng.random() < 0.7 else "broad") if near else ("spruce" if rng.random() < 0.7 else "pine")
                    trees.append((z + rng.uniform(-0.6, 0.6), X, kind, int(rng.integers(0, 12)), rng.random() < 0.5))
        z += rng.uniform(0.8, 1.4)
    return trees


FOREST = make_forest()


def draw_tree(img, t, cam_x, cam_z):
    z0, X, kind, seed, flip = t
    z = z0 - cam_z
    if z < 1.2:
        return
    m, Hm = tree_master(kind, seed)
    s = P.f / z / TREE_PPM
    w, h = max(1, int(m.width * s)), max(1, int(m.height * s))
    sx = CX + P.f * (X - cam_x) / z
    if sx + w / 2 < -20 or sx - w / 2 > W + 20:
        return
    gy = HOR + P.f * P.h / z
    im = m.resize((w, h), Image.NEAREST)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    k = float(np.clip((z - 5) / 45, 0, 0.85))
    if k > 0.01:
        a = np.array(im).astype(np.float32)
        a[..., :3] = a[..., :3] * (1 - k) + FOG * k
        im = V.to_img(a)
    img.alpha_composite(im, (int(sx - w / 2), int(gy - h + 3 * s * TREE_PPM / 50)))


# ------------------------------------------------------------------ ferns (native-resolution geometry)
def make_ferns():
    rng = np.random.default_rng(31)
    fs = []
    z = 0.6
    while z < 14:
        for side in (-1, 1):
            if rng.random() < 0.8:
                fs.append((z + rng.uniform(-0.2, 0.2), trail_x(z) + side * rng.uniform(0.95, 1.7), rng.uniform(0.35, 0.6),
                           int(rng.integers(0, 1 << 30)), side))
        z += rng.uniform(0.35, 0.7)
    return fs


FERNS = make_ferns()


def draw_fern(img, f, t, cam_x, cam_z):
    z0, X, size, seed, side = f
    z = z0 - cam_z
    if z < 0.35:
        return
    rng = np.random.default_rng(seed)
    sx = CX + P.f * (X - cam_x) / z
    gy = HOR + P.f * P.h / z
    sc = P.f / z
    if sx < -sc * 1.2 or sx > W + sc * 1.2:
        return
    d = ImageDraw.Draw(img)
    k = float(np.clip((z - 5) / 45, 0, 0.85))
    dark, mid, lite = [tuple(int(c * (1 - k) + FOG[i] * k) for i, c in enumerate(col))
                       for col in [(26, 44, 24), (44, 74, 34), (92, 120, 52)]]
    for fr in range(7):
        ang = np.radians(-90 + rng.uniform(-70, 70))
        L = size * rng.uniform(0.7, 1.15) * sc
        bend = rng.uniform(0.6, 1.2) * (1 if np.cos(ang) > 0 else -1)
        sway = 0.05 * np.sin(t * 1.7 + seed % 7)
        pts = []
        for i in range(9):
            u = i / 8
            a = ang + (bend * 0.9 + sway) * u
            pts.append((sx + np.cos(a) * L * u, gy + np.sin(a) * L * u + (u * u) * L * 0.25))
        width = max(1, int(sc / 80))
        d.line(pts, fill=mid, width=width)
        for i in range(1, 8):                                          # leaflets along the frond
            px, py = pts[i]
            ln = L * 0.18 * (1 - i / 9)
            for sg in (-1, 1):
                a = ang + (bend * 0.9) * (i / 8) + sg * 1.2
                d.line([(px, py), (px + np.cos(a) * ln, py + np.sin(a) * ln)], fill=lite if sg < 0 else dark,
                       width=max(1, width))


# ------------------------------------------------------------------ backdrop above the horizon
def backdrop(cam_x):
    a = V.grad(W, H, [(0, (70, 86, 76)), (0.35, (150, 140, 110)), (0.62, (236, 196, 140)), (1, (236, 196, 140))])
    vx = CX + P.f * (trail_x(cam_x * 0 + 60) - cam_x) / 60
    V.glow(a, vx, HOR - 20, 260, (255, 226, 170), 0.7, 1.4)            # sun at the end of the trail
    V.glow(a, vx, HOR - 10, 60, (255, 246, 214), 0.9, 1.2)
    return a, vx


def god_rays(img, src, t):
    V.rays(img, src, [62, 76, 90, 104, 118, 130], 900, 0.03, (255, 228, 176), 26, t)


# ------------------------------------------------------------------ characters
RIGS = {"cal": WalkRig("cal"), "brody": WalkRig("brody", step=0.40 * 1.05)}
CHAR = [("cal", -0.47, 0.00, 0.0), ("brody", 0.50, 0.35, 0.0)]       # (who, X across the trail, gait phase, dz)


def lit_character(spr, t, who):
    """Backlit by the low sun ahead (rim along the top edges), leaf shade sliding down over the body."""
    a = np.array(spr).astype(np.float32)
    al = a[..., 3] > 0
    a[..., :3] *= 0.82
    top = al & ~np.roll(al, 1, 0)
    side = al & (~np.roll(al, 1, 1) | ~np.roll(al, -1, 1))
    a[top, :3] = a[top, :3] * 0.4 + np.array([255, 214, 160]) * 0.6
    a[side & ~top, :3] = a[side & ~top, :3] * 0.65 + np.array([255, 200, 150]) * 0.35
    hgt = a.shape[0]
    yy = np.arange(hgt)[:, None]
    dap = np.sin((yy + t * SPEED * 60) * 0.11 + np.arange(a.shape[1])[None, :] * 0.07 + (0 if who == "cal" else 2))
    shade = (dap > 0.45)
    a[shade & al, :3] *= 0.8
    return V.to_img(a)


def character(img, who, X, phase0, t, cam_x, layer_shadow):
    rig = RIGS[who]
    phase = (t / STRIDE_T + phase0) % 1.0
    spr, anchor, feet, hands, bob, sway = rig.frame(phase, P)
    sx = CX + P.f * (X - cam_x) / P.z
    gy = HOR + P.f * P.h / P.z
    ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
    # long shadow thrown toward the camera (sun ahead, low), plus contact shadow at the boots
    al = np.array(spr)[..., 3] > 0
    sh = al[::-1][: int(al.shape[0])]
    sh = sh[np.linspace(0, sh.shape[0] - 1, int(sh.shape[0] * 0.42)).astype(int)]
    sha = np.zeros(sh.shape + (4,), np.uint8)
    sha[sh] = (10, 8, 6, 105)
    layer_shadow.alpha_composite(Image.fromarray(sha), (ox, oy + int(anchor[1]) - 2))
    ImageDraw.Draw(layer_shadow).ellipse([sx - 26, gy - 3, sx + 26, gy + 4], fill=(6, 4, 4, 120))
    out = lit_character(spr, t, who)
    if who == "cal":                                                  # the rod, carried at an angle, tip ahead
        hx, hy = hands[1]
        hx, hy = ox + hx + 2, oy + hy + 4
        tz = 2.2
        tipX = X + 0.32
        tx = CX + P.f * (tipX - cam_x) / (P.z + tz) + np.sin(t * 2 * np.pi / STRIDE_T) * 3
        ty = HOR + P.f * (P.h - 2.5) / (P.z + tz) + abs(np.sin(t * 2 * np.pi / STRIDE_T)) * 4
        d = ImageDraw.Draw(img)
        d.line([(hx - 3, hy + 16), (hx, hy)], fill=(30, 26, 28), width=3)                    # butt below the hand
        pts = [(hx + (tx - hx) * u, hy + (ty - hy) * u) for u in np.linspace(0, 1, 14)]
        for i in range(13):
            d.line([pts[i], pts[i + 1]], fill=(28, 24, 26), width=2 if i < 5 else 1)
        for i in range(3, 9, 2):                                                          # a glint along the blank
            d.point((pts[i][0] + 1, pts[i][1]), fill=(170, 140, 110))
        d.ellipse([hx - 4, hy + 2, hx + 3, hy + 9], fill=(40, 40, 46), outline=(16, 16, 20))   # reel under the hand
        lay = Image.new("RGBA", img.size)
        ImageDraw.Draw(lay).line([pts[-1], (hx + 2, hy + 4)], fill=(240, 236, 226, 80))     # line back to the reel
        img.alpha_composite(lay)
    img.alpha_composite(out, (ox, oy))


# ------------------------------------------------------------------ frame
def title(img):
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 24)
    s = "what fishing feels like…"
    w = d.textlength(s, font=f)
    x, y = int((W - w) / 2), 150
    for dx, dy, c in [(2, 3, (6, 8, 12)), (1, 2, (6, 8, 12))]:
        d.text((x + dx, y + dy), s, font=f, fill=c)
    d.text((x, y), s, font=f, fill=(243, 233, 210))


def finish2(img):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 1.6)) ** 2 + ((yy - H / 2) / (H / 1.6)) ** 2)
    a *= (1 - np.clip(r - 0.55, 0, 1) * 0.9)[..., None]
    a += (V.bayer(H, W)[..., None] - 0.5) * 6
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).resize((W * 2, H * 2), Image.NEAREST)


def frame(t):
    cam_z = SPEED * t
    cam_x = 0.25 * trail_x(cam_z + P.z) + 0.02 * np.sin(t * 0.8)
    sky, vx = backdrop(cam_x)
    g = ground(cam_x, cam_z)
    a = sky
    a[HOR + 1:] = g[HOR + 1:]
    img = V.to_img(V.quant(a, 4)).convert("RGBA")
    god_rays(img, (vx, HOR - 20), t)
    items = [(tr[0] - cam_z, "tree", tr) for tr in FOREST] + [(f[0] - cam_z, "fern", f) for f in FERNS]
    items.append((P.z, "chars", None))
    shadows = Image.new("RGBA", (W, H))
    for z, kind, obj in sorted(items, key=lambda q: -q[0]):
        if kind == "tree":
            draw_tree(img, obj, cam_x, cam_z)
        elif kind == "fern":
            draw_fern(img, obj, t, cam_x, cam_z)
        else:
            for who, X, ph, _ in CHAR:
                character(Image.new("RGBA", (W, H)), who, X, ph, t, cam_x, shadows)   # shadows first
            img.alpha_composite(shadows)
            for who, X, ph, _ in sorted(CHAR, key=lambda c: c[1]):
                character(img, who, X, ph, t, cam_x, Image.new("RGBA", (W, H)))
    img = grade(img, sat=0.78, shadow=(14, 18, 24), light=(255, 214, 160), amt=0.22, levels=32)
    title(img)
    return img


if __name__ == "__main__":
    if "--still" in sys.argv:
        t = float(sys.argv[sys.argv.index("--still") + 1])
        finish2(frame(t)).save(f"/tmp/tor/poc_{t:.2f}.png")
        sys.exit()
    path = os.path.join(OUT, "FISHWAY_ANIMATION_POC_01.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", path + ".v.mp4"], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        p.stdin.write(finish2(frame(k / FPS)).tobytes())
    p.stdin.close(); p.wait()
    # audio: footsteps on the trail exactly on each heel-strike, birds, wind in the canopy
    sys.path.insert(0, os.path.join(ROOT, "reels", "feels"))
    import feels as V1
    SR = V1.SR
    n = int(SR * DUR)
    au = (V1.wind(n, 3, 0.3) * 0.25 + V1.fast_lp(V1._noise(n, 4), 3) * 0.015).astype(np.float32)
    for who, X, ph0, _ in CHAR:
        for side in (0, 1):
            k = 0
            while True:
                tc = ((k + (-(ph0 + 0.5 * side)) % 1.0)) * STRIDE_T
                if tc >= DUR:
                    break
                m = int(0.09 * SR)
                step = V1.fast_lp(V1._noise(m, int(tc * 1000) + side), 4) * np.exp(-np.arange(m) / SR * 45)
                step += V1._noise(m, 7 + k) * np.exp(-np.arange(m) / SR * 90) * 0.15            # grit
                V1.place(au, step * (0.5 if who == "cal" else 0.62) * (0.8 + 0.2 * side), tc)
                k += 1
    for at, sd, v in [(0.3, 31, 0.07), (1.4, 32, 0.05), (2.2, 33, 0.06)]:
        V1.place(au, V1.songbird(sd, v), at)
    wav = path + ".wav"
    V1.write_wav(wav, au)
    V1.loud_mux(path + ".v.mp4", wav, path, -18)
    os.remove(wav); os.remove(path + ".v.mp4")
    for k, t in enumerate([0.0, 0.15, 0.3, 0.45, 0.6, 0.75]):                          # exported walk frames
        for who in ("cal", "brody"):
            RIGS[who].frame(t / STRIDE_T % 1.0, P)[0].save(os.path.join(OUT, "frames", f"{who}_rear_walk_{k}.png"))
    print("video ok")
