"""Cut Cal & Brody (and props/effects) out of MASTER SPRITE SHEET V2 as transparent PNGs.

Run once:  python3 tools/extract_sprites.py
Output:    library/characters/sprites/<name>.png  (+ _contact_sheet.png to eyeball them)

How: each pose sits in its own cell on a dark navy background. We flood-fill that
background from the cell edges (low tolerance so dark hair/trousers survive), then
remove leftover background-coloured fringe pixels and tiny specks. The character's own
pixels are never repainted - only background is removed.
"""
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(ROOT, "library/characters/MASTER_SPRITE_SHEET_V2_FINAL_poster.png")
OUT = os.path.join(ROOT, "library/characters/sprites")
BG = np.array([3, 23, 33])

# poster pixel boxes (left, top, right, bottom); label plates excluded
CAL_X = [303, 428, 552, 676, 800, 925, 1050, 1180, 1312, 1427]
CAL_N = ["idle", "talk_a", "talk_b", "react", "nod", "think", "point", "excited", "laugh", "arms_crossed"]
BRODY_X = [320, 445, 570, 694, 818, 945, 1070, 1195, 1320, 1417]
BRODY_N = ["idle", "talk_a", "talk_b", "react", "cheer", "point", "think", "laugh", "agree", "pump"]
BOXES = {}
# each pose gets the full cell width (up to the next cell) so wide poses - a raised fist, a
# pointing arm - are never sliced; neighbouring cell borders are removed by the line filter below
for i, (x, n) in enumerate(zip(CAL_X, CAL_N)):
    right = CAL_X[i + 1] - 6 if i + 1 < len(CAL_X) else 1530
    BOXES[f"cal_{n}"] = (x - 8, 113, right, 263)
for i, (x, n) in enumerate(zip(BRODY_X, BRODY_N)):
    right = BRODY_X[i + 1] - 4 if i + 1 < len(BRODY_X) else 1530
    BOXES[f"brody_{n}"] = (x - 6, 338, right, 489)
for i, n in enumerate(["neutral", "talk", "surprised", "smirk", "laugh"]):
    BOXES[f"cal_face_{n}"] = (95 + i * 92, 608, 177 + i * 92, 690)
for i, n in enumerate(["neutral", "talk", "excited", "surprised", "laugh"]):
    BOXES[f"brody_face_{n}"] = (95 + i * 92, 730, 177 + i * 92, 812)
for i, n in enumerate(["neutral", "talk", "surprised", "smirk", "laugh"]):      # frameless busts
    BOXES[f"cal_bust_{n}"] = (99 + i * 92, 612, 173 + i * 92, 687)
for i, n in enumerate(["neutral", "talk", "excited", "surprised", "laugh"]):
    BOXES[f"brody_bust_{n}"] = (99 + i * 92, 734, 173 + i * 92, 809)
BOXES.update({
    "cal_portrait": (12, 112, 150, 305), "brody_portrait": (14, 337, 185, 538),
    "cal_phone_hold": (620, 595, 690, 685), "cal_phone_show": (728, 595, 815, 685),
    "brody_pack_adjust": (582, 720, 680, 820), "brody_gear_open": (705, 725, 825, 820),
    "brody_cast": (825, 715, 990, 818), "brody_wade": (950, 715, 1090, 820),
    "fx_exclaim": (692, 925, 752, 975), "fx_burst": (762, 925, 818, 975),
    "fx_dots": (884, 925, 940, 975), "fx_splash": (1040, 925, 1100, 975),
    "prop_float": (1282, 652, 1312, 728), "env_tree": (558, 900, 655, 985),
    "env_rock": (180, 915, 262, 985), "env_log": (480, 925, 560, 985),
    "env_grass": (290, 915, 365, 985), "env_bush": (372, 915, 465, 985),
})


