"""FISHWAY LAB EP01 - 'Should we make our own beads?'  (18.0 s, 1080x1920, 30 fps)

Built on the FW-CREW 'First Crew' look (tools/crewlook.py: same grade, same set-in pixel type,
same backlit silhouettes) and the new reusable LAB kit (tools/labkit.py: beads, mould, injector,
colourant bottles, plastisol cup, lamp, bench).

 S1 0.0-3.0   Workshop at dusk: bench under a warm overhead lamp, rod against the wall, the cool
              river through the window. Slow tilt down to the bench, foreground parallax.
              "What if we started making / our own fishing tackle?"
 S2 3.0-6.0   Macro: translucent steelhead beads on the bench (bubblegum, fluoro pink, natural
              orange, cherry red, milky white). Slow lateral move.  "Starting with something simple." / "Steelhead beads."
 S3 6.0-10.0  The process: open two-piece aluminium mould with prototype beads in the cavities,
              a bead tree on its runner, hand injector, colourant bottles, cup of plastisol.
              "Made in-house." / "Developed through trial and error." / "Tested on our local rivers."
              Dissolves through the window light to:
 S4 10.0-15.0 The river at dusk (woodland, no mountains), two angler silhouettes on a gravel bar.
              "But we want your input." / "What makes a good steelhead bead?"
 S5 15.0-18.0 Same river, official logo.  "Help us build it." / @fishwaygear

python3 reels/lab/ep01.py [--preview]
  -> library/lab/ep01/FISHWAY_LAB_EP01_FINAL.mp4 (narration + music + ambience),
     _NO_MUSIC.mp4 (narration + ambience, for Instagram audio), _NO_NARRATION.mp4, _COVER.jpg
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from pixelstudio import CW, CH, UP, SR, CREAM, GOLD, Cam, Shot, frame_from_world, render, finish, LOGO, river_bed, bird, place, note, load_voice
from envlib import birds, sway
from crewlook import grade, text, ease

PREVIEW = "--preview" in sys.argv
OUT = os.path.join(HERE, "..", "..", "library", "lab", "ep01")
os.makedirs(OUT, exist_ok=True)
WARM = dict(sat=0.72, shadow=(20, 14, 22), light=(255, 210, 150), amt=0.30, levels=16)


def lines(img, rows, y, t, starts, size=15, cols=None):
    for i, (s, at) in enumerate(zip(rows, starts)):
        text(img, s, y + i * 19, size, (cols or [CREAM] * len(rows))[i], ease((t - at) / 0.45))


# ================================================================== the owner's art plates
# library/lab/ep01/plates_source/*.png (owner-supplied, 941x1672) are brought onto the 270x480
# game grid ONCE (300x533 game px, a little larger than the frame so the camera can move), with a
# fixed palette per plate. Cameras then move in whole game pixels, so pixel density never changes.
PLATES = os.path.join(OUT, "plates_source")
PW, PH = 300, 533


def plate(name, colours=72):
    im = Image.open(os.path.join(PLATES, name)).convert("RGB").resize((PW, PH), Image.LANCZOS)
    im = im.quantize(colours, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGBA")
    im.save(os.path.join(OUT, "plates_game", name))
    return im


os.makedirs(os.path.join(OUT, "plates_game"), exist_ok=True)
SHOP, BEADS, MAKE, RIVER = (plate(n) for n in ["01_workshop_hook.png", "02_bead_closeup.png", "03_manufacturing.png", "04_river_ending.png"])
LIGHT = dict(sat=0.95, shadow=(20, 14, 24), light=(255, 214, 160), amt=0.14, levels=24)


def view(world, cam, p):
    cx, cy = cam.at(p)
    return frame_from_world(world, Cam(round(cx), round(cy)), 0)


def read_band(img, y0=70, y1=200, k=1.0, strength=0.45):
    """Soft, even darkening behind the type (no panel): fades in/out vertically, full width."""
    a = np.asarray(img).astype(np.float32)
    yy = np.arange(img.height, dtype=np.float32)
    m = np.clip(np.minimum((yy - y0 + 30) / 30, (y1 + 30 - yy) / 30), 0, 1) * strength * k
    a[..., :3] *= (1 - m)[:, None, None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def motes(img, t, cx, top, bot, n=16, seed=2):
    """Dust drifting slowly through the lamp light."""
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(n):
        y = top + (rng.uniform(0, 1) * (bot - top) + t * rng.uniform(2, 5)) % (bot - top)
        spread = (y - top) / (bot - top) * 60 + 8
        x = cx + rng.uniform(-1, 1) * spread + np.sin(t * 0.7 + i) * 2
        d.point((x, y), fill=(255, 232, 180, int(rng.uniform(50, 120))))


def lamp_breathe(img, t, cx, cy, r, amt=0.06):
    """Very slight warm swell of the bulb (filament warmth, not a flicker)."""
    a = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:img.height, 0:img.width].astype(np.float32)
    g = np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / r) ** 2)) * amt * (0.5 + 0.5 * np.sin(t * 1.3))
    a[..., :3] = a[..., :3] * (1 + g[..., None]) + 30 * g[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


# ---- S1 the hook: slow push toward the bench
def s1(t, p):
    img = grade(view(SHOP, Cam(156, 252, 142, 290), p), **LIGHT)
    img = lamp_breathe(img, t, 152 - (156 - 142) * p + 14, 22 - 38 * p + 16, 30)
    motes(img, t, 150, 40, 260)
    img = read_band(img, 84, 156)
    lines(img, ["What if we started making", "our own fishing tackle?"], 112, t, [0.25, 0.25])
    return img


# ---- S2 the beads: slow lateral move across the macro
def s2(t, p):
    img = grade(view(BEADS, Cam(148, 266, 160, 270), p), sat=1.0, shadow=(20, 12, 18), light=(255, 214, 160), amt=0.10, levels=24)
    img = read_band(img, 70, 156, strength=0.55)
    lines(img, ["Starting with", "something simple."], 88, t, [0.2, 0.2])
    text(img, "Steelhead beads.", 130, 18, GOLD, ease((t - 1.1) / 0.45))
    return img


# ---- S3 the process: push in on mould, injector, colourant
def s3(t, p):
    img = grade(view(MAKE, Cam(144, 262, 156, 286), p), **LIGHT)
    img = lamp_breathe(img, t, 110, 30, 28)
    img = read_band(img, 80, 186, strength=0.55)
    lines(img, ["Made in-house.", "Developed through", "trial and error.", "Tested on our local rivers."],
          100, t, [0.2, 1.2, 1.2, 2.2])
    if t > 3.5:                                                          # dissolve to the river
        img = Image.blend(img, s4(0.0, 0.0), ease((t - 3.5) / 0.5))
    return img


# ---- S4 / S5 the river
_ra = np.asarray(RIVER).astype(np.int16)
WATER = (_ra[..., 2] > _ra[..., 0] + 6) & (np.arange(PH)[:, None] > 250) & (np.arange(PW)[None, :] > 120)


def river_frame(T, cam, p):
    """The river plate with life: shimmering water (rows of the water only, nudged sideways)
    and a few birds crossing the sky."""
    a = np.asarray(RIVER).copy()
    src = np.asarray(RIVER)
    for y in range(250, PH):
        row = WATER[y]
        if row.any():
            sh = int(round(np.sin(T * 1.6 + y * 0.45) * (0.6 + (y - 250) / 200)))
            if sh:
                moved = np.roll(src[y], sh, axis=0)
                a[y, row] = moved[row]
    w = Image.fromarray(a)
    birds(w, 1.0 + T * 0.12, 150, 170, n=5, dark=(40, 28, 44))
    return grade(view(w, cam, p), sat=0.95, shadow=(20, 12, 30), light=(255, 196, 140), amt=0.12, levels=24)


def s4(t, p):
    img = read_band(river_frame(10 + t, Cam(150, 262, 150, 280), p), 86, 178, strength=0.5)
    text(img, "But we want your input.", 112, 15, CREAM, ease((t - 0.3) / 0.45))
    text(img, "What makes a good", 140, 17, GOLD, ease((t - 1.4) / 0.45))
    text(img, "steelhead bead?", 160, 17, GOLD, ease((t - 1.4) / 0.45))
    return img


LOGO_RGB = Image.open(LOGO).convert("RGB")
_bg = np.array(LOGO_RGB.getpixel((8, 8)), np.float32)
_la = np.asarray(LOGO_RGB).astype(np.float32)
_alpha = np.clip((np.sqrt(((_la - _bg) ** 2).sum(-1)) - 14) / 26, 0, 1)     # official artwork, background keyed only
LOGO_RGBA = Image.fromarray(np.dstack([_la, _alpha * 255]).astype(np.uint8))
LOGO_RGBA = LOGO_RGBA.crop(LOGO_RGBA.getbbox())
LW = 400
LOGO_S = LOGO_RGBA.resize((LW, int(LOGO_RGBA.height * LW / LOGO_RGBA.width)), Image.LANCZOS)
LOGO_Y = 440                                                             # screen px


def s5(t, p):
    T = 15 + t
    img = river_frame(T, Cam(150, 280, 150, 284), p)
    ov = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(ov)
    for y in range(0, 300):                                              # deepen the sky so the logo sits in it
        d.line([0, y, CW, y], fill=(8, 8, 20, int(150 * (1 - y / 300) ** 1.2 * ease(t / 0.6))))
    img.alpha_composite(ov)
    text(img, "Help us build it.", 84, 17, CREAM, ease((t - 0.2) / 0.45))
    y_handle = (LOGO_Y + LOGO_S.height) // UP + 8
    text(img, "@fishwaygear", y_handle, 15, GOLD, ease((t - 0.9) / 0.45))
    full = finish(img)
    lk = ease((t - 0.5) / 0.6)
    la = np.array(LOGO_S)
    la[..., 3] = (la[..., 3] * lk).astype(np.uint8)
    logo = Image.fromarray(la)
    full.paste(logo, ((CW * UP - LW) // 2, LOGO_Y + int((1 - lk) * 16)), logo)
    return full


SHOTS = [Shot(3.0, s1, "hook"), Shot(3.0, s2, "beads"), Shot(4.0, s3, "process"), Shot(5.0, s4, "input"), Shot(3.0, s5, "end")]
DUR = sum(s.seconds for s in SHOTS)

# ================================================================== audio (original, composed here)
N = int(SR * DUR)


def put(buf, clip, at):
    i = int(at * SR)
    j = min(len(buf), i + len(clip))
    if 0 <= i < len(buf):
        buf[i:j] += clip[: j - i]


def piano(m, vol, length=3.0):
    tt = np.arange(int(SR * length)) / SR
    f = note(m)
    x = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 3)
         + 0.12 * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 5))
    return (x * np.minimum(1, tt / 0.012) * np.exp(-tt * 1.6) * vol).astype(np.float32)


def padc(chord, length, vol):
    tt = np.arange(int(SR * length)) / SR
    env = np.minimum(1, tt / 1.2) * np.minimum(1, (length - tt) / 1.2)
    x = sum(np.sin(2 * np.pi * note(m) * tt + 0.3 * np.sin(2 * np.pi * 0.2 * tt)) + 0.5 * np.sin(2 * np.pi * note(m) * 1.002 * tt)
            for m in chord)
    return (x * env * vol).astype(np.float32)


def score():
    """Warm, curious, optimistic: the First Crew harmony (Fmaj7-Am7-Dm9-Bbmaj7 -> Fmaj9) with a
    music-box style melody in the workshop that opens up into a soft rolled chord at the logo."""
    m = np.zeros(N + SR * 3, np.float32)
    build = lambda a: 0.6 + 0.4 * min(1.0, a / 15)
    for ch, at, ln in [([41, 48, 57, 64], 0, 3.6), ([45, 52, 60, 67], 3.0, 3.6), ([38, 50, 57, 65], 6.0, 4.6),
                       ([46, 53, 62, 69], 10.0, 5.6), ([41, 48, 57, 60, 64], 15.0, 4.5)]:
        put(m, padc(ch, ln, 0.018 * build(at)), at)
    mel = [(0.4, 72), (0.9, 76), (1.4, 79), (2.2, 77), (3.2, 76), (3.7, 72), (4.2, 69), (5.0, 72), (6.3, 74), (6.8, 77),
           (7.3, 81), (8.2, 79), (9.2, 77), (10.6, 74), (11.6, 72), (12.6, 77), (13.6, 76), (14.4, 74)]
    for at, n_ in mel:
        put(m, piano(n_, 0.05 * build(at)), at)
        put(m, piano(n_ + 12, 0.012), at + 0.01)                         # a little sparkle (music-box)
    for i, n_ in enumerate([65, 69, 72, 76, 81]):
        put(m, piano(n_, 0.055, 3.5), 15.2 + i * 0.11)
    from scipy.signal import fftconvolve
    ir_t = np.arange(int(SR * 2.4)) / SR
    ir = np.random.default_rng(3).standard_normal(len(ir_t)) * np.exp(-ir_t * 2.4)
    ir = np.convolve(ir, np.ones(30) / 30, "same").astype(np.float32)
    ir[0] = 6.0
    return (fftconvolve(m, ir)[:N] * 0.35).astype(np.float32)


def ambience():
    """Workshop room tone + lamp hum + bead clicks + one soft metal knock, crossfading at the
    dissolve into the river (water + a few birds)."""
    rng = np.random.default_rng(9)
    tt = np.arange(N) / SR
    room = np.convolve(rng.standard_normal(N), np.ones(120) / 120, "same").astype(np.float32) * 0.05
    room += (np.sin(2 * np.pi * 120 * tt) * 0.0025).astype(np.float32)
    shop = np.clip((10.0 - tt) / 0.8, 0, 1).astype(np.float32)
    amb = room * shop
    for at in [3.35, 3.62, 4.05, 4.4]:                                   # beads set down on wood
        L = int(SR * 0.05)
        c = np.sin(2 * np.pi * rng.uniform(2600, 3800) * np.arange(L) / SR) * np.exp(-np.arange(L) / SR * 90)
        put(amb, (c * 0.05).astype(np.float32), at)
    L = int(SR * 0.4)                                                    # the mould halves touch (soft aluminium knock)
    k = np.arange(L) / SR
    knock = (np.sin(2 * np.pi * 820 * k) + 0.6 * np.sin(2 * np.pi * 1370 * k)) * np.exp(-k * 18)
    put(amb, (knock * 0.04).astype(np.float32), 6.45)
    riv = river_bed(DUR, 0.12)[:N] * np.clip((tt - 9.5) / 1.0, 0, 1).astype(np.float32)
    amb = amb + riv
    for b in [11.0, 12.3, 16.1]:
        place(amb, bird(3100 + 300 * (b % 1), vol=0.025), b)
    return amb


# Narration: Brody's voice (ElevenLabs, voice 0wN5Myv5laLNGlDoK3At), calm take approved by the
# owner 2026-12-02. Cut into its five lines (times from the generation's word timings) and each
# line placed on its scene.
NARR = load_voice(os.path.join(HERE, "..", "..", "library", "voices", "brody_lab_ep01_narration.mp3"))
NARR_LINES = [((0.10, 2.85), 0.30),     # What if we started making our own fishing tackle?
              ((3.30, 6.10), 3.20),     # Starting simple... steelhead beads.
              ((6.30, 11.15), 6.10),    # Made in-house... through trial and error... and tested on our local rivers.
              ((11.40, 15.15), 11.10),  # But we want your input. What makes a good steelhead bead?
              ((15.48, 16.32), 15.60)]  # Help us build it.


def narration():
    v = np.zeros(N, np.float32)
    for (a, b), at in NARR_LINES:
        seg = NARR[int(a * SR):int(b * SR)].astype(np.float32).copy()
        f = int(0.03 * SR)                                               # tiny fades, no clicks at the cuts
        seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        put(v, seg, at)
    return v


def duck(x, voice, depth=0.45):
    """Lower the music under the voice (smooth envelope follower)."""
    env = np.convolve(np.abs(voice), np.ones(int(0.25 * SR)) / (0.25 * SR), "same")
    g = 1 - depth * np.clip(env / (env.max() * 0.25 + 1e-9), 0, 1)
    return x * g.astype(np.float32)


def write_wav(path, x):
    x = np.asarray(x, np.float32)
    x = x / max(1e-6, np.abs(x).max()) * 0.8
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def mux(video, wav, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-af", "loudnorm=I=-16:TP=-2.5:LRA=8,alimiter=limit=0.72:level=disabled",
                    "-shortest", "-movflags", "+faststart", out], check=True)


if __name__ == "__main__":
    amb = ambience()
    mus = score()
    if PREVIEW:
        print(render(SHOTS, os.path.join(OUT, "preview.mp4"), amb, preview=True))
        sys.exit()
    base = os.path.join(OUT, "_video.mp4")
    render(SHOTS, base, amb)
    vo = narration()
    vo = vo / np.abs(vo).max()
    a_ = amb / np.abs(amb).max()
    m_ = mus / np.abs(mus).max()
    full = vo * 0.9 + duck(a_, vo, 0.3) * 0.35 + duck(m_, vo) * 0.6
    no_music = vo * 0.9 + duck(a_, vo, 0.3) * 0.4
    no_voice = a_ * 0.45 + m_ * 0.75
    for name, track in [("FINAL", full), ("NO_MUSIC", no_music), ("NO_NARRATION", no_voice)]:
        wav = os.path.join(OUT, name + ".wav")
        write_wav(wav, track)
        mux(base, wav, os.path.join(OUT, f"FISHWAY_LAB_EP01_{name}.mp4"))
        os.remove(wav)
    os.remove(base)
    finish(s2(2.4, 0.8)).save(os.path.join(OUT, "FISHWAY_LAB_EP01_COVER.jpg"), quality=94)
    print("done", DUR)
