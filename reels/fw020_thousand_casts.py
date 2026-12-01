"""FW-020 'Fish of a Thousand Casts' - BENCHMARK #2: cinematic time-lapse (different format).

STORYBOARD (~19 s)
 S0 HOOK     0.0-1.8  Slow-motion steelhead leap across a sunrise, close (2x), spray on entry/exit.
 S1 DAWN     1.8-3.6  Wide. Brody alone on the bank, casting. Counter: CAST 1.
 S2 LAPSE    3.6-10.4 Time-lapse: dawn -> day -> dusk -> night -> snow (cross-dissolves). Brody keeps
                      casting (cast/idle beats); counter races 1 -> 998. Cal wanders in at dusk and
                      waits, arms crossed, through the night and the snow.
 S3 999     10.4-13.2 Snow. Brody, tired (voice): "nine hundred... ninety-nine." Casts once more.
 S4 1000    13.2-15.2 The float plunges; the same steelhead from the opening leaps. Brody cheers
                      (voice): "ONE THOUSAND!"
 S5 CAL     15.2-18.6 Close on Cal, snow falling (voice): "Told you. Fish of a thousand casts."
 S6 END     18.6-20.6 Logo.
Fishing accuracy: 'fish of a thousand casts' is a common description of steelhead; casting the
same run all season and through snow is normal Great Lakes tributary behaviour; a hooked
steelhead jumping is realistic.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from pixelstudio import (CW, CH, UP, SR, CREAM, GOLD, Cam, Shot, sprite, frame_from_world, render, font, LOGO,
                         place, river_bed, splash, pluck, blip, note, load_voice, talk_pose, subtitle)
from envlib import RiverWorld, BANK_Y, Steelhead, ring, fishing, closeup

PREVIEW = "--preview" in sys.argv
LIB = os.path.join(HERE, "..", "library")
ANIM = os.path.join(LIB, "characters/anim")
V = {k: load_voice(os.path.join(LIB, "voices", f)) for k, f in {
    "999": "brody_nine_ninety_nine.mp3", "1000": "brody_one_thousand.mp3",
    "cal": "cal_fish_of_a_thousand_casts.mp3"}.items()}
CAL_WALK = [Image.open(os.path.join(ANIM, f"cal_walk_{i}.png")).convert("RGBA") for i in range(4)]

ORDER = ["dawn", "day", "dusk", "night", "snow"]
WORLDS = {tod: RiverWorld(420, tod, seed=20) for tod in ORDER}
BRODY_X, CAL_X = 150, 310
FISH_AT = (200, 304)
WIDE = Cam(214, 240)
FISH_CLOSE = Cam(240, 270, 250, 266, zoom=2)
CAL_CLOSE = Cam(CAL_X - 4, BANK_Y - 96, CAL_X - 4, BANK_Y - 104, zoom=2)


def counter(img, n):
    d = ImageDraw.Draw(img)
    txt = f"CAST {n}"
    for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        d.text((14 + ox, 60 + oy), txt, font=font(12), fill=(8, 12, 18))
    d.text((14, 60), txt, font=font(12), fill=GOLD)


ROD_POSE = sprite("brody_point")                       # arm out = holding the rod (same scale as idle)


def scene(tod, t, brody=None, cal=None, cal_x=CAL_X, fish_t=None, cast_beat=None, hooked=False):
    w = WORLDS[tod]
    img = w.render(t)
    fish_pos = None
    if fish_t is not None:
        Steelhead.last = None
        Steelhead.leap(img, fish_t, *FISH_AT, dur=1.2, height=60, length=70)
        fish_pos = getattr(Steelhead, "last", None)
        ring(img, *FISH_AT, fish_t - 0.05, 26)
    if brody is not None:
        w.place(img, brody, BRODY_X, t)
        if hooked:
            fishing(img, brody, BRODY_X, t, 1, hooked_to=fish_pos or FISH_AT)
        elif cast_beat:
            fishing(img, brody, BRODY_X, t, cast_beat, float_land=(236, 300))
    if cal is not None:
        w.place(img, cal, cal_x, t, face_left=True)
    return img


def shot(img_world, cam, p, tod, t, shake=0):
    img = frame_from_world(img_world, cam, p, shake=shake).convert("RGBA")
    if cam.zoom == 1:                                 # foreground framing only on wide shots
        WORLDS[tod].foreground(img, t)
    return img


def s0(t, p):                                         # hook: the payoff first, then rewind
    if t < 1.3:
        w = scene("snow", 23 + t, brody=ROD_POSE, cal=sprite("cal_react"), fish_t=t * 0.9, hooked=True)
        img = shot(w, WIDE, 0, "snow", 23 + t, shake=1)
        counter(img, 1000)
        if t > 0.15:
            subtitle(img, "ONE THOUSAND!", 110)
        return img
    k = (t - 1.3) / 0.7                                       # rewind: counter spins down, image desaturates
    from PIL import ImageEnhance
    w = scene("snow", 23 - k * 20, brody=ROD_POSE, cal=sprite("cal_arms_crossed"), cast_beat=0.2)
    img = ImageEnhance.Color(shot(w, WIDE, 0, "snow", 23 - k * 20)).enhance(0.3)
    counter(img, max(1, int(1000 * (1 - k) ** 2)))
    subtitle(img, "<< REWIND", 170)
    return img


def s1(t, p):
    img = shot(scene("dawn", t, brody=ROD_POSE, cast_beat=1.8), WIDE, 0, "dawn", t)
    counter(img, 1)
    return img


LAPSE = 6.8


def s2(t, p):                                         # time-lapse with cross-dissolves
    u = t / LAPSE
    seg = u * (len(ORDER) - 1)
    i = min(int(seg), len(ORDER) - 2)
    mix = np.clip((seg - i - 0.6) / 0.4, 0, 1)        # hold, then dissolve to the next time of day
    cal_in = u > 0.42
    cal_pose, cal_x = None, CAL_X
    if cal_in:
        walk_u = (u - 0.42) / 0.12
        if walk_u < 1:
            cal_pose, cal_x = CAL_WALK[int(t * 8) % 4], 380 - walk_u * 70
        else:
            cal_pose = sprite("cal_arms_crossed")
    frames = []
    for tod in (ORDER[i], ORDER[i + 1]):
        frames.append(scene(tod, 5 + t * 3, brody=ROD_POSE, cal=cal_pose, cal_x=cal_x, cast_beat=0.96))
    w = Image.blend(frames[0], frames[1], float(mix)) if mix > 0 else frames[0]
    img = shot(w, WIDE, 0, ORDER[i + 1] if mix > 0.5 else ORDER[i], t)
    counter(img, int(1 + (998 - 1) * u ** 1.6))
    return img


def s3(t, p):                                         # 999, tired
    img = shot(scene("snow", 20 + t, brody=ROD_POSE, cal=sprite("cal_arms_crossed"), cast_beat=2.8),
               WIDE, 0, "snow", 20 + t)
    counter(img, 999)
    subtitle(img, "nine hundred... ninety-nine.", 110)
    return img


def s4(t, p):                                         # 1000
    img = shot(scene("snow", 23 + t, brody=ROD_POSE, cal=sprite("cal_react" if t > 0.4 else "cal_arms_crossed"),
                     fish_t=t - 0.25, hooked=t > 0.25), WIDE, 0, "snow", 23 + t, shake=2 if 0.25 < t < 0.6 else 0)
    counter(img, 1000)
    if t > 0.7:
        subtitle(img, "ONE THOUSAND!", 110)
    return img


def s5(t, p):                                         # lip-synced close-up, smirk to finish
    from pixelstudio import speaking
    if speaking(V["cal"], t - 0.3):
        name = "cal_bust_talk" if int(t * 8) % 2 == 0 else "cal_bust_neutral"
    else:
        name = "cal_bust_smirk" if t > 1.0 else "cal_bust_neutral"
    w = scene("snow", 26 + t, brody=sprite("brody_cheer"))
    cx, cy = CAL_CLOSE.at(p)
    closeup(w, sprite(name).transpose(Image.FLIP_LEFT_RIGHT), cx + 10, cy + 120)
    img = shot(w, CAL_CLOSE, p, "snow", 26 + t)
    subtitle(img, "Told you." if t < 1.1 else "Fish of a thousand casts.", 40)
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


SHOTS = [Shot(2.0, s0), Shot(1.8, s1), Shot(LAPSE, s2), Shot(2.8, s3), Shot(2.0, s4), Shot(3.4, s5), Shot(2.0, s6)]
st = np.cumsum([0] + [s.seconds for s in SHOTS])

# ---------------------------------------------------------------- audio
dur = st[-1]
track = river_bed(dur, 0.14)
place(track, splash(0.6, 31), 0.05)                                   # hook: the fish breaks the surface
place(track, V["1000"] * 1.0, 0.15)
t_r = np.arange(int(SR * 0.7)) / SR                                    # rewind whirr
place(track, (0.18 * np.sign(np.sin(2 * np.pi * (900 - 700 * t_r / 0.7) * t_r))).astype(np.float32), 1.3)
# a building original motif under the time-lapse (one note per beat, rising)
motif = [57, 60, 64, 62, 60, 64, 67, 65, 64, 67, 71, 69, 67, 71, 72, 74]
for i, m in enumerate(motif):
    place(track, pluck(note(m), 0.5, 0.07), st[1] + i * (st[3] - st[1]) / len(motif))
for k in np.arange(st[1], st[3], 0.32):                               # a soft tick per cast
    place(track, blip(1800, 0.02, 0.03), k)
place(track, V["999"] * 1.3, st[3] + 0.15)
t_ = np.arange(len(track)) / SR
track[(t_ > st[3]) & (t_ < st[4])] *= 0.7
place(track, splash(0.7, 50), st[4] + 0.25)                           # the take + jump
place(track, splash(0.5, 51), st[4] + 1.35)
place(track, V["1000"] * 1.0, st[4] + 0.7)
for i, m in enumerate([72, 76, 79, 84]):                              # triumphant sting
    place(track, pluck(note(m), 0.8, 0.12), st[4] + 0.6 + i * 0.08)
place(track, V["cal"], st[5] + 0.3)
for i, m in enumerate([67, 72, 76, 79]):
    place(track, pluck(note(m), 0.9, 0.1), st[6] + 0.4 + i * 0.12)
fade = int(SR * 0.6)
track[-fade:] *= np.linspace(1, 0, fade)

out = os.path.join(HERE, "previews" if PREVIEW else "", "FW-020_thousand_casts" + ("_preview" if PREVIEW else "") + ".mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
print(out, round(render(SHOTS, out, track, preview=PREVIEW), 1), "s")
