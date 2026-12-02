"""FISHWAY - 'Exactly what you needed' V2 (final revision). 8.0 s seamless loop, 1080x1920, 30 fps.

Same scene, music and ambience as v1 (imported from exactly.py, unchanged): dusk river, Cal and
Brody on the bank. The cream card is gone: the V2 transparent graphic (graphic_v2.py) is laid
straight onto the scenery. Behind it the scene is darkened very gently with a soft, feathered
mask that follows the type and drawings (no panel, no box, no text shadow).

python3 graphic_v2.py && python3 exactly_v2.py
  -> out/FISHWAY_EXACTLY_WHAT_YOU_NEEDED_FINAL_V2.mp4     (music + river)
     out/FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_MUSIC_V2.mp4  (river ambience only)
     out/FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_AUDIO_V2.mp4  (no audio track)
     out/FISHWAY_EXACTLY_WHAT_YOU_NEEDED_COVER_V2.jpg
"""
import os
import subprocess

import numpy as np
from PIL import Image, ImageFilter

import exactly as V1                      # scene, loop, music, river: reused as-is

HERE = V1.HERE
OUT = os.path.join(HERE, "out")
FPS, DUR = V1.FPS, V1.DUR
GRAPHIC = Image.open(os.path.join(HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V2.png")).convert("RGBA")
DARKEN = 0.34                              # strongest dimming, right behind the lines (0 = none)


def darken_mask():
    """Feathered mask: the graphic's own alpha, spread wide and blurred, plus a very soft glow
    over the upper sky. Fades to zero well before Cal and Brody (y > 1480)."""
    a = GRAPHIC.getchannel("A").point(lambda v: 255 if v > 8 else 0)
    near = np.asarray(a.filter(ImageFilter.MaxFilter(41)).filter(ImageFilter.GaussianBlur(70)), np.float32) / 255
    y = np.arange(1920, dtype=np.float32)[:, None]
    x = np.arange(1080, dtype=np.float32)[None, :]
    wide = np.exp(-(((y - 820) / 560) ** 2) - ((x - 540) / 700) ** 2)
    m = np.clip(near * 1.4, 0, 1) * 0.65 + wide * 0.35
    m *= np.clip((1500 - y) / 140, 0, 1)                       # never over the characters
    return (1 - DARKEN * m)[..., None]


MUL = darken_mask()


def frame(t):
    b = np.asarray(V1.bg(t), np.float32) * MUL
    f = Image.fromarray(b.clip(0, 255).astype(np.uint8)).convert("RGBA")
    f.alpha_composite(GRAPHIC)
    return f.convert("RGB")


def encode(path, frames, wav=None):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
           "-r", str(FPS), "-i", "-"]
    if wav:
        cmd += ["-i", wav, "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-af", "loudnorm=I=-16:TP=-2.5:LRA=8,alimiter=limit=0.72:level=disabled", "-ar", "48000"]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-tune", "animation",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in frames:
        p.stdin.write(fr)
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    frames = [frame(i / FPS).tobytes() for i in range(int(DUR * FPS))]
    riv = V1.river_loop() * 0.22
    mus = V1.music()
    full = riv + mus / (np.abs(mus).max() + 1e-9) * 0.5
    full = full / np.abs(full).max() * 0.6
    clean = riv / np.abs(riv).max() * 0.35
    for name, track in [("FINAL_V2", full), ("NO_MUSIC_V2", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        V1.write_wav(wav, track)
        encode(os.path.join(OUT, f"FISHWAY_EXACTLY_WHAT_YOU_NEEDED_{name}.mp4"), frames, wav)
        os.remove(wav)
    encode(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_AUDIO_V2.mp4"), frames)
    frame(0).save(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_COVER_V2.jpg"), quality=94)
    print("done")