def key_out(cell, fringe=42):
    """Remove the sheet's blue-teal background (and its grid lines) from one cell.

    Background pixels are dark AND blue-tinted (blue clearly above red). The characters'
    darks - black bag, brown hair, grey trousers - are neutral, so they survive even when
    they touch the background. Only blue-dark regions connected to the cell edge go.
    """
    a = np.array(cell.convert("RGBA"))
    rgb = a[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    bluish_dark = (b - r > 14) & (np.maximum(np.maximum(r, g), b) < 80)
    lab, n = ndimage.label(bluish_dark)
    edge_labels = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge_labels))
    near_bg = np.abs(rgb - BG).sum(-1) < fringe
    for _ in range(2):                         # peel background-coloured fringe off the edge
        edge = ndimage.binary_dilation(bg) & ~bg
        bg |= edge & near_bg
    solid = ~bg
    lab, n = ndimage.label(solid)              # drop specks
    if n:
        sizes = ndimage.sum(solid, lab, range(1, n + 1))
        objs = ndimage.find_objects(lab)
        keep_ids = []
        for i, (sz, sl) in enumerate(zip(sizes, objs)):
            hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            thin_line = min(hh, ww) <= 3 and max(hh, ww) > 12     # leftover cell border / label line
            if sz >= 25 and not thin_line:
                keep_ids.append(i + 1)
        solid &= np.isin(lab, keep_ids)
        # keep only the main figure plus pieces near it (drops bits of a neighbouring cell)
        lab2, n2 = ndimage.label(ndimage.binary_dilation(solid, iterations=3))
        if n2 > 1:
            sizes2 = ndimage.sum(solid, lab2, range(1, n2 + 1))
            main = int(np.argmax(sizes2)) + 1
            solid &= lab2 == main
    a[..., 3] = np.where(solid, 255, 0)
    a[~solid, :3] = 0
    out = Image.fromarray(a)
    return out.crop(out.getbbox()) if out.getbbox() else out


def key_out_flood(cell, thresh=20, fringe=42):
    """Older flood-fill keying - better for scenery/props whose darks are blue-green."""
    im = cell.convert("RGBA")
    w, h = im.size
    marker = (255, 0, 255, 255)
    for x in range(w):
        for y in (0, h - 1):
            if im.getpixel((x, y)) != marker:
                ImageDraw.floodfill(im, (x, y), marker, thresh=thresh)
    for y in range(h):
        for x in (0, w - 1):
            if im.getpixel((x, y)) != marker:
                ImageDraw.floodfill(im, (x, y), marker, thresh=thresh)
    a = np.array(im)
    bg = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
    a[..., 3] = np.where(bg, 0, 255)
    a[bg, :3] = 0
    out = Image.fromarray(a)
    return out.crop(out.getbbox()) if out.getbbox() else out


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.open(SHEET).convert("RGB")
    sprites = {}
    for name, box in BOXES.items():
        scenery = name.startswith(("env_", "prop_", "fx_"))
        sprites[name] = (key_out_flood if scenery else key_out)(sheet.crop(box))
        sprites[name].save(os.path.join(OUT, f"{name}.png"))
    # contact sheet on a light background, so leftover dark fringe is obvious
    cols, cell = 8, 200
    rows = (len(sprites) + cols - 1) // cols
    cs = Image.new("RGBA", (cols * cell, rows * cell), (235, 200, 140, 255))
    d = ImageDraw.Draw(cs)
    for i, (name, s) in enumerate(sprites.items()):
        x, y = (i % cols) * cell, (i // cols) * cell
        sc = min(170 / s.width, 160 / s.height, 2)
        t = s.resize((max(1, int(s.width * sc)), max(1, int(s.height * sc))), Image.NEAREST)
        cs.alpha_composite(t, (x + (cell - t.width) // 2, y + 5))
        d.text((x + 4, y + cell - 16), name, fill=(0, 0, 0))
    cs.save(os.path.join(OUT, "_contact_sheet.png"))
    print(len(sprites), "sprites ->", OUT)


if __name__ == "__main__":
    main()
