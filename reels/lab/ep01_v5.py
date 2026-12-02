"""FISHWAY LAB EP01 V5 - V4 with Cal asking the closing question out loud.

Only S4 changes: Cal (established voice, understated) says "If you fish soft beads... what would
you improve?" as the same words appear on screen; he uses his talk frames while speaking, Brody
watches him, then they both look out to us and the FISHWAY wordmark appears. Everything else is V4.

python3 reels/lab/ep01_v5.py -> library/lab/ep01_v5/FISHWAY_LAB_EP01_V5_FINAL.mp4 / _NO_MUSIC.mp4 / _COVER.jpg
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep01_v4 as V4                                   # applies the V4 fixes (net, journal) to V3
import ep01_v3 as V3
import ep01_v2 as B
from pixelstudio import CW, UP, Shot, render, finish, load_voice, subtitle

OUT = os.path.join(B.LIB, "lab", "ep01_v5")
os.makedirs(OUT, exist_ok=True)

B.V["question"] = load_voice(os.path.join(B.LIB, "voices", "cal_lab_ep01_question.mp3"))
B.AT["question"] = B.S4 + 1.1
Q_END = B.AT["question"] + len(B.V["question"]) / B.SR - B.S4           # in S4 time


def s4(t, p):
    T = B.S4 + t
    if t < 0.9:                                                          # a nod between them first
        cal, brody = ("cal_nod" if 0.15 < t else "cal_idle"), ("brody_agree" if 0.2 < t else "brody_idle")
    else:
        cal = B.talk("cal", B.V["question"], T - B.AT["question"], "cal_idle")
        brody = "brody_idle"
    look_at_cal = t < Q_END + 0.2                                        # Brody watches Cal ask, then both face us
    img = V3.room(V3.P4, 4, V3.X4, cal, brody, look_at_cal, T, cal_x=100, brody_x=196)
    if T > B.AT["question"] - 0.05:
        subtitle(img, "If you fish soft beads,", 64, 15)
        subtitle(img, "what would you improve?", 86, 15)
    full = finish(img)
    if t > Q_END + 0.4:
        full.paste(B.LOGO_S, ((CW * UP - B.LOGO_W) // 2, 400 * UP), B.LOGO_S)
    return full


SHOTS = [Shot(B.S2, V3.s1, "s1"), Shot(B.S3 - B.S2, V3.s2, "s2"), Shot(B.S4 - B.S3, V3.s3, "s3"),
         Shot(B.DUR - B.S4, s4, "s4")]

if __name__ == "__main__":
    vo, amb, mus = B.dialogue(), B.ambience(), B.music()
    base = os.path.join(OUT, "_video.mp4")
    render(SHOTS, base, amb)
    full = vo / np.abs(vo).max() * 0.85 + amb * 1.0 + B.duck(mus, vo) * 0.35
    clean = vo / np.abs(vo).max() * 0.85 + amb * 1.0
    for name, track in [("FINAL", full), ("NO_MUSIC", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        B.write_wav(wav, track)
        B.mux(base, wav, os.path.join(OUT, f"FISHWAY_LAB_EP01_V5_{name}.mp4"))
        os.remove(wav)
    os.remove(base)
    finish(V3.s1(1.2, 0.3)).save(os.path.join(OUT, "FISHWAY_LAB_EP01_V5_COVER.jpg"), quality=94)
    print("done", B.DUR, "question ends at S4 +", round(Q_END, 2))
