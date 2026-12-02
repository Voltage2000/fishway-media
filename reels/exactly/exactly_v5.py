"""FISHWAY - 'Exactly what you needed' V5: the V4 reel with the coloured graphic (graphic_v5.py).
Scene, sunset aura, birds, music and ambience are V4's, unchanged.

python3 graphic_v5.py && python3 exactly_v5.py -> out/..._FINAL_V5 / _NO_MUSIC_V5 / _NO_AUDIO_V5 / _COVER_V5
"""
import os

import numpy as np
from PIL import Image

import exactly_v4 as V4               # sets up the V4 scene on the V3 module
import exactly_v3 as V3
import exactly_v2 as V2
import exactly as V1

V3.FG = Image.open(os.path.join(V1.HERE, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC_V5.png")).convert("RGBA")

if __name__ == "__main__":
    OUT = V4.OUT
    frames = [V3.frame(i / V4.FPS).tobytes() for i in range(int(V4.DUR * V4.FPS))]
    riv = V1.river_loop() * 0.22
    mus = V1.music()
    full = riv + mus / (np.abs(mus).max() + 1e-9) * 0.5
    full = full / np.abs(full).max() * 0.6
    clean = riv / np.abs(riv).max() * 0.35
    for name, track in [("FINAL_V5", full), ("NO_MUSIC_V5", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        V1.write_wav(wav, track)
        V2.encode(os.path.join(OUT, f"FISHWAY_EXACTLY_WHAT_YOU_NEEDED_{name}.mp4"), frames, wav)
        os.remove(wav)
    V2.encode(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_AUDIO_V5.mp4"), frames)
    V3.frame(0).save(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_COVER_V5.jpg"), quality=94)
    print("done")
