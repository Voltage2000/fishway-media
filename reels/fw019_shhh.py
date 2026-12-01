"""FW-019 'Shhh.' v2 - Cal & Brody at dawn. Rebuilt on envlib + animlib + real voices.

STORYBOARD (~19 s)
 S0 COLD OPEN 0.0-1.3  Mid-chaos: Brody fist-pumping, "GOOOOD MORNING!", fish bolting (V-wakes),
                       birds flushing. Freeze, tape-stop: "10 SECONDS EARLIER".
 S1 WIDE      1.3-4.0  Dawn river, mist, god rays. Cal tiptoes in (walk cycle), stops. A rise ring.
 S2 CLOSE     4.0-9.0  Push-in on Cal. Whispered (voice): "...there. Rising. ... Nobody. Move."
 S3 WIDE      9.0-12.0 Brody strides in from the left (walk cycle), fist pump, full shout. Fish bolt,
                       birds flush, camera shake.
 S4 CLOSE    12.0-13.6 Cal, arms crossed. Silence except the river.
 S5 CLOSE    13.6-16.9 Brody: "...too loud?" then a whispered "...good morning."
 S6 END      16.9-19.0 Official logo + LESS SEARCHING. MORE FISHING.
Fishing accuracy: fish holding near the surface at first light and bolting from noise and
footfall on the bank is realistic; spooked fish dart away (wakes), they don't leap.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from pixelstudio import (CW, CH, UP, SR, CREAM, Cam, Shot, sprite, frame_from_world, render, font, LOGO,
                         place, river_bed, bird, splash, pluck, note, load_voice, talk_pose, subtitle)
from envlib import RiverWorld, BANK_Y, birds, vwake, ring, fishing, closeup

PREVIEW = "--preview" in sys.argv
LIB = os.path.join(HERE, "..", "library")
ANIM = os.path.join(LIB, "characters/anim")
V = {k: load_voice(os.path.join(LIB, "voices", f)) for k, f in {
    "cal": "cal_there_rising_nobody_move.mp3", "shout": "brody_good_morning_shout.mp3",
    "tooloud": "brody_too_loud_whisper.mp3"}.items()}
WALK = {c: [Image.open(os.path.join(ANIM, f"{c}_walk_{i}.png")).convert("RGBA") for i in range(4)]
        for c in ("cal", "brody")}

WORLD = RiverWorld(420, "dawn", seed=19)
CAL_X, BRODY_X, RISE = 300, 136, (236, 300)


def walk(c, t, fps=8):
    return WALK[c][int(t * fps) % 4]


ROD_CAL = sprite("cal_point")                           # Cal holding his rod (arm out)


def build(t, cal=None, cal_x=CAL_X, brody=None, brody_x=BRODY_X, rise_at=None, spook_at=None, flush_at=None,
          cal_rod=False):
    img = WORLD.render(t)
    if rise_at is not None:
        ring(img, *RISE, t - rise_at)
        ring(img, *RISE, t - rise_at - 0.5, 16)
    if spook_at is not None:
        age = t - spook_at
        vwake(img, age, RISE[0], RISE[1], -90, 30)
        vwake(img, age - 0.1, RISE[0] + 14, RISE[1] + 8, 70, 40)
        vwake(img, age - 0.2, RISE[0] - 10, RISE[1] - 6, -40, -30, 1.0)
        for k, (dx, dy) in enumerate([(0, 0), (-16, 8), (18, 12)]):
            if 0 < age - k * 0.1 < 0.4:
                img.alpha_composite(sprite("fx_splash"), (int(RISE[0] + dx - 30), int(RISE[1] + dy - 40)))
    if flush_at is not None and t > flush_at:
        birds(img, t - flush_at, 120, 205)
    if brody is not None:
        WORLD.place(img, brody, brody_x, t)
    if cal is not None:
        WORLD.place(img, cal, cal_x, t, face_left=True)
        if cal_rod:
            fishing(img, cal, cal_x, t + 400, 1000, float_land=(258, 298), drift=20, facing_left=True)
    return img


WIDE = Cam(214, 240)
PAN = Cam(160, 240, 250, 240)
CAL_CLOSE = Cam(CAL_X - 4, BANK_Y - 96, CAL_X - 4, BANK_Y - 104, zoom=2)
BRODY_CLOSE = Cam(BRODY_X + 4, BANK_Y - 98, BRODY_X + 4, BANK_Y - 104, zoom=2)


def finish_frame(world_img, cam, p, t, shake=0):
    img = frame_from_world(world_img, cam, p, shake=shake).convert("RGBA")
    if cam.zoom == 1:                                 # foreground framing only on wide shots
        WORLD.foreground(img, t)
    return img


def s0(t, p):                                     # cold open, then freeze
    tt = min(t, 0.95)
    w = build(9.3 + tt, cal=sprite("cal_react"), brody=sprite("brody_pump"), spook_at=9.3, flush_at=9.2)
    img = finish_frame(w, WIDE, 0, 9.3 + tt, shake=2 if t < 0.95 else 0)
    subtitle(img, "GOOOOD MORNING!", 110)
    if t > 0.95:
        img = ImageEnhance.Color(img).enhance(0.35)
        img = ImageEnhance.Brightness(img).enhance(0.8)
        subtitle(img, "10 SECONDS EARLIER", 170)
    return img


def s1(t, p):                                     # Cal tiptoes in
    x = min(CAL_X, 380 - t * 40) if t < 2.0 else CAL_X
    pose = walk("cal", t, 6) if t < 2.0 else ROD_CAL
    w = build(t, cal=pose, cal_x=x, rise_at=1.9, cal_rod=t >= 2.0)
    return finish_frame(w, PAN, p, t)


def bust(prefix, voice, t, rest):
    """Lip-sync: alternate the sheet's talk/neutral close-ups on syllables."""
    from pixelstudio import speaking
    if speaking(voice, t):
        name = f"{prefix}_bust_talk" if int(t * 8) % 2 == 0 else f"{prefix}_bust_neutral"
    else:
        name = f"{prefix}_bust_{rest}"
    return sprite(name)


