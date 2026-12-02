"""FISHWAY - 'Exactly what you needed' V4. Same as V3, but warmer and a touch brighter:
a sunset aura glowing low behind the far bank (kept below the type), soft distant mountains
behind the woodland, two birds gliding across the sky, and the line landscape graphic
(graphic_v4.py: mountains, sun, trees, river, birds).

python3 graphic_v4.py && python3 exactly_v4.py -> out/..._FINAL_V4 / _NO_MUSIC_V4 / _NO_AUDIO_V4 / _COVER_V4
"""
import os

import numpy as np
from PIL import Image, ImageDraw

import exactly as V1                 # also puts tools/ on the path
import envlib as E
import exactly_v2 as V2
import exactly_v3 as V3

HERE, OUT = V1.HERE, os.path.join(V1.HERE, "out")
FPS, DUR, XF = 30, 8.0, 1.0
DARKEN = 0.88                                   # uniform dimming (V3 was 0.80)
GLOW_X = 150                                    # where the sun went down (game px)

E.TOD["dusk_aura"] = dict(V3.E.TOD["dusk_muted"],
    sky=[(0, (18, 20, 40)), (.30, (34, 34, 64)), (.60, (70, 52, 84)), (.80, (128, 74, 92)),
         (.92, (196, 112, 98)), (1.0, (238, 152, 102))],
    ridge=[(70, 54, 82), (44, 38, 62)], water=(40, 36, 62), mist=34)


class AuraRiver(V3.QuietRiver):
    def _build_back(self):
        p, w, Hz = self.p, self.w, self.horizon
        img = Image.fromarray(E.dither_grad(w, Hz, p["sky"]).clip(0, 255).astype(np.uint8)).convert("RGBA")
        # sunset aura: a wide soft warm glow centred low behind the trees (dithered, pixel look)
        y, x = np.mgrid[0:Hz, 0:w].astype(np.float32)
        g = np.exp(-(((x - GLOW_X) / 120) ** 2) - (((y - Hz) / 40) ** 2))
        a = np.asarray(img, np.float32)
        warm = np.array([255, 176, 112], np.float32)
        a[..., :3] = a[..., :3] * (1 - 0.7 * g[..., None]) + warm * 0.7 * g[..., None]
        a[..., :3] = np.floor(a[..., :3] / 9 + np.tile(E.BAYER, (Hz // 4 + 1, w // 4 + 1))[:Hz, :w][..., None]) * 9
        img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        # distant mountains, hazy (lit by the glow), then the woodland from V3 in front
        for col, base, amp, f, ph in [((96, 66, 92), Hz - 34, 22, 31, 0.4), ((72, 52, 78), Hz - 22, 15, 23, 2.1)]:
            pts = [(0, Hz)] + [(xx, base - amp * abs(np.sin(xx / f + ph)) ** 0.8 - 4 * np.sin(xx / 7 + ph))
                               for xx in range(0, w + 1, 2)] + [(w, Hz)]
            d.polygon(pts, fill=col + (255,))
        woods = V3.QuietRiver._build_back(self)                     # canopy + pines over a clear sky
        sky = np.asarray(Image.fromarray(E.dither_grad(w, Hz, p["sky"]).clip(0, 255).astype(np.uint8)).convert("RGBA"))
        wa = np.asarray(woods).copy()
        is_sky = np.all(wa[..., :3] == sky[..., :3], -1)
        wa[..., 3] = np.where(is_sky, 0, 255)
        img.alpha_composite(Image.fromarray(wa))
        return img


V3.W = AuraRiver(270, "dusk_aura", seed=21, horizon=262, bank_y=452, water="glassy", bank="grass", far="pines")
V3.FG = Image.open(os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V4.png")).convert("RGBA")
V3.DARKEN = DARKEN
_scene3 = V3.scene


def scene(t):
    a = _scene3(t)
    d = ImageDraw.Draw(a)
    for k, (y0, ph, s) in enumerate([(226, 0.0, 1), (234, 0.10, 1)]):   # two birds gliding right -> left, loop in 8 s
        x = 290 - ((t / DUR + ph) % 1.0) * 330
        y = y0 + 2 * np.sin(2 * np.pi * (t / DUR) * 2 + k)
        flap = int(np.sin(2 * np.pi * t / DUR * 10 + k * 2) > 0.3)
        c = (24, 22, 36)
        d.line([x - 4, y - 1 - 2 * flap, x - 1, y + 1, x, y + 1, x + 1, y + 1, x + 4, y - 1 - 2 * flap], fill=c, width=1)
    return a


V3.scene = scene


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    frames = [V3.frame(i / FPS).tobytes() for i in range(int(DUR * FPS))]
    riv = V1.river_loop() * 0.22
    mus = V1.music()
    full = riv + mus / (np.abs(mus).max() + 1e-9) * 0.5
    full = full / np.abs(full).max() * 0.6
    clean = riv / np.abs(riv).max() * 0.35
    for name, track in [("FINAL_V4", full), ("NO_MUSIC_V4", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        V1.write_wav(wav, track)
        V2.encode(os.path.join(OUT, f"FISHWAY_EXACTLY_WHAT_YOU_NEEDED_{name}.mp4"), frames, wav)
        os.remove(wav)
    V2.encode(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_AUDIO_V4.mp4"), frames)
    V3.frame(0).save(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_COVER_V4.jpg"), quality=94)
    print("done")
