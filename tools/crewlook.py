"""First Crew look - grading, set-in type and backlit angler silhouettes, lifted unchanged from
reels/fw_first_crew.py so new reels (FISHWAY LAB...) share its exact visual identity."""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from pixelstudio import CW, CH, CREAM, GOLD, font, sprite, tint
from envlib import sway
from actlib import pose, hand


def grade(img, sat=0.55, shadow=(10, 16, 30), light=(255, 214, 172), amt=0.35, levels=14):
    """Cinematic grade: desaturate, split-tone (cool shadows / warm highlights), posterize to a
    restrained palette (the finishing pass adds the ordered-dither grain)."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    a = lum + (a - lum) * sat
    k = lum / 255.0
    tone = np.array(shadow, np.float32) * (1 - k) + np.array(light, np.float32) * k
    a = a * (1 - amt) + tone * amt * (0.35 + 0.65 * k)
    step = 255.0 / levels
    a = np.round(a / step) * step
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


def text(img, txt, y, size, col=CREAM, k=1.0, spacing=0):
    """Type set into the scene: crisp (non-antialiased) pixel glyphs, soft drop shadow, no plate.
    k 0..1 reveals it (fade + 4 px rise). Auto-fits the safe width."""
    if k <= 0:
        return
    layer = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(layer)
    d.fontmode = "1"
    while True:
        f = font(size)
        w = d.textlength(txt, font=f)
        if w <= CW - 36 or size <= 10:
            break
        size -= 1
    x0, yy = (CW - w) / 2, y + int((1 - k) * 4)
    for dx, dy, c in [(1, 2, (4, 6, 12, 150)), (1, 1, (4, 6, 12, 230)), (0, 0, col + (255,))]:
        d.text((x0 + dx, yy + dy), txt, font=f, fill=c)
    a = np.array(layer)
    a[..., 3] = (a[..., 3] * min(1.0, k)).astype(np.uint8)
    img.alpha_composite(Image.fromarray(a))


def rule(img, y, w, col=GOLD, k=1.0):
    if k > 0:
        ImageDraw.Draw(img, "RGBA").line([(CW - w * k) / 2, y, (CW + w * k) / 2, y], fill=col + (int(220 * k),))


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


@lru_cache(None)
def silhouette(name, half=True, col=(12, 14, 24), rim=(255, 190, 130), sun_left=False, face_left=False):
    a = np.array(pose(name))[..., 3] > 0
    if half:
        h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        a = a[:h, :w].reshape(h // 2, 2, w // 2, 2).max(axis=(1, 3))
    if face_left:
        a = a[:, ::-1]
    out = np.zeros(a.shape + (4,), np.uint8)
    out[a] = col + (255,)
    edge = a & ~np.roll(a, 1 if sun_left else -1, axis=1)
    out[edge, :3] = rim
    top = a & ~np.roll(a, 1, axis=0)
    out[top, :3] = (np.array(col) * 0.4 + np.array(rim) * 0.6).astype(np.uint8)
    return Image.fromarray(out)


def sil_hand(name, half=True, face_left=False):
    hx, hy = hand(name)
    if face_left:
        hx = pose(name).width - 1 - hx
    return (hx // 2, hy // 2) if half else (hx, hy)


def angler(img, name, x, feet, waterline=None, half=True, sun_left=False, face_left=False, t=0.0,
           col=(12, 14, 24), rim=(255, 190, 130), refl=True):
    """Backlit angler silhouette standing (or wading) with a broken reflection in the water."""
    s = silhouette(name, half, col, rim, sun_left, face_left)
    left, top = int(x - s.width / 2), int(feet - s.height)
    a = np.array(s)
    if waterline is not None:
        cut = int(waterline) - top
        if 0 < cut < a.shape[0]:
            a[cut:, 3] = 0                                               # legs below the surface
            if refl:                                                      # reflection: mirrored, rippled, faded
                r = a[:cut][::-1].copy()
                for row in range(r.shape[0]):
                    r[row] = np.roll(r[row], int(round(np.sin(t * 5 + row * 0.7) * (1 + row * 0.04))), axis=0)
                r[..., 3] = (r[..., 3] * np.linspace(0.45, 0.0, r.shape[0])[:, None]).astype(np.uint8)
                img.alpha_composite(Image.fromarray(r), (left, int(waterline)))
        d = ImageDraw.Draw(img, "RGBA")
        hw = s.width * 0.3
        for k in range(2):
            ph = (t * 0.9 + k / 2) % 1
            rr = hw + ph * 12
            d.arc([x - rr, waterline - 1 - ph, x + rr, waterline + 2 + ph], 0, 180, fill=rim + (int(150 * (1 - ph)),))
        d.line([x - hw, waterline, x + hw, waterline], fill=rim + (170,))
    img.alpha_composite(Image.fromarray(a), (left, top))
    hx, hy = sil_hand(name, half, face_left)
    return left + hx, top + hy


def rod(img, hand_xy, ang, L, sgn=1, col=(12, 14, 24), rim=(255, 196, 140), bend=0.0):
    d = ImageDraw.Draw(img, "RGBA")
    x, y = hand_xy
    a = np.radians(ang)
    pts = [(x - sgn * np.cos(a) * 5, y + np.sin(a) * 5), (x, y)]
    for k in range(1, 9):
        u = k / 8
        ak = a - np.radians(bend * 70 * u * u)
        x += sgn * np.cos(ak) * L / 8
        y -= np.sin(ak) * L / 8
        pts.append((x, y))
    d.line(pts, fill=col + (255,), width=1)
    d.line([(q[0], q[1] - 1) for q in pts[2:6]], fill=rim + (120,), width=1)   # light catching the blank
    return pts[-1]


def fly_line(img, a, b, sag=6, col=(255, 226, 190), alpha=150):
    (x0, y0), (x1, y1) = a, b
    mx, my = (x0 + x1) / 2, max(y0, y1) + sag
    pts = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1)
           for u in np.linspace(0, 1, 16)]
    ImageDraw.Draw(img, "RGBA").line(pts, fill=col + (alpha,), width=1)


def reeds(img, t, side="both", col=(6, 8, 14)):
    """Dark out-of-focus foreground: grass/bush clusters from the sheet, swaying, framing the shot."""
    g = tint(sprite("env_grass"), col, 1.0)
    b = tint(sprite("env_bush"), col, 1.0)
    spots = [(-22, b, 0.0), (20, g, 1.3), (56, g, 2.2)] if side in ("left", "both") else []
    if side in ("right", "both"):
        spots += [(CW - 60, g, 0.7), (CW - 26, b, 1.9)]
    for x, s, ph in spots:
        img.alpha_composite(sway(s, t, 2.0, 1.1, ph), (int(x), CH - s.height + 10))


def branch(img, t, col=(6, 8, 14)):
    """Overhanging conifer bough entering from the top-right corner (depth framing)."""
    tr = tint(sprite("env_tree"), col, 1.0)
    s = sway(tr, t, 1.5, 0.8).transpose(Image.FLIP_TOP_BOTTOM)
    img.alpha_composite(s, (CW - s.width + 34, -22))