def cal_close(t, p, expr_sprite):
    w = build(t, rise_at=1.9)
    cx, cy = CAL_CLOSE.at(p)
    closeup(w, expr_sprite.transpose(Image.FLIP_LEFT_RIGHT), cx + 10, cy + 120)
    return finish_frame(w, CAL_CLOSE, p, t)


def brody_close(t, p, expr_sprite):
    w = build(t)
    cx, cy = BRODY_CLOSE.at(p)
    closeup(w, expr_sprite, cx - 6, cy + 120)
    return finish_frame(w, BRODY_CLOSE, p, t)


def s2(t, p):                                     # whispered line, lip-synced close-up
    img = cal_close(2.7 + t, p, bust("cal", V["cal"], t - 0.2, "neutral"))
    subtitle(img, "...there. Rising." if t < 2.4 else "Nobody. Move.", 40)
    return img


def s3(t, p):                                     # Brody barges in
    if t < 1.1:
        x, pose = -20 + t * 140, walk("brody", t, 10)
    else:
        x, pose = BRODY_X, sprite("brody_pump")
    shouting = 1.1 < t < 1.1 + len(V["shout"]) / SR
    w = build(7.7 + t, cal=sprite("cal_think" if t < 1.3 else "cal_react"), brody=pose, brody_x=min(x, BRODY_X),
              spook_at=7.7 + 1.3, flush_at=7.7 + 1.25)
    img = finish_frame(w, WIDE, 0, 7.7 + t, shake=2 if shouting else 0)
    if shouting:
        subtitle(img, "GOOOOD MORNING!", 110)
    return img


def s4(t, p):                                     # deadpan close-up
    return cal_close(10.7 + t, p, sprite("cal_bust_neutral"))


def s5(t, p):                                     # sheepish, lip-synced close-up
    img = brody_close(12.3 + t, p, bust("brody", V["tooloud"], t - 0.3, "surprised" if t < 0.3 else "neutral"))
    subtitle(img, "...too loud?" if t < 1.7 else "(good morning.)", 40)
    return img


LOGO_IMG = Image.open(LOGO).convert("RGB")
LOGO_BG = LOGO_IMG.getpixel((8, 8))
LOGO_FULL = LOGO_IMG.resize((720, 720), Image.LANCZOS)


def s6(t, p):
    small = Image.new("RGB", (CW, CH), LOGO_BG)
    if t > 0.5:
        dd = ImageDraw.Draw(small)
        msg = "LESS SEARCHING. MORE FISHING."
        dd.text(((CW - dd.textlength(msg, font=font(14))) / 2, 330), msg, font=font(14), fill=CREAM)
    full = small.resize((CW * UP, CH * UP), Image.NEAREST)
    full.paste(LOGO_FULL, ((CW * UP - 720) // 2, 480))
    return full


SHOTS = [Shot(1.3, s0), Shot(2.7, s1), Shot(5.0, s2), Shot(3.0, s3), Shot(1.6, s4), Shot(3.3, s5), Shot(2.1, s6)]
st = np.cumsum([0] + [s.seconds for s in SHOTS])

# ---------------------------------------------------------------- audio
dur = st[-1]
track = river_bed(dur, 0.16)
place(track, V["shout"][: int(SR * 0.95)] * 0.9, 0.05)                 # cold-open shout, cut by the freeze
t_ = np.arange(int(SR * 0.5)) / SR
place(track, (np.sin(2 * np.pi * (300 * (1 - t_ / 0.5) ** 2) * t_) * 0.25).astype(np.float32), 0.95)  # tape stop
track[int(1.0 * SR): int(1.3 * SR)] *= 0.1
for b in [1.5, 2.1, 3.3, 4.6, 6.2, 7.4]:
    place(track, bird(3300 + 300 * (b % 1), vol=0.08), b)
for i, m in enumerate([60, 64, 67, 71, 67, 64, 62, 65]):              # soft dawn motif
    place(track, pluck(note(m), vol=0.05), st[1] + 0.2 + i * 0.85)
for k in range(10):                                                    # Cal's careful footsteps
    place(track, splash(0.05, 20 + k), st[1] + k * 0.17)
place(track, V["cal"] * 1.0, st[2] + 0.2)
for k in range(7):                                                     # Brody's heavy footsteps
    place(track, splash(0.16, 40 + k), st[3] + k * 0.15)
place(track, V["shout"] * 1.0, st[3] + 1.1)
for k in range(3):
    place(track, splash(0.25, k), st[3] + 1.35 + k * 0.1)
for k in range(6):                                                     # wing flaps
    place(track, splash(0.08, 9 + k), st[3] + 1.3 + k * 0.07)
mask = (np.arange(len(track)) / SR >= st[4]) & (np.arange(len(track)) / SR < st[5])
track[mask] *= 0.4                                                     # dead air on Cal's stare
place(track, V["tooloud"] * 1.6, st[5] + 0.3)
for i, m in enumerate([67, 72, 76, 79]):
    place(track, pluck(note(m), 0.9, 0.1), st[6] + 0.4 + i * 0.12)
fade = int(SR * 0.6)
track[-fade:] *= np.linspace(1, 0, fade)

out = os.path.join(HERE, "previews" if PREVIEW else "", "FW-019_shhh" + ("_preview" if PREVIEW else "") + ".mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
print(out, round(render(SHOTS, out, track, preview=PREVIEW), 1), "s")
