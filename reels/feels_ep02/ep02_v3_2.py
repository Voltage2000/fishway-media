"""FISHWAY EP02 V3.2 - shots 25% longer (each runs on naturally past its V3 length, no slow motion), the EP03 teaser
and logo end card removed, and the drone-out over the Humber as the 5 s end card with logo, NEXT title, CTA,
slogan and handle. Reuses V3's rendered frames; renders only the extensions and the branded drone shot.
V3 (37 s) and V3.1 (42 s) are untouched.

python3 reels/feels_ep02/ep02_v3_2.py --worker   (render missing frames)
python3 reels/feels_ep02/ep02_v3_2.py --encode
"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv_saved = list(sys.argv); sys.argv = sys.argv[:1]
import ep02_v3 as V3
import drone_v3 as DR
sys.argv = sys.argv_saved
from ep02_v3 import EV, P2, W, H, pace, grade, Hm
DR.LEN = 6.5                                                          # slower climb, then the move settles and the card holds

FPS, STRETCH, END = 30, 1.25, 8.0
V3FR, EXT, DRF = "/tmp/e2/v3frames", "/tmp/e2/v32ext", "/tmp/e2/v32drone8"
OUT = V3.OUT
SHOTS = V3.SHOTS[:10]                                                # arrival .. sunset (teaser dropped)


def plan():
    """[(source path, render job or None)] for every output frame, in order."""
    seq = []
    for i, (a, b) in enumerate(SHOTS):
        n_old, n_new = int(round((b - a) * FPS)), int(round((b - a) * STRETCH * FPS))
        for j in range(n_new):
            if j < n_old:
                seq.append((os.path.join(V3FR, f"f{int(round(a * FPS)) + j:04d}.png"), None))
            else:
                seq.append((os.path.join(EXT, f"s{i:02d}_{j:04d}.png"), ("shot", i, j / FPS)))
    for k in range(int(END * FPS)):
        seq.append((os.path.join(DRF, f"d{k:04d}.png"), ("drone", k / FPS)))
    return seq


def shot_frame(i, t):
    img = V3.DRAW[i](t)
    if V3.TODS[i] == "sunset":
        a = np.asarray(img.convert("RGB")).astype(np.float32)
        img = Hm.V.to_img(a * np.array([1.0, 0.9, 0.82]) + np.array([18, 4, 0])).convert("RGBA")
    light = (255, 196, 140) if V3.TODS[i] == "sunset" else (255, 222, 170)
    img = grade(img, sat=0.9, shadow=(30, 24, 22), light=light, amt=0.14, levels=40).convert("RGB")
    if i in V3.TEXT:
        img = V3.TEXT[i](img, t)
    if i == 0 and t < 3.95:
        img = EV.tx_open(img, t)
    return img.convert("RGB")


def drone_frame(t):
    img = DR.frame(t).convert("RGBA")
    k = pace(t, 2.0, 2.8)                                             # official logo (unchanged artwork, scaled only)
    if k > 0:
        y0 = int(96 - (1 - k) * 10)
        sh = Image.new("RGBA", img.size)
        ImageDraw.Draw(sh).rectangle([W / 2 - 110 + 6, y0 + 8, W / 2 + 110 + 6, y0 + 220 + 8], fill=(10, 6, 8, int(110 * k)))
        img.alpha_composite(sh)
        lg = np.array(V3.LOGO)
        lg[..., 3] = (lg[..., 3] * k).astype(np.uint8)
        img.alpha_composite(Image.fromarray(lg), (int(W / 2 - 110), y0))
    img = EV.TT.next_card(img, pace(t, 2.7, 3.0), pace(t, 3.1, 3.4), y=342).convert("RGBA")
    img = V3._text(img, V3.SLOGAN, 470, 21, (255, 244, 226), pace(t, 3.5, 4.0))
    img = V3._text(img, V3.HANDLE, 506, 19, (255, 200, 120), pace(t, 3.8, 4.3))
    fade = pace(t, END - 0.7, END)
    if fade > 0:
        img = Image.blend(img.convert("RGBA"), Image.new("RGBA", img.size, (8, 6, 10, 255)), fade * 0.6)
    return img.convert("RGB")


def sound(sr):
    """Each shot keeps its V3 audio; its extension is filled with matching room tone; the drone gets the closing chord."""
    sys.path.insert(0, os.path.join(V3.ROOT, "reels", "feels"))
    import feels as F1
    full = V3.sound(int(37.0 * sr), sr)
    parts = []
    for i, (a, b) in enumerate(SHOTS):
        seg = full[int(a * sr):int(b * sr)].copy()
        ext = int((b - a) * (STRETCH - 1) * sr)
        tone = (F1.river(ext, 960 + i, 0.3) * 0.6 + F1.wind(ext, 970 + i, 0.25) * 0.4)[:ext].astype(np.float32)
        ref = seg[-int(0.5 * sr):]
        tone *= (np.sqrt((ref ** 2).mean()) + 1e-6) / (np.sqrt((tone ** 2).mean()) + 1e-6) * 0.8
        x = int(0.15 * sr)                                            # short crossfade into the room tone
        ramp = np.linspace(0, 1, x).astype(np.float32)
        seg[-x:] = seg[-x:] * (1 - ramp) + tone[:x] * ramp
        parts += [seg, tone[x:]] if ext > x else [seg]
    n = int(END * sr)
    tail = (F1.river(n, 991, 0.25) * 0.04 + F1.wind(n, 992, 0.3) * 0.05 + F1.crickets(n, 993, 0.4) * 0.025)[:n].astype(np.float32)
    tail *= np.linspace(1, 0.15, n).astype(np.float32)
    at = 2.0
    for k, m in enumerate([50, 57, 62, 66, 69, 74]):
        F1.place(tail, F1.piano(F1.hz(m), 5.0, 0.05 if m > 55 else 0.07), at + k * 0.09)
    F1.place(tail, F1.pad([F1.hz(m) for m in (62, 66, 69)], 5.5, 0.016), at)
    return np.concatenate(parts + [tail])


if __name__ == "__main__":
    os.makedirs(EXT, exist_ok=True); os.makedirs(DRF, exist_ok=True)
    seq = plan()
    if "--worker" in sys.argv:
        for path, job in seq:
            if job is None or os.path.exists(path):
                continue
            img = shot_frame(job[1], job[2]) if job[0] == "shot" else drone_frame(job[1])
            P2.finish(img).save(path + ".tmp.png"); os.replace(path + ".tmp.png", path)
        print("rendered"); sys.exit()
    if "--encode" in sys.argv:
        D = "/tmp/e2/v32"; os.makedirs(D, exist_ok=True)
        for k, (path, _) in enumerate(seq):
            dst = os.path.join(D, f"f{k:04d}.png")
            if os.path.lexists(dst): os.remove(dst)
            os.symlink(path, dst)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(D, "f%04d.png"),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "/tmp/e2/_v32.mp4"], check=True)
        sys.path.insert(0, os.path.join(V3.ROOT, "reels", "feels")); import feels as F1
        F1.write_wav("/tmp/e2/_a32.wav", sound(F1.SR))
        F1.loud_mux("/tmp/e2/_v32.mp4", "/tmp/e2/_a32.wav", os.path.join(OUT, "FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V3_2.mp4"), -16)
        print("frames", len(seq), "seconds", len(seq) / FPS)
