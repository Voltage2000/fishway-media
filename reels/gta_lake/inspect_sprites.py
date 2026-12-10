"""
400% inspection sheets for the Cal / Brody sprites: each sprite on white, black and checkerboard, plus the
reference crop, at 4x nearest-neighbour (every source pixel is a 4x4 block).

  python3 reels/gta_lake/inspect_sprites.py <layers dir> <out prefix>
"""
import sys
import cv2
import numpy as np

LAYERS = sys.argv[1] if len(sys.argv) > 1 else "ref/layers"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "/tmp/e2/inspect"
BOXES = {"cal": (345, 385, 585, 915), "brody": (830, 380, 1130, 915)}
ref = cv2.imread("ref/reference_v1.png")


def on(bg, spr):
    a = spr[..., 3:4].astype(np.float32) / 255
    return (spr[..., :3] * a + bg * (1 - a)).astype(np.uint8)


def checker(h, w, n=8):
    yy, xx = np.mgrid[0:h, 0:w]
    c = np.where(((xx // n) + (yy // n)) % 2 == 0, 210, 150).astype(np.uint8)
    return np.dstack([c, c, c])


def z4(im):
    return cv2.resize(im, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)


for name, (x0, y0, x1, y1) in BOXES.items():
    spr = cv2.imread(f"{LAYERS}/{name}.png", -1)
    h, w = spr.shape[:2]
    panels = [ref[y0:y1, x0:x1],
              on(np.full((h, w, 3), 255, np.uint8), spr),
              on(np.zeros((h, w, 3), np.uint8), spr),
              on(checker(h, w), spr)]
    row = np.hstack([np.pad(z4(p), ((40, 8), (8, 8), (0, 0)), constant_values=40) for p in panels])
    for i, t in enumerate(["REFERENCE", "ON WHITE", "ON BLACK", "ON CHECKER"]):
        cv2.putText(row, f"{name.upper()} {t} 400%", (16 + i * (w * 4 + 16), 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                    (255, 255, 255), 2)
    cv2.imwrite(f"{PREFIX}_{name}.png", row)
print("ok")
