"""FW-020 'Fish of a Thousand Casts' v3 - time-lapse comedy, wading a steelhead run.

STORYBOARD (~21.6 s)  - revision for owner QC notes (84/100)
 S0 HOOK   1.6  Snow. Rod bent double, a chrome steelhead LEAPS, giant gold counter: 1000.
                "ONE THOUSAND!" -> tape "<< REWIND" spins the counter back.
 S1 DAWN   2.8  Brody wades into the run, fresh and pumped. A big, clean overhead cast; the float
                lands upstream and drifts. Fist pump. CAST 1.
 S2 LAPSE  6.4  Day -> dusk -> night -> snow. One full cast per time of day; every cast is slower and
                weaker, posture sags (sweat, heavy breathing, cold breath, snow piling on his cap).
                Cal arrives, watches, nods off at night (Zzz), shivers in the snow. Counter races.
 S3 999    2.8  Exhausted, slumped cast. "nine hundred... ninety-nine." Nothing. A sigh.
 S4 1000   3.6  One last limp cast... the float DIVES. Brody snaps upright - HOOKSET - rod bent, drag
                screaming, the steelhead LEAPS. Flash. Giant counter 1000. "ONE THOUSAND!" Cal jolts
                awake, then celebrates.
 S5 CAL    3.4  Medium on Cal, snow falling, Brody fighting the fish behind him:
                "Told you. Fish of a thousand casts."
 S6 END    1.0  Logo.
Fishing accuracy: Great Lakes winter steelhead on a centre-pin/spinning float rod and a balsa stick
float, cast upstream and drifted down the seam beside a boulder; "fish of a thousand casts" is the
classic description of steelhead; a hooked steelhead jumping is realistic.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from pixelstudio import (CW, CH, UP, SR, CREAM, GOLD, Cam, Shot, sprite, frame_from_world, render, font, LOGO,
                         place, river_bed, splash, pluck, blip, note, load_voice, speaking, subtitle)
from envlib import RiverWorld, Steelhead, ring
from actlib import (Angler, draw_float, draw_line, thrash, hop, tremble, bob, startle, sweat, zzz, breath,
                    snow_cap, whoosh, plop, drag, ratchet)

PREVIEW = "--preview" in sys.argv
LIB = os.path.join(HERE, "..", "library")
ANIM = os.path.join(LIB, "characters/anim")
V = {k: load_voice(os.path.join(LIB, "voices", f)) for k, f in {
    "999": "brody_nine_ninety_nine.mp3", "1000": "brody_one_thousand.mp3",
    "cal": "cal_fish_of_a_thousand_casts.mp3"}.items()}
WALK = {c: [Image.open(os.path.join(ANIM, f"{c}_walk_{i}.png")).convert("RGBA") for i in range(4)]
        for c in ("cal", "brody")}

# a different place from FW-019: a fast riffle run with a boulder seam and a gravel bar
COMMON = dict(seed=20, horizon=236, bank_y=394, water="riffle", bank="gravel", far="pines",
              boulders=[(326, 298, 6), (60, 262, 4)])
WORLDS = {tod: RiverWorld(420, tod, **COMMON) for tod in ["dawn", "day", "dusk", "night", "snow"]}
BRODY_X, CAL_X = 182, 84
WADE_FEET, WADE_LINE = 362, 334                       # Brody stands knee-deep in the run
LAND = (286, 288)                                     # cast upstream, drift down the seam
WIDE = Cam(180, 240)
CAL_MED = Cam(98, WORLDS["snow"].bank_y - 100, 94, WORLDS["snow"].bank_y - 108, zoom=2)


def anglers(tod):
    w = WORLDS[tod]
    return w, Angler("brody", w, BRODY_X, y=WADE_FEET, rod_len=104), Angler("cal", w, CAL_X)


def counter(img, n, big=False, flash=0.0):
    """Readable cast counter: a dark plate, 'CAST' label and a large gold number."""
    d = ImageDraw.Draw(img, "RGBA")
    num = f"{n:,}"
    fn = font(46 if big else 30)
    fl = font(14)
    w = d.textlength(num, font=fn)
    x = (CW - w) / 2
    y = 44
    d.rectangle([x - 14, y - 22, x + w + 14, y + (54 if big else 38)], fill=(8, 12, 18, 200))
    d.text(((CW - d.textlength("CAST", font=fl)) / 2, y - 18), "CAST", font=fl, fill=CREAM)
    col = tuple(int(GOLD[i] + (255 - GOLD[i]) * flash) for i in range(3))
    for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
        d.text((x + ox, y + oy), num, font=fn, fill=(8, 12, 18))
    d.text((x, y), num, font=fn, fill=col)


def frame(w, img, cam, p, t, shake=0):
    out = frame_from_world(img, cam, p, shake=shake).convert("RGBA")
    if cam.zoom == 1:
        w.foreground(out, t)
    return out


def brody_head(brody, name="brody_idle", slump_n=0):
    """World position of Brody's mouth and cap top (for breath / snow / sweat)."""
    s = sprite(name)
    top = brody.y - s.height + slump_n
    return (brody.x + 14, top + 56), (brody.x - 20, top + 6)


