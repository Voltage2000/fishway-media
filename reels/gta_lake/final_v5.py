"""
GTA 6 reel - FINAL V5 (14 s, 1080x1920, 30 fps, no audio).

Owner-approved framing: a slow pan from Cal across the sunset to Brody with a subtle 10% pull-back, the camera
always inside the original 1536x1024 artwork (no extensions, mirroring, tiling or bands anywhere).

How a frame is made
  1. The layered scene (sky, drifting clouds, birds, cliffs, rippling lake, swaying grass, pine, rigged Cal and
     Brody with rods and lines) is rendered at the artwork's own resolution, only for the camera window.
  2. That window is enlarged 4x with hard pixel edges, moved to the exact (sub-pixel) camera position at 2x the
     output size, then area-downscaled to 1080x1920: crisp pixel art with smooth camera motion.
  3. The caption is drawn on top in output space.

  python3 reels/gta_lake/final_v5.py --still 0 7 14        # QC stills
  python3 reels/gta_lake/final_v5.py --worker 0 2          # render every 2nd frame starting at 0 (PNG)
  python3 reels/gta_lake/final_v5.py --encode              # frames -> MP4
"""
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import scene_ref as sr

FPS, DUR = 30, 14.0
W, H = 1080, 1920
REF_W, REF_H = 1536, 1024
FRAMES = "/tmp/e2/final_v5"
OUT_MP4 = os.path.join(sr.OUT, "FISHWAY_GTA6_VIEW_FINAL_V5.mp4")
CAPTION = sr.CAPTION
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"

# camera (reference px): window height eases from 90% to 100% of the art; centre pans from Cal to Brody
CX0, CX1 = 590.0, 980.0
H0, H1 = 0.90 * REF_H, 1.0 * REF_H


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)          # smootherstep: gentle start and stop


def window(t):
    u = smooth(t / DUR)
    h = H0 + (H1 - H0) * u
    w = h * 9 / 16
    cx = CX0 + (CX1 - CX0) * u
    cx = min(max(cx, w / 2), REF_W - w / 2)
    y0 = REF_H - h                                       # bottom edge stays on the art's bottom edge
    return cx - w / 2, y0, w, h


def birds_ref(img, t):
    """A few distant birds crossing the sky (reference px, drawn in the render window)."""
    d = ImageDraw.Draw(img, "RGBA")
    # below the caption, against the sunset glow, plus a pair high in the sky above it
    for x0, y0, sp, ph in [(470, 292, 15, 0.0), (492, 300, 15, 1.3), (452, 306, 14.5, 2.2),
                           (700, 286, 12, 1.8), (720, 70, 9, 0.7), (738, 78, 9, 2.9)]:
        xr = x0 + sp * t
        yr = y0 + 3 * math.sin(t * 0.7 + ph)
        x, y = xr + sr.VX, yr + (sr.VY - sr.HY)
        wy = -2 if math.sin(t * 6.5 + ph) > 0 else 2
        d.line([(x - 4, y + wy), (x, y), (x + 4, y + wy)], fill=(62, 34, 60, 235), width=2)


class Final:
    def __init__(self):
        self.sc = sr.Scene()
        self.sc.cam = lambda t: (0.0, 0.0)               # all layers at the artwork's own geometry
        self.sc.birds = birds_ref
        self.font = ImageFont.truetype(FONT, 46)

    def frame(self, t):
        x0, y0, w, h = window(t)
        ix0, iy0 = int(math.floor(x0)), int(math.floor(y0))
        ix1, iy1 = min(REF_W, int(math.ceil(x0 + w)) + 1), min(REF_H, int(math.ceil(y0 + h)) + 1)
        sr.W, sr.H, sr.S0 = ix1 - ix0, iy1 - iy0, 1.0
        sr.HX, sr.HY, sr.VX, sr.VY = 0.0, 411.0, -float(ix0), 411.0 - iy0
        win = np.asarray(self.sc.frame(t, text=False))
        up = cv2.resize(win, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
        # exact sub-pixel window -> 2x output, then area downscale
        s = (2 * W) / (w * 4)
        M = np.float32([[s, 0, -(x0 - ix0) * 4 * s], [0, s, -(y0 - iy0) * 4 * s]])
        big = cv2.warpAffine(up, M, (2 * W, 2 * H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA)
        img = Image.fromarray(out).convert("RGBA")
        self.caption(img)
        return img.convert("RGB")

    def caption(self, img):
        f = self.font
        words = CAPTION.split()
        best = min(range(1, len(words)), key=lambda i: max(f.getlength(" ".join(words[:i])), f.getlength(" ".join(words[i:]))))
        lines = [" ".join(words[:best]), " ".join(words[best:])]
        y = 250
        sh = Image.new("RGBA", img.size)
        sd = ImageDraw.Draw(sh)
        for i, l in enumerate(lines):
            sd.text((W / 2 - f.getlength(l) / 2, y + i * 60 + 3), l, font=f, fill=(24, 10, 34, 190))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
        d = ImageDraw.Draw(img)
        for i, l in enumerate(lines):
            d.text((W / 2 - f.getlength(l) / 2, y + i * 60), l, font=f, fill=(255, 255, 255, 255))


def main():
    if "--still" in sys.argv:
        fin = Final()
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1:]]
        for t in ts:
            fin.frame(t).save(f"/tmp/e2/final_t{t:04.1f}.png")
        print("stills ok")
    elif "--worker" in sys.argv:
        i = sys.argv.index("--worker")
        k, n = int(sys.argv[i + 1]), int(sys.argv[i + 2])
        os.makedirs(FRAMES, exist_ok=True)
        fin = Final()
        for f in range(k, int(FPS * DUR), n):
            p = os.path.join(FRAMES, f"f{f:04d}.png")
            if not os.path.exists(p):
                fin.frame(f / FPS).save(p, compress_level=1)
        print("worker done", k)
    elif "--encode" in sys.argv:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FRAMES, "f%04d.png"),
                        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", OUT_MP4], check=True)
        print("encoded", OUT_MP4)


if __name__ == "__main__":
    main()
