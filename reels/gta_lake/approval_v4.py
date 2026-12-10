"""
GTA 6 reel, V4 approval package (no video render).

Writes into library/reels/gta_lake/ (new V4 names; earlier versions untouched):
  FISHWAY_GTA6_VIEW_V4_SPRITES.png          isolated Cal + Brody (transparent checker, rod + line, anchors, idle range)
  FISHWAY_GTA6_VIEW_V4_ENVIRONMENT_ONLY.png  environment without characters or text, opening and final camera
  FISHWAY_GTA6_VIEW_V4_STILL_00s/07s/14s.png full 1080x1920 integrated frames
  FISHWAY_GTA6_VIEW_V4_REFERENCE_COMPARISON.png  reference vs the matching area of the opening frame
  cal_v4.png / brody_v4.png                  the clean transparent sprites (ref scale) in sprites/

Run:  python3 reels/gta_lake/approval_v4.py
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import scene_ref as sr

OUT = sr.OUT
SPR = os.path.join(OUT, "sprites")
os.makedirs(SPR, exist_ok=True)
FONT_PATH = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"


def font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        return ImageFont.load_default()


def checker(w, h, n=16):
    yy, xx = np.mgrid[0:h, 0:w]
    c = np.where(((xx // n) + (yy // n)) % 2 == 0, 205, 160).astype(np.uint8)
    return Image.fromarray(np.dstack([c, c, c]))


def unpremul(big):
    a = big[..., 3:4]
    rgb = np.where(a > 0, big[..., :3] * 255.0 / np.maximum(a, 1), 0)
    return Image.fromarray(np.clip(np.dstack([rgb, a]), 0, 255).astype(np.uint8), "RGBA")


def label(img, xy, text, size=30, fill=(255, 255, 255)):
    d = ImageDraw.Draw(img)
    f = font(size)
    x, y = xy
    d.text((x + 2, y + 2), text, font=f, fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=fill)


def sprites(sc):
    """Two rows (Cal, Brody); columns: idle t=0, idle t=2.1 (breath/shift/rod), anchors marked. 2x nearest zoom."""
    panels = []
    for which, name, feet, hand in [("cal", "CAL", sc.cal_feet, sc.cal_hand), ("bro", "BRODY", sc.bro_feet, sc.bro_hand)]:
        row = []
        for t in (0.0, 2.1):
            big, sx, sy, _ = sc.char_ref(which, t)
            row.append((unpremul(big), sx, sy))
        # clean transparent sprite (no rod) for the library
        spr = sc.cal if which == "cal" else sc.bro
        unpremul(spr.astype(np.float32)).save(os.path.join(SPR, f"{'cal' if which == 'cal' else 'brody'}_v4.png"))
        panels.append((name, row, feet, hand))
    cw, ch = panels[0][1][0][0].size
    Z = 2
    pw, ph = cw * Z // 2, ch * Z // 2          # show at 1x ref scale (sprite is drawn at ref scale)
    sheet = Image.new("RGB", (pw * 2 + 60, (ph + 70) * 2 + 40), (28, 22, 36))
    for r, (name, row, feet, hand) in enumerate(panels):
        for c, (im, sx, sy) in enumerate(row):
            bg = checker(cw, ch)
            bg.paste(im, (0, 0), im)
            d = ImageDraw.Draw(bg)
            for (ax, ay), col in [(feet, (0, 220, 255)), (hand, (255, 60, 160))]:
                x, y = ax - sx, ay - sy
                d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=col, width=3)
            bg = bg.resize((pw, ph), Image.NEAREST)
            X, Y = 20 + c * (pw + 20), 60 + r * (ph + 70)
            sheet.paste(bg, (X, Y))
            label(sheet, (X, Y - 44), f"{name}  idle t={'0.0' if c == 0 else '2.1'}s", 30)
    label(sheet, (20, sheet.height - 36), "cyan = feet anchor   magenta = hand/rod pivot   rod + line drawn separately from the sprite", 22)
    sheet.save(os.path.join(OUT, "FISHWAY_GTA6_VIEW_V4_SPRITES.png"))


def main():
    sc = sr.Scene()
    sprites(sc)

    env0 = sc.frame(0.0, chars=False, text=False)
    env14 = sc.frame(14.0, chars=False, text=False)
    e = Image.new("RGB", (1080 * 2 + 40, 1920), (28, 22, 36))
    e.paste(env0, (0, 0)); e.paste(env14, (1120, 0))
    label(e, (30, 30), "ENVIRONMENT ONLY  0s", 44); label(e, (1150, 30), "ENVIRONMENT ONLY  14s", 44)
    e.resize((e.width // 2, e.height // 2), Image.LANCZOS).save(os.path.join(OUT, "FISHWAY_GTA6_VIEW_V4_ENVIRONMENT_ONLY.png"))

    frames = {}
    for t in (0.0, 7.0, 14.0):
        im = sc.frame(t)
        frames[t] = im
        im.save(os.path.join(OUT, f"FISHWAY_GTA6_VIEW_V4_STILL_{int(t):02d}s.png"))

    # comparison: the reference vs the same area of the opening frame (billboard mapping at pull 0)
    ref = Image.open(os.path.join(os.path.dirname(__file__), "ref", "reference_v1.png")).convert("RGB")
    y0 = int(round(sr.VY - sr.HY * sr.S0))
    crop = frames[0.0].crop((0, y0, 1080, y0 + int(1024 * sr.S0)))
    refs = ref.resize(crop.size, Image.LANCZOS)
    cmp_ = Image.new("RGB", (1080, crop.height * 2 + 130), (28, 22, 36))
    cmp_.paste(refs, (0, 50)); cmp_.paste(crop, (0, crop.height + 110))
    label(cmp_, (20, 8), "REFERENCE (your artwork)", 34)
    label(cmp_, (20, crop.height + 66), "V4 OPENING FRAME, same area (layered rebuild)", 34)
    cmp_.save(os.path.join(OUT, "FISHWAY_GTA6_VIEW_V4_REFERENCE_COMPARISON.png"))
    print("approval package written")


if __name__ == "__main__":
    main()
