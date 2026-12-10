"""
GTA 6 reel - END CARD (separate file, 5 s, 1080x1920, 30 fps, no audio).

Starts exactly on the reel's final framing (t = 14 s) so it can be joined straight on: the scene keeps living
(water, clouds, grass, pine, birds, Cal/Brody idle) with the camera held on the last frame, inside the artwork.
  0.0-0.5  the reel caption fades out
  0.3-1.2  the light sinks toward blue hour
  0.6-1.5  the official FISHWAY logo (unchanged, scaled only) fades in over the sky
  1.5-2.1  "LESS SEARCHING. MORE FISHING."   2.0-2.6  @fishwaygear      (same style as the earlier end card)
  4.4-5.0  a soft dip toward dark

  python3 reels/gta_lake/endcard_v5.py [--still 0,1,3,4.9]
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

import final_v5 as F
import scene_ref as sr
from PIL import ImageFont

LEN, FPS = 5.0, 30
W, H = F.W, F.H
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOGO_PATH = os.path.join(ROOT, "library", "brand", "FISHWAY_logo_official.jpg")
LOGO_SIZE, LOGO_Y = 400, 70
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
OUT_MP4 = os.path.join(sr.OUT, "FISHWAY_GTA6_VIEW_FINAL_V5_ENDCARD.mp4")
OUT_STILL = os.path.join(sr.OUT, "FISHWAY_GTA6_VIEW_FINAL_V5_ENDCARD_STILL.png")


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def text(img, s, y, size, col, k):
    if k <= 0:
        return
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    d.fontmode = "1"                                          # hard-edged, like the pixel art
    f = ImageFont.truetype(MONO, size)
    x = int((W - d.textlength(s, font=f)) / 2)
    for dx, dy in ((4, 6), (2, 4), (-2, 2), (2, 0)):
        d.text((x + dx, y + dy), s, font=f, fill=(20, 14, 10, int(255 * k)))
    d.text((x, y), s, font=f, fill=col + (int(255 * k),))
    img.alpha_composite(lay)


class EndCard(F.Final):
    def __init__(self):
        super().__init__()
        self.logo = Image.open(LOGO_PATH).convert("RGBA").resize((LOGO_SIZE, LOGO_SIZE), Image.LANCZOS)

    def caption(self, img):                                   # caption is drawn per frame with its own fade
        pass

    def card(self, t):
        img = super().frame(F.DUR + t)                        # the reel's final framing, scene still animating
        a = np.asarray(img).astype(np.float32)
        dusk = ease((t - 0.3) / 0.9) * 0.40                   # sinking toward blue hour
        a = a * (1 - dusk) + a * np.array([0.42, 0.46, 0.66]) * dusk
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        kc = 1 - ease(t / 0.5)                                # the reel's caption hands over to the card
        if kc > 0:
            lay = Image.new("RGBA", img.size)
            F.Final.caption(self, lay)
            arr = np.array(lay)
            arr[..., 3] = (arr[..., 3] * kc).astype(np.uint8)
            img.alpha_composite(Image.fromarray(arr))
        k = ease((t - 0.6) / 0.9)                             # logo
        if k > 0:
            y = int(LOGO_Y - (1 - k) * 18)
            x = (W - LOGO_SIZE) // 2
            sh = Image.new("RGBA", img.size)
            ImageDraw.Draw(sh).rectangle([x + 12, y + 16, x + LOGO_SIZE + 12, y + LOGO_SIZE + 16], fill=(10, 6, 8, int(110 * k)))
            img.alpha_composite(sh)
            lg = np.array(self.logo)
            lg[..., 3] = (lg[..., 3] * k).astype(np.uint8)
            img.alpha_composite(Image.fromarray(lg), (x, y))
        ty = LOGO_Y + LOGO_SIZE + 34
        text(img, "LESS SEARCHING. MORE FISHING.", ty, 42, (255, 244, 226), ease((t - 1.5) / 0.6))
        text(img, "@fishwaygear", ty + 66, 38, (255, 200, 120), ease((t - 2.0) / 0.6))
        fade = ease((t - 4.4) / 0.6)
        if fade > 0:
            img = Image.blend(img, Image.new("RGBA", img.size, (8, 6, 10, 255)), fade * 0.6)
        return img.convert("RGB")


def main():
    ec = EndCard()
    if "--still" in sys.argv:
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            ec.card(T).save(f"/tmp/e2/end_{T:04.2f}.png")
        return
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT_MP4], stdin=subprocess.PIPE)
    for k in range(int(LEN * FPS)):
        im = ec.card(k / FPS)
        if k == 90:
            im.save(OUT_STILL)
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    print("written", OUT_MP4)


if __name__ == "__main__":
    main()