# ------------------------------------------------------------------ the "life" of each time of day
FATIGUE = {   # cast duration, cast power, slump rows, breathing bob
    "dawn": (1.05, 1.0, 0, 0), "day": (1.15, 0.85, 1, 0), "dusk": (1.35, 0.65, 3, 1),
    "night": (1.5, 0.5, 4, 1), "snow": (1.6, 0.38, 5, 1), "999": (1.75, 0.3, 6, 1),
}


def cast_scene(tod, t, tl, fat, cal_state, wake=None):
    """One cast by Brody in the run + Cal on the bank. Returns (world img, brody angler)."""
    w, brody, cal = anglers(tod)
    img = w.render(t)
    dur, power, sl, b = FATIGUE[fat]
    slump_n = sl + (bob(t, 1.1, 1) if b else 0)
    brody.cast_and_drift(img, t, tl, LAND, dur=dur, power=power, drift=-14, hold_pose="brody_point",
                         hold_ang=40 - sl * 2, slump_n=slump_n, wade=WADE_LINE)
    (mx, my), (cx, cy) = brody_head(brody, slump_n=slump_n)
    if fat in ("day", "dusk"):
        sweat(img, mx + 6, my - 30, t)
    if tod == "snow":
        breath(img, mx, my, t, 1.3 if fat == "999" else 1.6)
        snow_cap(img, cx, cy, 34)
    cal_state(img, cal, t)
    return w, img


def cal_watch(pose="cal_arms_crossed", snow=False, sleep=False, shiver=False):
    def f(img, cal, t):
        cal.draw(img, t, pose, dx=tremble(t) if shiver else 0)
        top = cal.y - sprite(pose).height
        if sleep:
            zzz(img, cal.x + 16, top + 10, t, font(11))
        if snow:
            snow_cap(img, cal.x - 16, top + 4, 30)
            breath(img, cal.x + 12, top + 54, t + 0.5)
    return f


# ------------------------------------------------------------------ shots
def s0(t, p):                                                     # hook, then rewind
    w, brody, cal = anglers("snow")
    if t < 1.15:
        T = 40 + t
        img = w.render(T)
        Steelhead.leap(img, 0.25 + t * 0.75, 262, 306, dur=1.2, height=78, length=-70)
        fx, fy = getattr(Steelhead, "last", (270, 300))
        brody.fish_on(img, T, "brody_cheer", (fx, fy), ang=100, bend=0.9, wade=WADE_LINE)
        cal.draw(img, T, "cal_excited", lift=hop(t, 0.0, 8, 0.4))
        out = frame(w, img, WIDE, 0, T, shake=2)
        counter(out, 1000, big=True, flash=0.5 + 0.5 * np.sin(t * 20))
        subtitle(out, "ONE THOUSAND!", 150, 22)
        return out
    k = (t - 1.15) / 0.45                                         # rewind: desaturate, scanlines, counter spins down
    img = w.render(40 - k * 30)
    brody.draw(img, 40, "brody_point", rod=dict(ang=40), wade=WADE_LINE)
    cal.draw(img, 40, "cal_arms_crossed")
    out = ImageEnhance.Color(frame(w, img, WIDE, 0, 40)).enhance(0.25)
    d = ImageDraw.Draw(out, "RGBA")
    for y in range(int(k * 40) % 12, CH, 12):
        d.line([0, y, CW, y], fill=(255, 255, 255, 40))
    counter(out, max(1, int(1000 * (1 - k) ** 2)))
    subtitle(out, "<< REWIND", 200, 20)
    return out


def s1(t, p):                                                     # dawn: cast 1, fresh
    w, brody, cal = anglers("dawn")
    img = w.render(t)
    if t < 0.7:                                                   # wading in
        x = BRODY_X - 50 + 50 * t / 0.7
        w.place_wading(img, WALK["brody"][int(t * 7) % 4], x, t, WADE_LINE, WADE_FEET)
    elif t < 2.2:
        brody.cast_and_drift(img, t, t - 0.75, LAND, dur=1.05, power=1.0, drift=-14, hold_pose="brody_point",
                             hold_ang=40, wade=WADE_LINE)
    else:                                                         # little fist pump of joy
        tl = t - 0.75
        flt = (LAND[0] - 14 * (tl - 1.05 * 0.84), LAND[1])
        tip = brody.draw(img, t, "brody_pump", rod=dict(ang=58), lift=hop(t, 2.25, 4, 0.3), wade=WADE_LINE)
        draw_line(img, tip, (flt[0], flt[1] - 4), sag=10)
        draw_float(img, *flt, "drift", tl)
    out = frame(w, img, WIDE, 0, t)
    counter(out, 1)
    return out


