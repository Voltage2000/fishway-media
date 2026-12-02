"""FISHWAY - 'Exactly what you needed' (8.0 s seamless loop, 1080x1920, 30 fps).

Foreground: the cream field-guide print (graphic.py), fully visible from frame 1, centred.
Background: 16-bit pixel scene on the 270x480 grid (4x nearest): a dusk river; Brody (official
Master Sprite Sheet V2 sprite, unaltered) sitting on the bank in the tall grass, rod resting
beside him, looking out over the water. Only slow water, swaying grass and sunset glints move.
The last second of the background cross-fades into its own first second so the loop is seamless.

python3 exactly.py            -> FINAL (music + river) and NO_MUSIC (river only) + cover
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "dream_rod"))
from pixelstudio import CW, CH, UP, sprite, tint              # noqa: E402
from envlib import RiverWorld, sway                            # noqa: E402
import actlib as AL                                            # noqa: E402
import audio as AU                                             # noqa: E402  (synth helpers from the dream-rod reel)

FPS, DUR, XF = 30, 8.0, 1.0
W = RiverWorld(270, "dusk", seed=33, horizon=150, bank_y=470, water="glassy", bank="grass", far="pines")
CARD = Image.open(os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC.png")).convert("RGBA")
CARD = CARD.resize((860, 1240), Image.LANCZOS)
CARD_XY = (110, 262)
BRODY = sprite("brody_idle")
GRASS = [sprite("env_grass"), sprite("env_bush")]


def shadow_layer():
    sh = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    m = CARD.getchannel("A").point(lambda v: int(v * 0.45))
    blk = Image.new("RGBA", CARD.size, (10, 8, 14, 255))
    blk.putalpha(m)
    sh.alpha_composite(blk, (CARD_XY[0] + 6, CARD_XY[1] + 14))
    return sh.filter(ImageFilter.GaussianBlur(18))


SHADOW = shadow_layer()


def scene(t):
    """One background frame on the 270x480 grid."""
    img = W.render(t).convert("RGBA")
    # Brody sitting in the grass at the water's edge, lower right, looking out over the river
    breathe = 1 if (t % 4.0) > 2.0 else 0
    bx, by = 222, 516 + breathe                                    # feet hidden below the frame / in grass
    W.place(img, BRODY, bx, t, y=by)
    # his rod, resting on the bank beside him (centerpin, long)
    d = ImageDraw.Draw(img, "RGBA")
    pts = AL.rod_points(186, 462, 168, 1, L=170, bend=0.0, butt=10, n=12)
    d.line(pts[:2], fill=AL.CORK, width=2)
    d.line(pts[1:], fill=AL.ROD_DARK, width=1)
    d.ellipse([183, 461, 193, 471], fill=(150, 156, 162, 255), outline=(26, 28, 32, 255))
    # tall bank grass in front of him (he's sitting in it), swaying gently
    for i, (x, y0, k) in enumerate([(176, 492, 0), (206, 498, 0), (238, 494, 1), (262, 500, 0), (150, 500, 0)]):
        s = sway(tint(GRASS[k], (26, 30, 26), 0.55), t, amp=1.2, speed=0.785, phase=i)
        img.alpha_composite(s, (int(x - s.width / 2), int(y0 - s.height)))
    return img


def bg(t):
    a = scene(t)
    if t > DUR - XF:                                               # seamless loop
        k = (t - (DUR - XF)) / XF
        a = Image.blend(a, scene(t - DUR), k)
    return a.resize((CW * UP, CH * UP), Image.NEAREST)


def frame(t):
    f = bg(t).convert("RGBA")
    f.alpha_composite(SHADOW)
    f.alpha_composite(CARD, CARD_XY)
    return f.convert("RGB")


# ------------------------------------------------------------------ audio (original)
def music(d=DUR):
    """Slow, nostalgic piano + pad (66 bpm): Cmaj7 - Am7 - Fmaj7 - G6, soft and warm."""
    SR = AU.SR
    n = int(SR * (d + 3))
    out = np.zeros(n)
    beat = 60 / 66
    m = lambda k: 440 * 2 ** ((k - 69) / 12)
    chords = [[48, 55, 59, 64], [45, 52, 55, 60], [41, 48, 52, 57], [43, 50, 55, 59]]
    span = d / 4
    for ci, ch in enumerate(chords):
        t0 = ci * span
        pad = AU._pad([m(k + 12) for k in ch[1:]], span + 1.2)
        i = int(t0 * SR)
        out[i:i + len(pad)] += pad * 1.2
        for j, k in enumerate([ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 24, ch[3] + 12]):
            tn = t0 + j * span / 6
            nt = AU._note(m(k), 2.4, 0.13 if j else 0.16)
            jj = int(tn * SR)
            out[jj:jj + len(nt)] += nt
    out = AU.reverb(out, 2.6, 0.38, 21)
    loop = out[: int(SR * d)].copy()
    tail = out[int(SR * d):]
    loop[: len(tail)] += tail[: len(loop)]                       # wrap the ringing tail into the start: seamless
    return loop


def river_loop(d=DUR):
    SR = AU.SR
    x = AU.river(d + 1, 5)
    x = AU.lp(x, 2600) * 0.9
    n = int(SR * d)
    f = int(SR * 1.0)
    out = x[:n].copy()
    out[:f] = out[:f] * np.linspace(0, 1, f) + x[n:n + f] * np.linspace(1, 0, f)   # crossfade wrap
    return out


def write_wav(path, x):
    st = np.stack([x, x], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(AU.SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())


def render(out, track):
    wav = out + ".wav"
    write_wav(wav, track)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                          out], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        p.stdin.write(FRAMES[i])
    p.stdin.close()
    p.wait()
    os.remove(wav)


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    FRAMES = [frame(i / FPS).tobytes() for i in range(int(DUR * FPS))]
    riv = river_loop() * 0.22
    mus = music()
    full = riv + mus / (np.abs(mus).max() + 1e-9) * 0.5
    full = full / np.abs(full).max() * 0.6
    clean = riv / np.abs(riv).max() * 0.35
    render(os.path.join(HERE, "out", "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_FINAL.mp4"), full)
    render(os.path.join(HERE, "out", "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_MUSIC.mp4"), clean)
    frame(0).save(os.path.join(HERE, "out", "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_COVER.jpg"), quality=94)
    os.makedirs(os.path.join(HERE, "stems"), exist_ok=True)
    write_wav(os.path.join(HERE, "stems", "music_loop.wav"), mus / np.abs(mus).max() * 0.7)
    write_wav(os.path.join(HERE, "stems", "river_loop.wav"), riv / np.abs(riv).max() * 0.7)
    print("done")
