"""FISHWAY - WHAT FISHING FEELS LIKE V2 - Scene 01 sunrise proof of concept (2.0 s).

Source: the owner-supplied ChatGPT storyboard (source/storyboard_chatgpt.png), panel 1.
The panel's own pixels are the artwork; nothing is redrawn with primitives. The 9:16 window
(270x480 panel pixels) is scaled by an exact 4x nearest-neighbour to 1080x1920.

Layers (all cut from the panel with masks; hidden areas rebuilt by inpainting from neighbours):
  plate      the panel with the embedded title and the three birds removed
  water      river surface: per-row ripple displacement inside the water mask only, sampled
             from a water-only plate (bank, grass and Cal inpainted out) so nothing outside
             the water is dragged in; the sun's reflection breaks and re-forms
  glitter    the brightest reflection pixels shimmer on a moving noise field
  mist       two slow wisp layers, colour-sampled from the panel's own mist, behind Cal
  grass      foreground grass and flowers bend in the wind over an inpainted clean plate
  leaves     the top-left foliage stirs (same method)
  birds      the panel's three birds, cut out and flown slowly across the sky
  Cal        untouched panel pixels, always on top of the mist and water
  title      "what fishing feels like..." as a separate layer (title.png), not baked into the art

python3 reels/feels_v2/sunrise_poc.py
"""
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "library", "reels", "feels_v2", "proof")
os.makedirs(OUT, exist_ok=True)
SB = os.path.join(HERE, "source", "storyboard_chatgpt.png")
W, H, UP, FPS, DUR = 270, 480, 4, 30, 2.0
CROP = (65, 96, 65 + W, 96 + H)                    # panel 1, 9:16 window around Cal and the sun

src = np.array(Image.open(SB).convert("RGB").crop(CROP)).astype(np.uint8)
yy, xx = np.mgrid[0:H, 0:W]
R, G, B = [src[..., i].astype(int) for i in range(3)]
LUM = (R * 3 + G * 6 + B) / 10


def poly(pts):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    return m.astype(bool)