LAPSE = [("day", 1, 212, cal_watch("cal_idle")),                 # Cal shows up during the day
         ("dusk", 213, 489, cal_watch("cal_think")),
         ("night", 490, 768, cal_watch("cal_nod", sleep=True)),
         ("snow", 769, 998, cal_watch("cal_arms_crossed", snow=True, shiver=True))]
SEG = 1.6


def s2(t, p):
    i = min(3, int(t / SEG))
    tod, a, b, cal_state = LAPSE[i]
    tl = t - i * SEG
    T = 5 + t
    if i == 0 and tl < 0.9:                                       # Cal walking in along the bank
        def cal_state(img, cal, tt, _tl=tl):
            WORLDS["day"].place(img, WALK["cal"][int(tt * 8) % 4], -20 + (CAL_X + 20) * _tl / 0.9, tt)
    w, img = cast_scene(tod, T, tl * 1.1, tod, cal_state)
    out = frame(w, img, WIDE, 0, T)
    if tl < 0.1 and i > 0:                                        # time-cut flash
        out = ImageEnhance.Brightness(out).enhance(1.6 - tl * 6)
    counter(out, int(a + (b - a) * min(1, tl / (SEG * 0.9))))
    return out


def s3(t, p):                                                     # 999
    T = 20 + t
    w, img = cast_scene("snow", T, t, "999", cal_watch("cal_arms_crossed", snow=True, shiver=True))
    out = frame(w, img, WIDE, 0, T)
    counter(out, 999)
    if t > 0.5:
        subtitle(out, "nine hundred... ninety-nine.", 150, 17)
    return out


HOOK = 1.75


def s4(t, p):                                                     # 1000
    T = 23 + t
    w, brody, cal = anglers("snow")
    img = w.render(T)
    land_t = 1.5 * 0.84
    if t < HOOK:
        dur, power, sl, _ = FATIGUE["999"]
        state = "drift" if t < 1.55 else "dip"
        r = brody.cast_and_drift(img, T, t, LAND, dur=1.5, power=0.3, drift=-14, hold_pose="brody_point",
                                 hold_ang=30, slump_n=6, wade=WADE_LINE, float_state=state)
        cal.draw(img, T, "cal_nod")
        zzz(img, cal.x + 16, cal.y - sprite("cal_nod").height + 10, T, font(11))
    else:
        k = t - HOOK
        spot = (LAND[0] - 14 * (HOOK - land_t), LAND[1])
        Steelhead.leap(img, k * 0.8, spot[0], spot[1] + 6, dur=1.3, height=84, length=-60)
        fish = getattr(Steelhead, "last", spot) if 0 <= k * 0.8 <= 1.3 else (spot[0] - 60, spot[1])
        if k * 0.8 > 1.3:
            thrash(img, fish[0], fish[1] + 4, T)
        draw_float(img, spot[0], spot[1], "gone", k)
        face = None
        if speaking(V["1000"], t - 2.05):
            face = "brody_talk_a" if int(t * 9) % 2 else "brody_laugh"
        brody.fish_on(img, T, "brody_cheer", fish, ang=100 - 8 * np.sin(k * 7), bend=0.9, wade=WADE_LINE, talk=face)
        lift = hop(t, HOOK + 0.05, 14, 0.45)
        cal.draw(img, T, "cal_react" if k < 0.7 else "cal_excited", lift=lift if k < 0.7 else hop(t, HOOK + 1.0, 8, 0.35))
        startle(img, cal.x + 6, cal.y - 150 - lift, k)
    out = frame(w, img, WIDE, 0, T, shake=2 if HOOK < t < HOOK + 1.2 else 0)
    if HOOK < t < HOOK + 0.07:                                    # strike flash
        out = Image.blend(out.convert("RGB"), Image.new("RGB", out.size, (255, 255, 255)), 0.75).convert("RGBA")
    big = t > HOOK
    counter(out, 1000, big=big, flash=(0.5 + 0.5 * np.sin(t * 18)) if big else 0)
    if t > 2.05:
        subtitle(out, "ONE THOUSAND!", 150, 22)
    return out


