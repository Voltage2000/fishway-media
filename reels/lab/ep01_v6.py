"""FISHWAY LAB EP01 V6 - V5 with a more explicit community ending. Only S4 changes (and the reel
runs longer to give it room); everything before 12.2 s is V5 exactly.

 S4 12.2-24.0  same angle, same sprites.
   a nod between them
   Cal:   "Actually... let's ask the fishing community."
   Brody turns to us: "What would you want from a soft bead?"
   closing text, held to read:  STEELHEAD ANGLERS, / WE NEED YOUR INPUT. /
                                Colours? Sizes? Softness? / Tell us in the comments.
   + FISHWAY wordmark

python3 reels/lab/ep01_v6.py -> library/lab/ep01_v6/FISHWAY_LAB_EP01_V6_FINAL.mp4 / _NO_MUSIC.mp4 / _COVER.jpg
"""
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep01_v4  # noqa: F401  (net fix + corrected journal)
import ep01_v3 as V3
import ep01_v2 as B
from PIL import ImageDraw

from pixelstudio import CW, UP, SR, CREAM, GOLD, Shot, render, finish, load_voice, subtitle, font


def plate_text(canvas, text, y, size, colour):
    """pixelstudio.subtitle (same plate, same font), with a choice of text colour."""
    d = ImageDraw.Draw(canvas, "RGBA")
    f = font(size)
    while d.textlength(text, font=f) > CW - 24 and size > 11:
        size -= 1
        f = font(size)
    w = d.textlength(text, font=f)
    x = (CW - w) / 2
    d.rectangle([x - 6, y - 4, x + w + 6, y + size + 5], fill=(8, 12, 18, 190))
    d.text((x, y), text, font=f, fill=colour)

OUT = os.path.join(B.LIB, "lab", "ep01_v6")
os.makedirs(OUT, exist_ok=True)


def raw(path, a, b):
    """Decode an mp3 and cut [a, b) seconds (exact times from the generation's word timings)."""
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.float32)[int(a * SR): int(b * SR)].copy()
    n = int(0.03 * SR)
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x


# the take read its stage directions aloud before the line: keep only "Actually... let's ask the fishing community."
cal_line = raw(os.path.join(B.LIB, "voices", "cal_lab_ep01_community.mp3"), 3.30, 5.98)
_rms = lambda v: np.sqrt(np.mean(v[np.abs(v) > 0.01] ** 2))
ref = np.abs(B.V["beads"]).max()
for _ in range(3):                                                         # match Cal's other lines; soft-limit the peaks
    cal_line = (np.tanh(cal_line * (_rms(B.V["beads"]) / _rms(cal_line)) / ref) * ref).astype(np.float32)
B.V["community"] = cal_line
B.V["softbead"] = load_voice(os.path.join(B.LIB, "voices", "brody_lab_ep01_soft_bead.mp3"))
S4 = B.S4
B.AT["community"] = S4 + 1.0
B.AT["softbead"] = B.AT["community"] + len(cal_line) / SR + 0.45            # a natural beat before Brody answers
B.AT.pop("question", None)
TEXT_AT = B.AT["softbead"] + len(B.V["softbead"]) / SR + 0.5 - S4           # S4 time the closing text appears
HOLD = 4.7                                                                  # reading time for the closing text
DUR = S4 + TEXT_AT + HOLD
B.DUR, B.N = DUR, int(SR * DUR)                                             # music / ambience / dialogue follow the new length


def s4(t, p):
    T = S4 + t
    cal, brody, brody_left = "cal_idle", "brody_idle", True
    if t < 0.9:                                                             # the nod, as in V5
        cal = "cal_nod" if 0.15 < t else "cal_idle"
        brody = "brody_agree" if 0.2 < t else "brody_idle"
    elif T < B.AT["softbead"] - 0.25:
        cal = B.talk("cal", B.V["community"], T - B.AT["community"], "cal_idle")
    else:
        brody = B.talk("brody", B.V["softbead"], T - B.AT["softbead"], "brody_idle")
        brody_left = False                                                  # Brody turns to ask us
    img = V3.room(V3.P4, 4, V3.X4, cal, brody, brody_left, T, cal_x=100, brody_x=196)
    if B.AT["community"] - 0.05 < T < B.AT["softbead"] - 0.25:
        subtitle(img, "Actually, let's ask", 64, 15)
        subtitle(img, "the fishing community.", 86, 15)
    elif B.AT["softbead"] - 0.05 < T < S4 + TEXT_AT:
        subtitle(img, "What would you want", 64, 15)
        subtitle(img, "from a soft bead?", 86, 15)
    elif t >= TEXT_AT:
        plate_text(img, "STEELHEAD ANGLERS,", 52, 16, GOLD)
        plate_text(img, "WE NEED YOUR INPUT.", 75, 16, GOLD)
        plate_text(img, "Colours? Sizes? Softness?", 106, 14, CREAM)
        plate_text(img, "Tell us in the comments.", 127, 14, CREAM)
    full = finish(img)
    if t >= TEXT_AT + 0.4:
        full.paste(B.LOGO_S, ((CW * UP - B.LOGO_W) // 2, 400 * UP), B.LOGO_S)
    return full


SHOTS = [Shot(B.S2, V3.s1, "s1"), Shot(B.S3 - B.S2, V3.s2, "s2"), Shot(S4 - B.S3, V3.s3, "s3"), Shot(DUR - S4, s4, "s4")]

if __name__ == "__main__":
    vo, amb, mus = B.dialogue(), B.ambience(), B.music()
    base = os.path.join(OUT, "_video.mp4")
    render(SHOTS, base, amb)
    full = vo / np.abs(vo).max() * 0.85 + amb * 1.0 + B.duck(mus, vo) * 0.35
    clean = vo / np.abs(vo).max() * 0.85 + amb * 1.0
    for name, track in [("FINAL", full), ("NO_MUSIC", clean)]:
        wav = os.path.join(OUT, name + ".wav")
        B.write_wav(wav, track)
        B.mux(base, wav, os.path.join(OUT, f"FISHWAY_LAB_EP01_V6_{name}.mp4"))
        os.remove(wav)
    os.remove(base)
    finish(V3.s1(1.2, 0.3)).save(os.path.join(OUT, "FISHWAY_LAB_EP01_V6_COVER.jpg"), quality=94)
    print("done", round(DUR, 2), "text at", round(S4 + TEXT_AT, 2))
