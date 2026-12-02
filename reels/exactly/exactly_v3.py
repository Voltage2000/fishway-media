"""FISHWAY - 'Exactly what you needed' V3. 8.0 s seamless loop, 1080x1920, 30 fps. No characters.

Background (270x480 pixel grid, 4x nearest): a muted Southern Ontario river at dusk - deep blue
sky with a low, dusty-rose afterglow, no sun disc and no bright clouds behind the type, rolling
hardwood canopy and pines (no mountains), a glassy river with slow ripples and current streaks,
drifting mist, swaying bank grass and a few dim fireflies. The whole frame is then darkened
uniformly so the cream type reads at a glance.
Foreground: graphic_v3.py (transparent PNG).

python3 graphic_v3.py && python3 exactly_v3.py
  -> out/FISHWAY_EXACTLY_WHAT_YOU_NEEDED_FINAL_V3.mp4     (music + river ambience)
     out/FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_MUSIC_V3.mp4  (river ambience only)
     out/FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_AUDIO_V3.mp4  (no audio track)
     out/FISHWAY_EXACTLY_WHAT_YOU_NEEDED_COVER_V3.jpg
"""
import os

import numpy as np
from PIL import Image, ImageDraw

import exactly as V1                 # music, river ambience, grass tufts (unchanged)
import exactly_v2 as V2              # encoder (loudness-mastered)
import envlib as E

HERE = V1.HERE
OUT = os.path.join(HERE, "out")
FPS, DUR, XF = 30, 8.0, 1.0
DARKEN = 0.80                        # uniform: every pixel x this (1 = untouched)

E.TOD["dusk_muted"] = dict(
    expose=0.70,
    sky=[(0, (14, 16, 30)), (.30, (24, 28, 48)), (.62, (44, 42, 64)), (.86, (70, 56, 74)), (1.0, (92, 68, 78))],
    sun=(135, 250, 0, (220, 170, 130)),          # radius 0: no sun disc (and no bright glints)
    ridge=[(44, 42, 62), (30, 30, 46)],
    pine=[(30, 32, 44), (18, 20, 30)], rim=(170, 120, 110), water=(26, 30, 48),
    bank=(30, 28, 32), light=(150, 110, 110), light_amt=.12, rays=False, mist=26)


class QuietRiver(E.RiverWorld):
    def _build_bank(self):
        """Same bank, without the default rock sprites (they read as bright blobs at the bottom)."""
        orig = E.tint
        E.tint = lambda s, *a: Image.new("RGBA", s.size)
        try:
            return super()._build_bank()
        finally:
            E.tint = orig

    def _build_back(self):
        p, w, H = self.p, self.w, self.horizon
        img = Image.fromarray(E.dither_grad(w, H, p["sky"]).clip(0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        # rolling hardwood canopy: overlapping rounded crowns, low and soft (no ridgeline)
        for col, base, rmin, rmax, step in [(p["ridge"][0], H - 14, 9, 15, 10), (p["ridge"][1], H - 6, 7, 12, 8)]:
            x = -8
            while x < w + 8:
                r = int(self.rng.integers(rmin, rmax))
                d.ellipse([x - r, base - r, x + r, base + r], fill=col + (255,))
                x += int(self.rng.integers(step - 3, step + 4))
            d.rectangle([0, base, w, H], fill=col + (255,))
        # pines in front: sparse tall white pines over a denser low row
        for row, (dark, h0, gap) in enumerate([(p["pine"][0], 30, (14, 34)), (p["pine"][1], 20, (5, 11))]):
            x = -6
            while x < w + 6:
                h = int(h0 + self.rng.integers(-5, 8))
                tr = E.conifer(h, dark, tuple(min(255, v + 10) for v in dark), True)
                img.alpha_composite(tr, (int(x), H - h - 1 + row * 2))
                x += int(self.rng.integers(*gap))
        return img


W = QuietRiver(270, "dusk_muted", seed=21, horizon=262, bank_y=452, water="glassy", bank="grass", far="pines")

def _muted_grass(k):
    """Bank grass for this palette: near-silhouette blue-green, faint dusk tips."""
    g = np.array(E.tint(V1.GRASS[k], (22, 24, 34), 0.86)).astype(np.float32)
    al = g[..., 3] > 0
    top = al & ~np.roll(al, 1, axis=0)
    g[top, :3] = g[top, :3] * 0.6 + np.array([110, 84, 90]) * 0.4
    return Image.fromarray(g.clip(0, 255).astype(np.uint8))


for _k in (0, 1):
    V1.GR[(_k, 0.62)] = _muted_grass(_k)

FG = Image.open(os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V3.png")).convert("RGBA")
FLIES = [(int(x), int(y), k) for x, y, k in zip(np.linspace(18, 252, 9) + np.array([6, -4, 9, -7, 3, -9, 5, -3, 8]),
                                                   [430, 412, 438, 420, 444, 416, 434, 424, 440], range(9))]


def scene(t):
    a = W.render(t)
    for i, x in enumerate(range(-6, 280, 15)):                      # bank grass, gentle sway (8 s period)
        V1.tuft(a, x, 470 + (i % 3) * 4, t, i % 2, i * 0.7, dark=0.62)
    d = ImageDraw.Draw(a, "RGBA")
    for x, y, k in FLIES:                                           # fireflies: slow blink, loops in 8 s
        v = max(0.0, np.sin(2 * np.pi * (t / DUR * (1 + k % 2)) + k * 1.9))
        if v > 0.25:
            d.point((x, y + int(2 * np.sin(2 * np.pi * t / DUR + k))), fill=(214, 206, 140, int(200 * v)))
    return a.convert("RGB")


def bg(t):
    a = scene(t)
    if t > DUR - XF:                                                # seamless loop
        a = Image.blend(a, scene(t - DUR), (t - (DUR - XF)) / XF)
    return a.resize((V1.CW * V1.UP, V1.CH * V1.UP), Image.NEAREST)


def frame(t):
    b = (np.asarray(bg(t), np.float32) * DARKEN).astype(np.uint8)
    f = Image.fromarray(b).convert("RGBA")
    f.alpha_composite(FG)
    return f.convert("RGB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    frames = [frame(i / FPS).tobytes() for i in range(int(DUR * FPS))]
    riv = V1.river_loop() * 0.22
    mus = V1.music()
    full = riv + mus / (np.abs(mus).max() + 1e-9) * 0.5
    full = full / np.abs(full).max() * 0.6
    clean = riv / np.abs(riv).max() * 0.35
    for name, track in [("FINAL_V3", full), ("NO_MUSIC_V3", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        V1.write_wav(wav, track)
        V2.encode(os.path.join(OUT, f"FISHWAY_EXACTLY_WHAT_YOU_NEEDED_{name}.mp4"), frames, wav)
        os.remove(wav)
    V2.encode(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_AUDIO_V3.mp4"), frames)
    frame(0).save(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_COVER_V3.jpg"), quality=94)
    print("done")