def s5(t, p):                                                     # Cal's line
    T = 27 + t
    w, brody, cal = anglers("snow")
    img = w.render(T)
    fish = (262 - 10 * np.sin(T), 298)
    thrash(img, *fish, T, 0.7)
    brody.fish_on(img, T, "brody_cheer", fish, ang=96 - 6 * np.sin(T * 5), bend=0.85, wade=WADE_LINE)
    face = None
    if speaking(V["cal"], t - 0.2):
        face = "cal_talk_a" if int(t * 9) % 2 else "cal_talk_b"
    cal.draw(img, T, "cal_arms_crossed", talk=face)
    snow_cap(img, cal.x - 16, cal.y - sprite("cal_arms_crossed").height + 4, 30)
    out = frame(w, img, CAL_MED, p, T)
    subtitle(out, "Told you." if t < 1.3 else "Fish of a thousand casts.", 46, 17)
    return out


LOGO_IMG = Image.open(LOGO).convert("RGB")
LOGO_BG = LOGO_IMG.getpixel((8, 8))
LOGO_FULL = LOGO_IMG.resize((720, 720), Image.LANCZOS)


def s6(t, p):
    small = Image.new("RGB", (CW, CH), LOGO_BG)
    dd = ImageDraw.Draw(small)
    f = font(20)
    for i, msg in enumerate(["LESS SEARCHING.", "MORE FISHING."]):
        dd.text(((CW - dd.textlength(msg, font=f)) / 2, 326 + i * 26), msg, font=f, fill=CREAM)
    full = small.resize((CW * UP, CH * UP), Image.NEAREST)
    full.paste(LOGO_FULL, ((CW * UP - 720) // 2, 470))
    return full


SHOTS = [Shot(1.6, s0), Shot(2.8, s1), Shot(SEG * 4, s2), Shot(2.8, s3), Shot(3.6, s4), Shot(3.4, s5), Shot(1.0, s6)]
st = np.cumsum([0] + [s.seconds for s in SHOTS])

# ------------------------------------------------------------------ audio
dur = st[-1]
track = river_bed(dur, 0.17)
place(track, splash(0.6, 31), 0.2)
place(track, drag(1.0, 0.12), 0.05)
place(track, V["1000"] * 0.9, 0.15)
t_r = np.arange(int(SR * 0.45)) / SR                                  # rewind squeal
place(track, (0.16 * np.sign(np.sin(2 * np.pi * (900 - 700 * t_r / 0.45) * t_r))).astype(np.float32), 1.15)
track[int(1.15 * SR): int(1.6 * SR)] *= 0.25
motif = [60, 64, 67, 72, 67, 64, 62, 65, 69, 65, 62, 59]
for i, m in enumerate(motif):                                          # the montage theme, slowing down
    place(track, pluck(note(m), 0.6, 0.06), st[1] + 0.3 + i * (st[3] - st[1] - 0.6) / len(motif))


def cast_sfx(at, dur, power):
    place(track, whoosh(0.28, 0.10 + 0.12 * power), at + dur * 0.36)
    place(track, plop(0.25), at + dur * 0.84)


cast_sfx(st[1] + 0.75, 1.05, 1.0)
for k in range(4):                                                     # wading steps
    place(track, splash(0.08, 70 + k), st[1] + k * 0.18)
for i, (tod, a, b, _) in enumerate(LAPSE):
    cast_sfx(st[2] + i * SEG, FATIGUE[tod][0] / 1.1, FATIGUE[tod][1])
    for k in range(10):
        place(track, blip(1500 + 40 * i, 0.015, 0.025), st[2] + i * SEG + k * 0.14)
cast_sfx(st[3], 1.75, 0.3)
place(track, V["999"] * 1.3, st[3] + 0.4)
cast_sfx(st[4], 1.5, 0.3)
place(track, plop(0.35), st[4] + 1.58)                                 # the take
place(track, splash(0.7, 50), st[4] + HOOK + 0.05)
place(track, drag(1.6, 0.16), st[4] + HOOK + 0.05)
place(track, splash(0.5, 51), st[4] + HOOK + 1.65)
place(track, V["1000"] * 1.0, st[4] + 2.05)
for i, m in enumerate([67, 71, 74, 79]):
    place(track, pluck(note(m), 0.8, 0.12), st[4] + HOOK + 0.1 + i * 0.08)
place(track, ratchet(1.2, 18, 0.05), st[5] + 0.6)
place(track, V["cal"], st[5] + 0.2)
for i, m in enumerate([67, 72, 76, 79]):
    place(track, pluck(note(m), 0.7, 0.1), st[6] + 0.1 + i * 0.1)
fade = int(SR * 0.3)
track[-fade:] *= np.linspace(1, 0, fade)

out = os.path.join(HERE, "previews" if PREVIEW else "", "FW-020_thousand_casts" + ("_preview" if PREVIEW else "") + ".mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
print(out, round(render(SHOTS, out, track, preview=PREVIEW), 1), "s")
