"""FISHWAY - WHAT FISHING FEELS LIKE (Expanded V2) - 5 s end card, appended to the approved 24 s cut.

24.0-29.0  The sunset shot keeps drifting back while the light falls to blue hour; the official logo
           fades in over the sky with the tagline and the handle beneath it. The approved 24 s video
           frames are reused as they are; only these 5 s are rendered.

python3 reels/feels_anim/endcard.py [--still t1,t2]
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import expanded as X
from expanded import V, P2, W, H, ease, grade

LEN = 5.0
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
LOGO = X.LOGO.convert("RGBA").resize((252, 252), Image.LANCZOS)        # official artwork, unchanged, scaled only


def text(img, s, y, size, col, k):
    if k <= 0:
        return
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    d.fontmode = "1"
    f = ImageFont.truetype(FONT, size)
    w = d.textlength(s, font=f)
    x = int((W - w) / 2)
    for dx, dy in ((2, 3), (1, 2), (-1, 1), (1, 0)):
        d.text((x + dx, y + dy), s, font=f, fill=(20, 14, 10, int(255 * k)))
    d.text((x, y), s, font=f, fill=col + (int(255 * k),))
    img.alpha_composite(lay)


def frame(t):
    u = 1.0 + 0.22 * (t / LEN)                                   # the pullback carries on, slowing
    img = X.s15(2.5 + t, u=u).convert("RGB")
    a = np.asarray(img).astype(np.float32)
    a = a * np.array([1.0, 0.82, 0.70]) + np.array([30, 10, 0])   # the same sunset light as shot 15
    dusk = ease(t / 3.5) * 0.45                                   # sinking to blue hour
    a = a * (1 - dusk) + (a * np.array([0.42, 0.46, 0.66])) * dusk
    img = grade(V.to_img(a).convert("RGBA"), sat=0.9, shadow=(30, 24, 22), light=(255, 196, 140), amt=0.14, levels=40).convert("RGBA")
    k = ease((t - 0.5) / 0.9)                                     # logo
    if k > 0:
        lg = LOGO.copy()
        al = np.array(lg)
        al[..., 3] = (al[..., 3] * k).astype(np.uint8)
        sh = Image.new("RGBA", img.size)
        ImageDraw.Draw(sh).rectangle([W / 2 - 126 + 6, 112 + 8 - (1 - k) * 10, W / 2 + 126 + 6, 112 + 252 + 8 - (1 - k) * 10],
                                     fill=(10, 6, 8, int(110 * k)))
        img.alpha_composite(sh)
        img.alpha_composite(Image.fromarray(al), (int(W / 2 - 126), int(112 - (1 - k) * 10)))
    text(img, "LESS SEARCHING. MORE FISHING.", 392, 21, (255, 244, 226), ease((t - 1.4) / 0.6))
    text(img, "@fishwaygear", 428, 19, (255, 200, 120), ease((t - 1.9) / 0.6))
    fade = ease((t - 4.4) / 0.6)                                  # a soft dip at the very end
    if fade > 0:
        img = Image.blend(img, Image.new("RGBA", img.size, (8, 6, 10, 255)), fade * 0.6)
    return img.convert("RGB")


def chord(sr, n):
    sys.path.insert(0, os.path.join(X.ROOT, "reels", "feels"))
    import feels as V1
    out = np.zeros(n, np.float32)
    at = 24.25
    for k, m in enumerate([50, 57, 62, 66, 69, 74]):            # D major, rolled, to close the cue
        V1.place(out, V1.piano(V1.hz(m), 4.2, 0.05 if m > 55 else 0.07), at + k * 0.09)
    V1.place(out, V1.pad([V1.hz(m) for m in (62, 66, 69)], 4.4, 0.016), at)
    return out


if __name__ == "__main__":
    OUT = X.OUT
    if "--still" in sys.argv:
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            P2.finish(frame(T)).save(f"/tmp/x2/end_{T:04.2f}.png")
        sys.exit()
    tail = os.path.join(OUT, "_end.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W * 2}x{H * 2}",
                          "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", tail],
                         stdin=subprocess.PIPE)
    for k in range(int(LEN * 30)):
        p.stdin.write(P2.finish(frame(k / 30)).tobytes())
    p.stdin.close(); p.wait()
    head = os.path.join(OUT, "_head.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EXPANDED_V2_NO_MUSIC.mp4"),
                    "-an", "-c:v", "copy", head], check=True)
    lst = os.path.join(OUT, "_list.txt")
    open(lst, "w").write(f"file '{head}'\nfile '{tail}'\n")
    full = os.path.join(OUT, "_full.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", full], check=True)
    sys.path.insert(0, os.path.join(X.ROOT, "reels", "feels"))
    import feels as V1
    sr = V1.SR
    n = int(sr * (X.DUR + LEN))
    nat = X.sound(n, sr)
    i0 = int(24.0 * sr)                                           # the river and crickets carry on under the card
    nat[i0:] += (V1.river(n - i0, 17, 0.6) * 0.12 + V1.crickets(n - i0, 4, 0.012)) * np.linspace(1, 0, n - i0)
    mus = X.music(n, sr) + chord(sr, n)
    for name, mix, lufs in [("FISHWAY_WHAT_FISHING_FEELS_LIKE_EXPANDED_V2_ENDCARD", nat + mus, -14),
                            ("FISHWAY_WHAT_FISHING_FEELS_LIKE_EXPANDED_V2_ENDCARD_NO_MUSIC", nat, -18)]:
        wav = os.path.join(OUT, f"_{name}.wav")
        V1.write_wav(wav, mix)
        V1.loud_mux(full, wav, os.path.join(OUT, f"{name}.mp4"), lufs)
        os.remove(wav)
    for f in (tail, head, full, lst):
        os.remove(f)
    P2.finish(frame(3.0)).save(os.path.join(OUT, "EXPANDED_V2_ENDCARD_STILL.png"))
    print("done")
