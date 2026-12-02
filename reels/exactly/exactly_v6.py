"""FISHWAY - 'Exactly what you needed' V6: the V5 reel at 20 s (seamless loop).
Everything is V5; only the length changes. Music = the same 4-chord phrase played twice
(two seamless 10 s loops back to back); river ambience is a seamless 20 s loop.

python3 graphic_v5.py && python3 exactly_v6.py -> out/..._FINAL_V6 / _NO_MUSIC_V6 / _NO_AUDIO_V6 / _COVER_V6
"""
import os
import subprocess

import numpy as np

import exactly_v5  # noqa: F401  (sets the V5 graphic)
import exactly_v4 as V4
import exactly_v3 as V3
import exactly_v2 as V2
import exactly as V1

DUR = 20.0
V3.DUR = V4.DUR = DUR                 # loop crossfade, fireflies and birds all follow the new length
FPS, OUT = V4.FPS, V4.OUT


def mux(video, wav, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-af", "loudnorm=I=-16:TP=-2.5:LRA=8,alimiter=limit=0.72:level=disabled",
                    "-shortest", "-movflags", "+faststart", out], check=True)


if __name__ == "__main__":
    silent = os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_NO_AUDIO_V6.mp4")
    V2.encode(silent, (V3.frame(i / FPS).tobytes() for i in range(int(DUR * FPS))))   # streamed, frame by frame
    riv = V1.river_loop(DUR) * 0.22
    mus = np.tile(V1.music(10.0), 2)
    full = riv + mus / (np.abs(mus).max() + 1e-9) * 0.5
    full = full / np.abs(full).max() * 0.6
    clean = riv / np.abs(riv).max() * 0.35
    for name, track in [("FINAL_V6", full), ("NO_MUSIC_V6", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        V1.write_wav(wav, track)
        mux(silent, wav, os.path.join(OUT, f"FISHWAY_EXACTLY_WHAT_YOU_NEEDED_{name}.mp4"))
        os.remove(wav)
    V3.frame(0).save(os.path.join(OUT, "FISHWAY_EXACTLY_WHAT_YOU_NEEDED_COVER_V6.jpg"), quality=94)
    print("done")
