"""FISHWAY | The Comeback - MJ version. Same iMessage screen and timing as comeback.py, but the video message is the
owner-supplied Michael Jordan bench photo (mj_bench.jpg) with slow cinematic push-ins and close-up cuts.
Owner chose to use the real photo and accepted the rights risk. The Brody version is kept untouched.

Run: python3 reels/comeback/comeback_mj.py --still 3 6 8 10   or   --render
"""
import math, os, subprocess, sys
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
import numpy as np
from PIL import Image, ImageDraw
import comeback as C

PHOTO = Image.open(os.path.join(D, "mj_bench.jpg")).convert("RGB")
PW, PH = PHOTO.size
AR = C.VW / C.VH
# (start, centre x, centre y, window height from, to) - window = crop of the photo, in photo px
SHOTS = [(2.5, 350, 437, 875, 780),     # wide: head bowed on the bench, slow push
         (5.0, 330, 330, 400, 350),     # close: hands around the cup
         (6.8, 355, 200, 400, 350),     # close: bowed head
         (8.6, 350, 437, 760, 640)]     # wide again, pushing in to the end
ENDS = [s[0] for s in SHOTS[1:]] + [C.DUR]


def video_frame(t):
    t = max(t, 2.5)
    k = max(i for i, s in enumerate(SHOTS) if t >= s[0])
    t0, cx, cy, h0, h1 = SHOTS[k]
    u = (t - t0) / (ENDS[k] - t0)
    h = h0 + (h1 - h0) * (u * 0.85 + 0.15 * C.ease(u))   # near-constant speed, soft settle
    w = h * AR
    x0 = min(max(cx - w / 2, 0), PW - w)
    y0 = min(max(cy - h / 2, 0), PH - h)
    im = PHOTO.resize((C.VW, C.VH), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h))
    a = np.asarray(im).astype(np.float32)                 # gentle cinematic vignette
    yy, xx = np.mgrid[0:C.VH, 0:C.VW]
    v = np.sqrt(((xx - C.VW / 2) / (C.VW * 0.75)) ** 2 + ((yy - C.VH / 2) / (C.VH * 0.75)) ** 2)
    a *= np.clip(1.12 - 0.45 * v, 0.6, 1.0)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def sound():
    n = int(C.SR * C.DUR)
    a = np.zeros(n)
    rng = np.random.default_rng(5)
    tt = np.arange(int(C.SR * 0.25)) / C.SR
    pop = np.sin(2 * np.pi * 880 * tt) * np.exp(-tt * 14) + 0.5 * np.sin(2 * np.pi * 1320 * tt) * np.exp(-tt * 18)
    s = int(C.T_MSG * C.SR); a[s:s + len(pop)] += 0.18 * pop
    sw = np.convolve(rng.standard_normal(int(C.SR * 0.25)), np.ones(30) / 30, "same") * np.exp(-tt * 16)
    s = int(C.T_VID * C.SR); a[s:s + len(sw)] += 0.08 * sw
    return np.stack([a, a], 1)


C.video_frame = video_frame
FR = "/tmp/e2/cbmj_frames"

if __name__ == "__main__":
    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1:]]
        ims = [C.screen(T).resize((540, 960)) for T in ts]
        s = Image.new("RGB", (540 * len(ims), 960))
        for i, im in enumerate(ims):
            s.paste(im, (540 * i, 0))
        s.save("/tmp/e2/cbmj_still.png"); print("ok")
    elif "--render" in sys.argv:
        os.makedirs(FR, exist_ok=True)
        for i in range(C.NF):
            p = os.path.join(FR, f"f{i:04d}.png")
            if not os.path.exists(p):
                C.screen(i / C.FPS).save(p)
        C.write_wav("/tmp/e2/_cbmj.wav", sound())
        base = os.path.join(C.OUT, "FISHWAY_THE_COMEBACK_MJ")
        for fps, name, extra, aud in ((60, base + "_60FPS_NO_MUSIC.mp4", [], True),
                                      (30, base + "_NO_MUSIC.mp4", ["-vf", "select='not(mod(n\\,2))',setpts=N/30/TB"], True),
                                      (30, base + "_NO_AUDIO.mp4", ["-vf", "select='not(mod(n\\,2))',setpts=N/30/TB"], False)):
            ain = ["-i", "/tmp/e2/_cbmj.wav"] if aud else []
            acodec = ["-c:a", "aac", "-b:a", "192k", "-shortest"] if aud else ["-an"]
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "60", "-i", os.path.join(FR, "f%04d.png"), *ain,
                            *extra, "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                            *acodec, name], check=True)
        print("done")
