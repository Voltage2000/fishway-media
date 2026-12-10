"""
GTA 6 reel - 5-second animation test (V5). No full render, no tiled or mirrored environment.

Two clips, 30 fps, 5 s, no audio:
  FISHWAY_GTA6_VIEW_V5_ANIM_TEST_9x16.mp4    1080x1920, static camera on the reference artwork only; the areas the
                                             taller environment will fill are plain placeholder bands (labelled)
  FISHWAY_GTA6_VIEW_V5_ANIM_TEST_CLOSEUP.mp4 1920x1080, the characters at 2x, pixel-for-pixel (nearest neighbour)
plus first-frame stills of both.

  python3 reels/gta_lake/test_anim.py
"""
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import scene_ref as sr

OUT = sr.OUT
FPS, DUR = 30, 5.0
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
PLACE = (28, 22, 36)


def encoder(path, w, h):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
                             "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                             path], stdin=subprocess.PIPE)


def placeholder_bands(img):
    """Cover everything outside the reference artwork (rows 841..1561 at the opening camera)."""
    top = int(round(sr.VY - sr.HY * sr.S0))
    bot = top + int(round(1024 * sr.S0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, sr.W, top - 1], fill=PLACE)
    d.rectangle([0, bot, sr.W, sr.H], fill=PLACE)
    f = ImageFont.truetype(FONT, 30)
    for y, t in [(top // 2 - 20, "SKY OVERSCAN - awaiting taller environment artwork"),
                 ((bot + sr.H) // 2 - 20, "FOREGROUND OVERSCAN - awaiting taller environment artwork")]:
        d.text((sr.W / 2 - f.getlength(t) / 2, y), t, font=f, fill=(150, 140, 165))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    sc = sr.Scene()
    sc.cam = lambda t: (0.0, 0.0)                              # static camera: never leaves the reference
    n = int(FPS * DUR)

    # 9:16 layout test
    p1 = os.path.join(OUT, "FISHWAY_GTA6_VIEW_V5_ANIM_TEST_9x16.mp4")
    enc = encoder(p1, sr.W, sr.H)
    for i in range(n):
        im = placeholder_bands(sc.frame(i / FPS, text=False))
        if i == 0:
            im.save(os.path.join(OUT, "FISHWAY_GTA6_VIEW_V5_ANIM_TEST_9x16_FRAME0.png"))
        enc.stdin.write(im.tobytes())
    enc.stdin.close(); enc.wait()

    # close-up: render at reference scale (1 ref px = 1 px) around the characters, then 2x nearest neighbour
    sr.W, sr.H, sr.S0 = 960, 540, 1.0
    sr.HX, sr.HY, sr.VX, sr.VY = 0.0, 411.0, -330.0, 411.0 - 380.0
    sc.birds = lambda img, t: None                              # birds are placed in 9:16 screen space
    p2 = os.path.join(OUT, "FISHWAY_GTA6_VIEW_V5_ANIM_TEST_CLOSEUP.mp4")
    enc = encoder(p2, 1920, 1080)
    for i in range(n):
        im = sc.frame(i / FPS, text=False).resize((1920, 1080), Image.NEAREST)
        if i == 0:
            im.save(os.path.join(OUT, "FISHWAY_GTA6_VIEW_V5_ANIM_TEST_CLOSEUP_FRAME0.png"))
        enc.stdin.write(im.tobytes())
    enc.stdin.close(); enc.wait()
    print("written", p1, p2)


if __name__ == "__main__":
    main()
