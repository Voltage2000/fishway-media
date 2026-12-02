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
W = RiverWorld(270, "dusk", seed=33, horizon=150, bank_y=448, water="glassy", bank="grass", far="pines")
CARD = Image.open(os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC.png")).convert("RGBA")
CARD = CARD.resize((860, 1240), Image.LANCZOS)
CARD_XY = (110, 240)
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


CAL = sprite("cal_idle")
SHADE = np.array([40, 30, 58], np.float32)          # the scene's shadow colour at dusk (purple)
SUN_RIM = np.array([255, 170, 96], np.float32)      # low warm sun


def dusk_grade(spr, rim_left):
    """Light a sheet sprite the way the scene is lit, without changing the art:
    exposure down, colours pulled toward the dusk palette (shadows to purple, slightly desaturated),
    a warm rim on the edge facing the sun, and the lower body sinking into shadow."""
    a = np.array(spr).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3] > 0
    lum = rgb.mean(-1, keepdims=True)
    rgb = rgb * 0.80 + lum * 0.20                                       # a little desaturation
    rgb = rgb * 0.62 + SHADE * 0.38 * (1 - lum / 255.0)                 # shadows go purple, highlights keep colour
    rgb = rgb * np.array([1.04, 0.92, 0.86])                            # warm low light
    h = a.shape[0]
    fade = np.clip((np.arange(h) - h * 0.55) / (h * 0.45), 0, 1)[:, None, None]
    rgb = rgb * (1 - 0.45 * fade) + SHADE * 0.45 * fade                # lower body falls into the grass shadow
    edge = al & ~np.roll(al, 1 if rim_left else -1, axis=1)             # silhouette edge facing the sun
    edge2 = al & ~np.roll(al, 2 if rim_left else -2, axis=1) & ~edge
    top = np.arange(h)[:, None] < h * 0.6
    rgb[edge & top] = rgb[edge & top] * 0.35 + SUN_RIM * 0.65
    rgb[edge2 & top] = rgb[edge2 & top] * 0.7 + SUN_RIM * 0.3
    a[..., :3] = rgb.clip(0, 255)
    return Image.fromarray(a.astype(np.uint8))


CAL_G = dusk_grade(CAL, rim_left=False)                                  # sun to Cal's right
BRODY_G = dusk_grade(BRODY.transpose(Image.FLIP_LEFT_RIGHT), rim_left=True)   # Brody faces left, sun to his left


def _grass(k, dark):
    """Sheet grass lit by the low sun: dark purple-green body, warm tips."""
    g = np.array(tint(GRASS[k], (34, 26, 42), dark)).astype(np.float32)
    al = g[..., 3] > 0
    top = al & ~np.roll(al, 1, axis=0)
    g[top, :3] = g[top, :3] * 0.4 + SUN_RIM * 0.6 * 0.7
    return Image.fromarray(g.clip(0, 255).astype(np.uint8))


GR = {(k, d): _grass(k, d) for k in (0, 1) for d in (0.62, 0.8)}


def tuft(img, x, y0, t, k, ph, dark=0.8):
    s = sway(GR[(k, dark)], t, amp=1.2, speed=0.785, phase=ph)
    img.alpha_composite(s, (int(x - s.width / 2), int(y0 - s.height)))


def scene(t):
    """One background frame on the 270x480 grid."""
    img = W.render(t).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # grass behind them (depth), slightly lighter with the haze
    for i, (x, y0) in enumerate([(30, 456), (110, 452), (170, 456), (250, 452)]):
        tuft(img, x, y0, t, 0, i + 3, dark=0.62)
    # soft contact shadow where they sit
    for cx in (64, 212):
        d.ellipse([cx - 40, 474, cx + 40, 492], fill=(20, 14, 30, 110))
    breathe_b = 1 if (t % 4.0) > 2.0 else 0
    breathe_c = 1 if ((t + 1.3) % 4.0) > 2.0 else 0
    # Cal on the left, Brody on the right, both turned toward the sunset over the river
    img.alpha_composite(CAL_G, (64 - CAL_G.width // 2, 522 + breathe_c - CAL_G.height))
    img.alpha_composite(BRODY_G, (212 - BRODY_G.width // 2, 518 + breathe_b - BRODY_G.height))
    # their rods, resting on the bank between them
    for (x0, y0, ang) in ((120, 468, 12), (150, 472, 168)):
        pts = AL.rod_points(x0, y0, ang, 1, L=130, bend=0.0, butt=10, n=12)
        d.line(pts[:2], fill=(140, 108, 80, 255), width=2)
        d.line(pts[1:], fill=(26, 22, 30, 255), width=1)
        d.ellipse([x0 - 4, y0 - 2, x0 + 4, y0 + 6], fill=(96, 92, 104, 255), outline=(20, 18, 24, 255))
    # tall grass in front: they're sitting in it
    for i, (x, y0, k) in enumerate([(20, 496, 0), (46, 500, 1), (86, 498, 0), (128, 500, 0),
                                    (176, 494, 0), (206, 498, 1), (240, 494, 0), (264, 500, 0)]):
        tuft(img, x, y0, t, k, i)
    # warm haze over the whole bank so everything shares the same air
    a = np.array(img).astype(np.float32)
    yy = np.arange(CH)[:, None, None]
    haze = np.clip((yy - 380) / 100, 0, 1) * 0.10
    a[..., :3] = a[..., :3] * (1 - haze) + np.array([120, 70, 90]) * haze
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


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
