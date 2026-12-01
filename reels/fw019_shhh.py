"""FW-019 'Shhh.' v3 - Cal & Brody at a glassy dawn pool.

STORYBOARD (~17.5 s)  - revision for owner QC notes (81/100)
 S0 COLD OPEN 1.2  Brody mid-shout, Cal jolted off his feet, fish exploding away. Freeze + tape stop:
                   "10 SECONDS EARLIER".
 S1 WIDE      2.8  Silent glassy pool in the mist. A steelhead ROLLS in the middle of the pool (nose,
                   dorsal, tail). Cal tiptoes in, a second roll stops him dead - "!".
 S2 MEDIUM    2.0  Cal points and whispers "...there. Rising." The fish rolls again behind him.
 S3 WIDE      3.2  Cal makes a soft cast; the float lands just upstream of the fish. The fish's shadow
                   slides toward the float. "Nobody. Move." (short)
 S4 WIDE      2.7  Brody stomps in (Cal flinches at every footfall), inhales... "GOOOOD MORNING!"
                   The fish bolts (boil, V-wake, gone), the float bobs empty, birds flush.
                   Cal jumps, lands, shoulders drop, rod sags.
 S5 MEDIUM    1.2  Cal, arms crossed, dead stare. Just the river.
 S6 MEDIUM    2.4  Brody: "...too loud?" -> hand to chin -> whispered "good morning."
 S7 WIDE      1.0  Button: the fish rolls again far downstream. Brody spots it, points, inhales to
                   shout again - CUT.
 S8 END       1.0  Official logo + LESS SEARCHING. MORE FISHING.
Fishing accuracy: steelhead holding in a slow dawn pool do roll at the surface; heavy footfall and
noise send them bolting downstream (they flee, they don't leap). Gear: float rod + spinning reel +
balsa stick float drifting with the slow current.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from pixelstudio import (CW, CH, UP, SR, CREAM, Cam, Shot, sprite, frame_from_world, render, font, LOGO,
                         place, river_bed, bird, splash, pluck, note, load_voice, speaking, subtitle)
from envlib import RiverWorld, birds, vwake, ring
from actlib import (Angler, fish_roll, fish_shadow, draw_float, draw_line, hop, tremble, startle,
                    whoosh, plop, thud, ratchet)

PREVIEW = "--preview" in sys.argv
LIB = os.path.join(HERE, "..", "library")
ANIM = os.path.join(LIB, "characters/anim")


def seg(v, a, b, fade=0.03):
    """Cut a piece of a voice clip (seconds) with tiny fades."""
    x = v[int(a * SR): int(b * SR)].copy()
    n = int(fade * SR)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


VC = load_voice(os.path.join(LIB, "voices", "cal_there_rising_nobody_move.mp3"))
VB = load_voice(os.path.join(LIB, "voices", "brody_too_loud_whisper.mp3"))
V = {
    "there": seg(VC, 0.0, 0.5), "rising": seg(VC, 1.15, 1.78),          # the long gaps are cut out
    "nobody": seg(VC, 2.45, 3.15), "move": seg(VC, 3.6, 4.25),
    "shout": load_voice(os.path.join(LIB, "voices", "brody_good_morning_shout.mp3")),
    "tooloud": seg(VB, 0.0, 0.78), "gm": seg(VB, 1.3, 2.2),
}
WALK = {c: [Image.open(os.path.join(ANIM, f"{c}_walk_{i}.png")).convert("RGBA") for i in range(4)]
        for c in ("cal", "brody")}

# a different place from FW-020: slow glassy pool, grassy bank, tall cedars, overhanging tree
WORLD = RiverWorld(420, "dawn", seed=19, horizon=206, bank_y=392, water="glassy", bank="grass", far="cedars",
                   props=[("env_tree", 356, 394, False), ("env_log", 4, 404, False)])
WATER = WORLD.p["water"]
CAL_X, BRODY_X = 300, 132
ROLL1, ROLL2, ROLL3, ROLL_FAR = (205, 292), (226, 296), (246, 286), (204, 246)
LAND = (238, 300)                                   # float lands just upstream (right) of the fish
CAL = Angler("cal", WORLD, CAL_X, facing_left=True)
BRODY = Angler("brody", WORLD, BRODY_X)


def walk(c, t, fps=8):
    return WALK[c][int(t * fps) % 4]


def place_walk(img, c, x, t, fps, face_left=False):
    WORLD.place(img, walk(c, t, fps), x, t, face_left=face_left)


WIDE = Cam(214, 240)
WIDE_PUSH = Cam(214, 240, 222, 246)
CAL_MED = Cam(CAL_X - 14, WORLD.bank_y - 104, CAL_X - 18, WORLD.bank_y - 110, zoom=2)
BRODY_MED = Cam(BRODY_X + 10, WORLD.bank_y - 104, BRODY_X + 12, WORLD.bank_y - 110, zoom=2)


def frame(world_img, cam, p, t, shake=0):
    img = frame_from_world(world_img, cam, p, shake=shake).convert("RGBA")
    if cam.zoom == 1:
        WORLD.foreground(img, t)
    return img


def spook(img, age, at):
    """The bolt: boil + splash at the fish, V-wake racing downstream, a second fish shooting off."""
    x, y = at
    vwake(img, age, x, y + 4, -150, 26, 1.0)
    vwake(img, age - 0.12, x + 10, y + 8, -90, -40, 0.9)
    ring(img, x, y + 4, age, 30, 1.4)
    ring(img, x, y + 4, age - 0.25, 20, 1.2)
    if 0 < age < 0.35:
        img.alpha_composite(sprite("fx_splash"), (int(x - 29), int(y - 40)))


def rod_down(img, flt=(236, 300), t=0):
    """Cal has put the rod down on the grass; the line still runs out to the float."""
    from actlib import ROD_DARK, CORK
    d = ImageDraw.Draw(img, "RGBA")
    y = WORLD.bank_y - 2
    d.line([(CAL_X - 2, y), (CAL_X - 14, y - 1)], fill=CORK, width=2)
    d.line([(CAL_X - 14, y - 1), (CAL_X - 110, y - 4)], fill=ROD_DARK, width=1)
    draw_line(img, (CAL_X - 110, y - 4), (flt[0], flt[1] - 4), sag=-6)
    draw_float(img, flt[0], flt[1], "drift", t)


def cal_idle_rod(img, t, pose="cal_point", ang=40, flt=None, float_state="drift", age=0, **body):
    """Cal standing with his rod out and the float on the water."""
    tip = CAL.draw(img, t, pose, rod=dict(ang=ang, bend=0), **body)
    if flt is not None:
        draw_line(img, tip, (flt[0], flt[1] - 4), sag=10)
        draw_float(img, flt[0], flt[1], float_state, age)
    return tip


# ------------------------------------------------------------------ shots
def s0(t, p):                                                      # cold open
    tt = min(t, 0.85)
    w = WORLD.render(9 + tt)
    spook(w, 0.25 + tt, ROLL2)
    birds(w, 0.4 + tt, 150, 196)
    BRODY.draw(w, 9 + tt, "brody_pump")
    lift = hop(0.1 + tt, 0, 12, 0.5)
    cal_idle_rod(w, 9 + tt, "cal_react", ang=70, flt=(LAND[0] + 6, LAND[1]), age=tt * 4, lift=lift)
    startle(w, CAL_X + 6, WORLD.bank_y - 150 - lift, tt)
    img = frame(w, WIDE, 0, 9 + tt, shake=3 if t < 0.85 else 0)
    subtitle(img, "GOOOOD MORNING!", 96, 20)
    if t > 0.85:
        img = ImageEnhance.Color(img).enhance(0.3)
        img = ImageEnhance.Brightness(img).enhance(0.78)
        subtitle(img, "10 SECONDS EARLIER", 170, 18)
    return img


def s1(t, p):                                                      # establish: the rising fish
    w = WORLD.render(t)
    fish_roll(w, *ROLL1, (t - 0.25) / 0.9, facing_right=True, water=WATER)
    ring(w, ROLL1[0], ROLL1[1] + 2, t - 0.5, 34, 2.2)
    ring(w, ROLL1[0], ROLL1[1] + 2, t - 0.95, 22, 1.8)
    fish_roll(w, *ROLL2, (t - 1.85) / 0.85, facing_right=True, water=WATER)
    ring(w, ROLL2[0], ROLL2[1] + 2, t - 2.1, 30, 2.0)
    if t < 1.9:                                                    # tiptoe in (slow, careful steps)
        x = 430 - (430 - CAL_X) * min(1, t / 1.9)
        WORLD.place(w, walk("cal", t, 5), x, t, face_left=True)
    else:                                                          # frozen mid-step by the second roll
        lift = hop(t, 2.05, 5, 0.25)
        CAL.draw(w, t, "cal_react" if t > 2.05 else "cal_idle", rod=dict(ang=62), lift=lift)
    return frame(w, WIDE, 0, t)


def s2(t, p):                                                      # medium: "...there. Rising."
    T = 2.8 + t
    w = WORLD.render(T)
    fish_roll(w, *ROLL3, (t - 0.55) / 0.85, facing_right=True, water=WATER)
    ring(w, ROLL3[0], ROLL3[1] + 2, t - 0.8, 26, 1.8)
    talking = speaking(V["there"], t - 0.05) or speaking(V["rising"], t - 1.25)
    face = ("cal_talk_a" if int(t * 9) % 2 else "cal_talk_b") if talking else None
    CAL.draw(w, T, "cal_point", rod=dict(ang=58), talk=face)
    img = frame(w, CAL_MED, p, T)
    subtitle(img, "...there. Rising." if t > 1.1 else "...there.", 46)
    return img


def s3(t, p):                                                      # the cast, the approach
    T = 4.8 + t
    w = WORLD.render(T)
    if t > 1.5:                                                    # the fish slides toward the float
        k = min(1, (t - 1.5) / 1.6)
        fish_shadow(w, 196 + 34 * k, 304 - 2 * k, T, 26, facing_right=True, alpha=int(60 + 60 * k))
    talking = speaking(V["nobody"], t - 1.8) or speaking(V["move"], t - 2.55)
    face = ("cal_talk_a" if int(t * 9) % 2 else "cal_talk_b") if talking else None
    r = CAL.cast_and_drift(w, T, t, LAND, dur=1.3, power=0.55, drift=-3, hold_pose="cal_point", hold_ang=38,
                           talk=face if t > 1.3 else None)
    img = frame(w, WIDE_PUSH, p, T)
    if t > 1.75:
        subtitle(img, "Nobody. Move.", 96, 20)
    return img


def s4(t, p):                                                      # Brody arrives
    T = 8.0 + t
    w = WORLD.render(T)
    flt = (LAND[0] - 3 * (3.2 + t - 1.1), LAND[1])
    SHOUT = 1.15
    if t < SHOUT:
        k = min(1, (t - 0.1) / 1.0)
        fish_shadow(w, 230, 302, T, 26, facing_right=True, alpha=120)
    else:
        spook(w, t - (SHOUT + 0.08), (230, 296))
        birds(w, t - (SHOUT + 0.05), 150, 196)
    if t < 0.85:                                                   # heavy stomping walk
        place_walk(w, "brody", -40 + (BRODY_X + 40) * t / 0.85, T, 9)
    elif t < SHOUT:                                                # stop, big inhale (anticipation)
        BRODY.draw(w, T, "brody_idle", squash_n=0 if t < 0.95 else 3)
    else:
        BRODY.draw(w, T, "brody_pump" if t < SHOUT + 1.3 else "brody_cheer")
    # Cal: flinches at each footstep, then the jump and the slump
    steps = [0.12, 0.33, 0.54, 0.75]
    dx = tremble(t) if any(0 <= t - s < 0.08 for s in steps) else 0
    if t < SHOUT:
        cal_idle_rod(w, T, "cal_point", 38, flt, age=t * 3, dx=dx)
    elif t < SHOUT + 0.55:
        lift = hop(t, SHOUT + 0.03, 14, 0.5)
        cal_idle_rod(w, T, "cal_react", 75, (flt[0] + 5, flt[1]), age=(t - SHOUT) * 12, lift=lift)
        startle(w, CAL_X + 6, WORLD.bank_y - 152 - lift, t - SHOUT)
    else:
        k = min(1, (t - SHOUT - 0.55) / 0.4)
        cal_idle_rod(w, T, "cal_idle", 75 - 62 * k, (flt[0] + 5, flt[1]), age=(t - SHOUT) * 4, slump_n=int(3 * k))
    shouting = SHOUT < t < SHOUT + 1.45
    img = frame(w, WIDE, 0, T, shake=3 if shouting else 0)
    if shouting:
        subtitle(img, "GOOOOD MORNING!", 96, 20)
    return img


def s5(t, p):                                                      # the stare
    T = 10.7 + t
    w = WORLD.render(T)
    rod_down(w, t=T)                                               # float sits there, alone
    BRODY.draw(w, T, "brody_cheer")
    CAL.draw(w, T, "cal_arms_crossed", dx=tremble(t) if 0.7 < t < 0.9 else 0)
    return frame(w, CAL_MED, p, T)


def s6(t, p):                                                      # "...too loud?" / "good morning."
    T = 11.9 + t
    w = WORLD.render(T)
    face = None
    if t < 0.3:
        pose = "brody_react"
    elif t < 1.25:                                                 # "...too loud?" - arms out, unsure
        pose = "brody_talk_b"
        if speaking(V["tooloud"], t - 0.3):
            face = "brody_talk_a" if int(t * 9) % 2 else "brody_talk_b"
        else:
            face = "brody_idle"
    else:                                                          # sheepish shrink + whisper
        pose = "brody_agree"
        if speaking(V["gm"], t - 1.35):
            face = "brody_talk_a" if int(t * 8) % 2 else "brody_idle"
    rod_down(w, t=T)
    BRODY.draw(w, T, pose, squash_n=2 if t > 1.25 else 0, talk=face)
    CAL.draw(w, T, "cal_arms_crossed")
    img = frame(w, BRODY_MED, p, T)
    subtitle(img, "...too loud?" if t < 1.25 else "(good morning.)", 46)
    return img


def s7(t, p):                                                      # button: it rises again
    T = 14.3 + t
    w = WORLD.render(T)
    fish_roll(w, *ROLL_FAR, (t - 0.0) / 0.7, facing_right=True, water=WATER)
    ring(w, ROLL_FAR[0], ROLL_FAR[1] + 2, t - 0.25, 20, 1.6)
    if t < 0.45:
        BRODY.draw(w, T, "brody_idle")
    elif t < 0.7:
        BRODY.draw(w, T, "brody_point", lift=hop(t, 0.45, 6, 0.25))
    else:
        BRODY.draw(w, T, "brody_cheer", squash_n=3)               # big inhale... CUT
    rod_down(w, t=T)
    CAL.draw(w, T, "cal_think" if t > 0.6 else "cal_arms_crossed")
    return frame(w, WIDE, 0, T)


LOGO_IMG = Image.open(LOGO).convert("RGB")
LOGO_BG = LOGO_IMG.getpixel((8, 8))
LOGO_FULL = LOGO_IMG.resize((720, 720), Image.LANCZOS)


def s8(t, p):
    small = Image.new("RGB", (CW, CH), LOGO_BG)
    dd = ImageDraw.Draw(small)
    f = font(20)
    for i, msg in enumerate(["LESS SEARCHING.", "MORE FISHING."]):
        dd.text(((CW - dd.textlength(msg, font=f)) / 2, 326 + i * 26), msg, font=f, fill=CREAM)
    full = small.resize((CW * UP, CH * UP), Image.NEAREST)
    full.paste(LOGO_FULL, ((CW * UP - 720) // 2, 470))
    return full


SHOTS = [Shot(1.2, s0), Shot(2.8, s1), Shot(2.0, s2), Shot(3.2, s3), Shot(2.7, s4),
         Shot(1.2, s5), Shot(2.4, s6), Shot(1.0, s7), Shot(1.0, s8)]
st = np.cumsum([0] + [s.seconds for s in SHOTS])

# ------------------------------------------------------------------ audio
dur = st[-1]
track = river_bed(dur, 0.13)
place(track, V["shout"][int(SR * 0.15): int(SR * 0.95)] * 0.9, 0.02)   # cold-open shout, cut by the freeze
place(track, splash(0.4, 5), 0.25)
t_ = np.arange(int(SR * 0.4)) / SR
place(track, (np.sin(2 * np.pi * (300 * (1 - t_ / 0.4) ** 2) * t_) * 0.25).astype(np.float32), 0.85)  # tape stop
track[int(0.9 * SR): int(1.2 * SR)] *= 0.1
for b in [1.4, 2.0, 3.6, 5.1, 6.9]:
    place(track, bird(3300 + 300 * (b % 1), vol=0.06), b)
place(track, splash(0.12, 61), st[1] + 0.45)                          # the rolls
place(track, splash(0.10, 62), st[1] + 2.0)
place(track, splash(0.09, 63), st[2] + 0.7)
for k in range(6):                                                    # Cal's careful steps
    place(track, thud(0.04, 20 + k), st[1] + 0.1 + k * 0.3)
for i, m in enumerate([62, 65, 69, 72, 69, 65]):                      # quiet tension motif
    place(track, pluck(note(m), 0.8, 0.045), st[1] + 0.3 + i * 0.7)
place(track, V["there"] * 1.2, st[2] + 0.05)
place(track, V["rising"] * 1.2, st[2] + 1.25)
place(track, whoosh(0.3, 0.12), st[3] + 0.45)                         # soft cast
place(track, plop(0.22), st[3] + 1.1)
place(track, V["nobody"] * 1.2, st[3] + 1.8)
place(track, V["move"] * 1.2, st[3] + 2.55)
for k, s in enumerate([0.12, 0.33, 0.54, 0.75]):                      # Brody's boots
    place(track, thud(0.26, 40 + k), st[4] + s)
place(track, whoosh(0.25, 0.10, 3), st[4] + 0.95)                     # inhale
place(track, V["shout"] * 1.0, st[4] + 1.15 - 0.2)
place(track, splash(0.5, 1), st[4] + 1.25)
for k in range(8):                                                    # wings
    place(track, splash(0.06, 9 + k), st[4] + 1.25 + k * 0.06)
mask = (np.arange(len(track)) / SR >= st[5]) & (np.arange(len(track)) / SR < st[6])
track[mask] *= 0.35                                                   # dead air on the stare
place(track, V["tooloud"] * 1.5, st[6] + 0.3)
place(track, V["gm"] * 1.7, st[6] + 1.35)
place(track, splash(0.08, 64), st[7] + 0.2)
place(track, whoosh(0.35, 0.16, 5), st[7] + 0.65)                     # the big inhale - cut
track[int(st[8] * SR): int((st[8] + 0.12) * SR)] *= 0.0
for i, m in enumerate([67, 72, 76, 79]):
    place(track, pluck(note(m), 0.7, 0.1), st[8] + 0.1 + i * 0.1)
fade = int(SR * 0.3)
track[-fade:] *= np.linspace(1, 0, fade)

out = os.path.join(HERE, "previews" if PREVIEW else "", "FW-019_shhh" + ("_preview" if PREVIEW else "") + ".mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
print(out, round(render(SHOTS, out, track, preview=PREVIEW), 1), "s")