def inpaint(img, mask, r=4, texture=True):
    """Fill a hole from its surroundings, then give the fill the panel's pixel texture back:
    snap it to the palette of the pixels around the hole with ordered dithering."""
    out = cv2.inpaint(img, mask.astype(np.uint8) * 255, r, cv2.INPAINT_TELEA)
    if not texture or not mask.any():
        return out
    ring = dilate(mask, 4) & ~mask
    pal = img[ring].reshape(-1, 3).astype(np.float32)
    k = min(24, max(2, len(pal) // 20))
    _, _, cen = cv2.kmeans(pal, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.5), 2, cv2.KMEANS_PP_CENTERS)
    fill = out[mask].astype(np.float32)
    jit = (np.tile((np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16 - 0.5,
                   (H // 4 + 1, W // 4 + 1))[:H, :W][mask] * 14)[:, None]
    d = ((fill[:, None, :] + jit[:, None] - cen[None]) ** 2).sum(-1)
    out[mask] = cen[d.argmin(1)].astype(np.uint8)
    return out


def dilate(m, k=1):
    return cv2.dilate(m.astype(np.uint8), np.ones((2 * k + 1, 2 * k + 1), np.uint8)).astype(bool)


# ------------------------------------------------------------------ masks (panel coordinates)
CAL = poly([(50, 160), (62, 152), (88, 158), (100, 176), (98, 196), (110, 212), (112, 240), (116, 268), (112, 300),
            (106, 330), (106, 372), (102, 412), (100, 438), (86, 440), (76, 420), (50, 440), (26, 436), (24, 400),
            (22, 360), (18, 320), (16, 270), (22, 232), (36, 210), (48, 196), (46, 176)])
TITLE_BOX = poly([(38, 34), (258, 34), (258, 108), (38, 108)])
_med = cv2.medianBlur(src, 15).astype(int)
_mlum = (_med[..., 0] * 3 + _med[..., 1] * 6 + _med[..., 2]) / 10
TITLE = TITLE_BOX & ((src.min(-1) > 205) | (LUM < _mlum - 22))
TITLE = dilate(TITLE, 1) & TITLE_BOX
BIRD_BOX = poly([(178, 116), (232, 116), (232, 160), (178, 160)])
BIRDS = BIRD_BOX & (LUM < 120)
BIRDS = dilate(BIRDS, 1)

WATER_REGION = poly([(112, 292), (150, 290), (190, 289), (230, 288), (270, 287), (270, 430), (250, 424), (228, 432),
                     (214, 446), (206, 440), (200, 400), (180, 382), (150, 372), (118, 368)]) & ~CAL
greenish = (G > B + 18) & (G >= R * 0.70)
flower = (R > 170) & (G > 120) & (B < 95) & ((R - B) > 110)
dark = LUM < 70
GRASS_ZONE = (poly([(0, 270), (52, 270), (40, 330), (60, 480), (0, 480)]) |
              poly([(100, 352), (150, 350), (200, 362), (218, 400), (210, 456), (120, 456), (96, 430)]) |
              poly([(218, 378), (270, 372), (270, 480), (214, 480)]) |
              poly([(0, 440), (270, 440), (270, 480), (0, 480)]))
GRASS = GRASS_ZONE & ~CAL & (greenish | flower | (dark & (yy > 352)))
WATER = WATER_REGION & ~dilate(GRASS, 1)
LEAF_ZONE = poly([(0, 0), (80, 0), (60, 40), (36, 70), (24, 110), (0, 118)])
LEAVES = LEAF_ZONE & (greenish | flower | (LUM < 80))

# ------------------------------------------------------------------ plates
def rebuild_sky(img, y0, y1, x0, x1, donor=(110, 154)):
    """Replace the band where the old title sat with real sky texture from just below it: the donor
    rows are mirrored up into the hole, then each row is re-coloured to the gradient expected at
    that height (interpolated between the clean rows above and below the hole). Edges are dithered."""
    out = img.astype(np.float32).copy()
    top = img[y0 - 3:y0, x0:x1].reshape(-1, 3).mean(0)
    bot = img[y1:y1 + 3, x0:x1].reshape(-1, 3).mean(0)
    dsrc = img[donor[0]:donor[1], x0:x1].astype(np.float32)
    n = len(dsrc)
    for y in range(y0, y1):
        u = (y - y0) / max(1, y1 - y0 - 1)
        want = top * (1 - u) + bot * u
        k = (y1 - 1 - y) % (2 * n)
        r = dsrc[k if k < n else 2 * n - 1 - k].copy()                # ping-pong through the donor rows
        kk = (y1 - 1 - y) % 32                                         # left edge: pines start lower down,
        r[:42] = dsrc[kk if kk < 16 else 31 - kk][:42]                 # so use only the top 16 donor rows there
        out[y, x0:x1] = r * (want / np.maximum(1, r.mean(0)))
    for k in range(7):                                             # dithered seams, 7 rows each side
        for y, frac in ((y0 + k, 1 - (k + 0.5) / 7), (y1 - 1 - k, 1 - (k + 0.5) / 7)):
            keep = BAYER4[y % 4][(np.arange(x0, x1)) % 4] < frac
            out[y, x0:x1][keep] = img[y, x0:x1][keep]
    return out.clip(0, 255).astype(np.uint8)


BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
# the old title: its letters AND its soft dark glow are replaced by rebuilt sky; the leaves that
# overlap the left end of the box are kept from the original
plate = rebuild_sky(inpaint(src, BIRDS, 5), 22, 116, 0, W)
_leaf_keep = poly([(0, 0), (80, 0), (60, 40), (36, 70), (24, 110), (0, 118)]) & (((G > B + 18) & (G >= R * 0.70)) | (LUM < 80))
_pl = (plate[..., 0].astype(int) * 3 + plate[..., 1].astype(int) * 6 + plate[..., 2].astype(int)) / 10
_ticks = (yy >= 22) & (yy < 116) & (xx > 60) & (_pl < 110)          # stray dark specks carried in by the donor rows
plate = inpaint(plate, dilate(_ticks, 1), 3)
plate[_leaf_keep] = src[_leaf_keep]
plate = inpaint(plate, BIRDS, 5)                               # the birds (they are re-added as moving cut-outs)
# water-only plate: everything that isn't water inside the band is rebuilt from the water around it
band = poly([(100, 280), (270, 280), (270, 460), (100, 460)])
water_plate = inpaint(plate, band & ~WATER, 6)
# clean plates behind the moving grass and leaves
grass_plate = inpaint(plate, dilate(GRASS, 1), 5)
leaf_plate = inpaint(plate, dilate(LEAVES, 1), 5)
bird_sprites = []
n, lab = cv2.connectedComponents(BIRDS.astype(np.uint8))
for k in range(1, n):
    m = lab == k
    ys, xs = np.nonzero(m)
    if len(ys) < 6:
        continue
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sp = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    sub = m[y0:y1, x0:x1] & (LUM[y0:y1, x0:x1] < 120)
    sp[sub, :3] = src[y0:y1, x0:x1][sub]
    sp[sub, 3] = 255
    bird_sprites.append((x0, y0, sp))

# mist: two wisp textures, coloured from the panel's own mist
mist_col = np.median(src[(yy > 226) & (yy < 250) & (xx > 120) & (xx < 180)], axis=0)


def wisps(seed, cx, cy):
    rng = np.random.default_rng(seed)
    w2 = W * 2
    out = np.zeros((H, w2), np.float32)
    amp = 1.0
    for o in range(3):
        fx, fy = max(2, cx >> o), max(2, cy >> o)
        gw, gh = w2 // fx + 3, H // fy + 3
        sm = Image.fromarray(rng.uniform(0, 255, (gh, gw)).astype(np.uint8))
        out += np.asarray(sm.resize((gw * fx, gh * fy), Image.BICUBIC), np.float32)[:H, :w2] / 255 * amp
        amp *= 0.5
    out /= 1.75
    return np.tile(out, (1, 2))[:, : w2 * 2]


M1, M2 = wisps(11, 70, 7), wisps(12, 46, 5)
MIST_BAND = np.clip(1 - np.abs(yy - 252) / 44, 0, 1) ** 1.3
MIST_BAND2 = np.clip(1 - np.abs(yy - 300) / 26, 0, 1) ** 1.5
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
BAY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]
SHIM = np.random.default_rng(5).random((H, W * 3)).astype(np.float32)
SHIM = cv2.GaussianBlur(SHIM, (0, 0), 1.2)


def frame(t):
    img = leaf_plate.copy().astype(np.float32)
    img[~LEAF_ZONE] = grass_plate[~LEAF_ZONE]
    # -- water: rows slide a little, more toward the viewer; the sun column breaks up and re-forms
    wp = water_plate.astype(np.float32)
    wat = np.empty_like(wp)
    for y in range(H):
        u = np.clip((y - 288) / 160, 0, 1)
        a = 0.6 + 2.2 * u
        dx = a * np.sin(y * 0.9 - t * 4.2) + 0.7 * a * np.sin(y * 0.37 + t * 2.3)
        wat[y] = np.roll(wp[y], int(round(dx)), axis=0)
    off = int(t * 9)
    sh = SHIM[:, off:off + W]
    bright = WATER & (wat.mean(-1) > 200)
    k = np.clip((sh - 0.5) * 3.2, -0.25, 0.35)
    wat[bright] *= (1 + k[bright, None])
    img[WATER] = wat[WATER]
    # -- mist drifting right to left over the river and the far trees (behind Cal)
    for tex, band, sp, al in [(M1, MIST_BAND, 5.0, 0.55), (M2, MIST_BAND2, -3.5, 0.45)]:
        o = int(W + t * sp) % (W * 2)
        n_ = tex[:, o:o + W]
        a_ = np.clip((n_ - 0.48) * 2.6, 0, 1) * band * al
        a_ = np.floor(a_ * 6 + BAY) / 6
        a_[CAL] = 0
        img = img * (1 - a_[..., None]) + mist_col * a_[..., None]
    # -- foreground grass bending in the wind (rooted at the bottom of each clump)
    gl = np.zeros((H, W, 3), np.float32)
    gm = np.zeros((H, W), bool)
    gys, gxs = np.nonzero(GRASS)
    base = {0: 480}
    for y, x in zip(gys, gxs):
        root = 480 if x < 60 or x > 212 else 456
        h = max(1, root - y)
        dx = int(round(1.6 * (h / 120) ** 1.4 * (0.6 + np.sin(t * 2.4 + x * 0.05))))
        nx = x + dx
        if 0 <= nx < W:
            gl[y, nx] = src[y, x]
            gm[y, nx] = True
    img[gm] = gl[gm]
    # -- foliage top-left stirring
    lys, lxs = np.nonzero(LEAVES)
    for y, x in zip(lys, lxs):
        dx = int(round(1.0 * np.sin(t * 1.7 + y * 0.08)))
        nx = x + dx
        if 0 <= nx < W:
            img[y, nx] = src[y, x]
    # -- birds gliding away over the sunrise, wings flapping (row squash every other beat)
    out = Image.fromarray(img.clip(0, 255).astype(np.uint8)).convert("RGBA")
    for i, (x0, y0, sp) in enumerate(bird_sprites):
        bx = x0 - t * (6 + i * 1.5)
        by = y0 - t * (1.5 + i * 0.5)
        s = Image.fromarray(sp)
        if int(t * 6 + i) % 2:
            s = s.resize((s.width, max(1, s.height - 1)), Image.NEAREST)
        out.alpha_composite(s, (int(round(bx)), int(round(by))))
    # -- Cal: the panel's own pixels, on top of mist and water
    o = np.array(out)
    o[CAL, :3] = src[CAL]
    return Image.fromarray(o[..., :3])


def title_layer():
    """'what fishing feels like...' on its own layer: chunky pixel lettering (no anti-aliasing) on the
    270 grid, white with a dark 1-px outline and a soft drop shadow, readable on light and dark skies."""
    lay = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(lay)
    d.fontmode = "1"
    f = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/ofl/firasans/FiraSans-Bold.ttf", 25)
    lines = ["what fishing", "feels like…"]
    y = 42
    for ln in lines:
        w = d.textlength(ln, font=f)
        x = int((W - w) / 2)
        for dx, dy in [(1, 3), (2, 3), (0, 3)]:
            d.text((x + dx, y + dy), ln, font=f, fill=(34, 22, 48, 110))
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            d.text((x + dx, y + dy), ln, font=f, fill=(40, 26, 56, 150))
        d.text((x, y), ln, font=f, fill=(255, 252, 246, 255))
        y += 30
    return lay


if __name__ == "__main__":
    title = title_layer()
    title.resize((W * UP, H * UP), Image.NEAREST).save(os.path.join(OUT, "title_layer_1080x1920.png"))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * UP}x{H * UP}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", os.path.join(OUT, "FISHWAY_FEELS_V2_SUNRISE_PROOF.mp4")], stdin=subprocess.PIPE)
    for k in range(int(DUR * FPS)):
        fr = frame(k / FPS).convert("RGBA")
        fr.alpha_composite(title)
        big = fr.convert("RGB").resize((W * UP, H * UP), Image.NEAREST)
        if k == 30:
            big.save(os.path.join(OUT, "proof_frame_1.0s.png"))
        p.stdin.write(big.tobytes())
    p.stdin.close(); p.wait()
    # layers for review / reuse
    L = os.path.join(OUT, "layers"); os.makedirs(L, exist_ok=True)
    Image.fromarray(plate).save(os.path.join(L, "plate_no_title_no_birds.png"))
    Image.fromarray(water_plate).save(os.path.join(L, "water_plate.png"))
    Image.fromarray(grass_plate).save(os.path.join(L, "clean_plate_behind_grass.png"))
    for name, m in [("mask_cal", CAL), ("mask_water", WATER), ("mask_grass", GRASS), ("mask_leaves", LEAVES), ("mask_title_removed", TITLE)]:
        Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(L, f"{name}.png"))
    cal = np.zeros((H, W, 4), np.uint8); cal[CAL, :3] = src[CAL]; cal[CAL, 3] = 255
    Image.fromarray(cal).save(os.path.join(L, "cal_sunrise_cutout.png"))
    print("proof done")
