"""FW-019 'Shhh.' - benchmark reel for the rebuilt pipeline (Cal & Brody, dawn).

STORYBOARD (16.6 s)
 S1 WIDE  0.0-3.4  Dawn river, mist drifting, slow pan right. Cal crouched on the bank
                   watching the water. A rise ring spreads. Box (Cal): "...there. Rising."
 S2 CLOSE 3.4-5.0  2x punch-in on Cal, slow push. Box (Cal): "Nobody. Move."
 S3 BOX   5.0-6.5  Off-screen, screen shake. Box (Brody): "GOOOOD MORNING!!!"
 S4 WIDE  6.5-8.3  Brody on the left in his fist-pump pose, '!!'. Fish bolt: splashes and
                   rings where the rise was; birds burst out of the tree line.
 S5 CLOSE 8.3-9.9  Punch-in on Cal, arms crossed. Silence except the river.
 S6 CLOSE 9.9-11.5 Punch-in on Brody, react pose. Box (Brody): "...too loud?"
 S7 WIDE 11.5-14.3 Both on the bank, Brody thinking, Cal arms crossed, empty water.
                   Box (Brody, tiny): "(good morning.)"
 S8 END  14.3-16.6 Official logo + LESS SEARCHING. MORE FISHING.
Fishing accuracy: fish holding near the surface at first light and spooking from loud
noise on the bank is realistic. Audio is all original (pixelstudio helpers).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
from pixelstudio import (CW, CH, UP, SR, CREAM, SALMON, GOLD, Cam, Shot, sprite, put, shadow,
                         dialogue, frame_from_world, dithered_gradient, tint, shade, render,
                         font, LOGO, place, typing, river_bed, bird, splash, pluck, blip, note)

PREVIEW = "--preview" in sys.argv
WW = 420                                   # world width (camera pans across it)
BANK_Y = 384                               # where characters' feet touch the ground
CAL_X, BRODY_X = 300, 136
RISE = (232, 300)
DAWN = (255, 168, 120)

# ---------------------------------------------------------------- static world (built once)
world = dithered_gradient(WW, CH, [(0.0, (22, 30, 62)), (0.22, (70, 60, 108)),
                                   (0.38, (214, 128, 112)), (0.44, (246, 178, 122)),
                                   (0.46, (60, 72, 100)), (0.62, (52, 86, 112)),
                                   (0.78, (32, 54, 74)), (0.80, (44, 38, 34)), (1.0, (24, 20, 18))]).convert("RGBA")
d = ImageDraw.Draw(world, "RGBA")
for r, a in [(46, 40), (30, 70), (16, 140)]:                          # soft sun glow above the hills
    d.ellipse([310 - r, 168 - r, 310 + r, 168 + r], fill=(255, 220, 160, a))
hill = [(0, 214)] + [(x, 196 + 10 * np.sin(x / 47) + 6 * np.sin(x / 13)) for x in range(0, WW + 1, 6)] + [(WW, 214)]
d.polygon(hill, fill=(48, 44, 78))
_t = sprite("env_tree")
tree = shade(tint(_t.crop((0, 0, _t.width, _t.height - 14)), (70, 56, 96), 0.55), 0.45)   # trim the rock at its base
rng = np.random.default_rng(19)
for x in range(-30, WW, 52):                                          # tree line on the far bank
    t = tree.transpose(Image.FLIP_LEFT_RIGHT) if rng.random() < 0.5 else tree
    put(world, t, x + rng.integers(0, 20), 228)
d.rectangle([0, 222, WW, 228], fill=(36, 40, 66))                     # far bank edge
for y in range(229, 296, 4):                                          # faint, irregular tree reflections
    for x in range(0, WW, 12):
        if (x * 7 + y * 3) % 5:
            d.line([x, y, x + 8, y], fill=(30, 40, 66, 20))
for i in range(0, WW, 9):                                             # pebbles along the bank
    y = BANK_Y + 4 + (i * 23) % 60
    d.ellipse([i, y, i + 4 + i % 3, y + 2], fill=(70, 60, 50))
d.line([0, BANK_Y - 6, WW, BANK_Y - 6], fill=(78, 66, 52))             # wet edge highlight
for i in range(0, WW, 3):                                             # gravel texture
    d.point((i, BANK_Y + (i * 37) % 80), fill=(64, 56, 46))
WORLD = world


# ---------------------------------------------------------------- animated layers
from scipy.ndimage import gaussian_filter

_n = gaussian_filter(np.random.default_rng(7).random((90, WW * 2)), (6, 22))
_n = (_n - _n.min()) / (_n.max() - _n.min())
_band = np.exp(-((np.arange(90) - 40) / 22.0) ** 2)[:, None]           # thickest just above the water
MIST = np.clip((_n - 0.35) * 2.2, 0, 1) * _band * 70                  # alpha 0..70


def mist_layer(img, t):
    off = int(t * 5) % WW                                             # drifts slowly downstream
    a = np.roll(MIST, -off, axis=1)[:, :WW]
    layer = np.zeros((90, WW, 4), np.uint8)
    layer[..., :3] = (222, 210, 226)
    layer[..., 3] = a.astype(np.uint8)
    img.alpha_composite(Image.fromarray(layer), (0, 190))


def water_fx(img, t):
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(60):                                               # small glints on the current
        y = 232 + (i * 29) % 140
        x = (i * 61 + t * (8 + (i % 5) * 3)) % WW
        on = (int(t * 4 + i) % 5) != 0                                # glints twinkle
        if on:
            col = (255, 206, 160, 90) if y < 285 else (170, 205, 215, 55)
            d.line([x, y, x + 1 + i % 3, y], fill=col)
    mist_layer(img, t)


REEDS = [(x, 30 + (x * 7) % 26) for x in list(range(0, 70, 6)) + list(range(214, 270, 7))]


def reeds(img, t):
    """Foreground reed silhouettes in the bottom corners (screen space), gently swaying."""
    d = ImageDraw.Draw(img)
    for i, (x, h) in enumerate(REEDS):
        sway = 2.5 * np.sin(t * 1.3 + i)
        d.line([x, CH, x + sway * 0.4, CH - h * 0.6, x + sway, CH - h], fill=(14, 16, 18), width=2)


def ring(img, cx, cy, age, max_r=26):
    if 0 <= age < 1.6:
        r = 3 + age / 1.6 * max_r
        a = int(170 * (1 - age / 1.6))
        ImageDraw.Draw(img, "RGBA").ellipse([cx - r, cy - r / 3, cx + r, cy + r / 3], outline=(240, 230, 220, a))


def lit(name, flip=False):
    s = tint(sprite(name), DAWN, 0.10)
    return s.transpose(Image.FLIP_LEFT_RIGHT) if flip else s


def breathe(t, period=1.6):
    return -1 if (t % period) < period / 2 else 0


def birds(img, t):
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(7):
        x = 90 + k * 34 - t * (30 + k * 6)
        y = 205 - t * (26 + k * 3) + (k % 3) * 5
        flap = int(t * 10 + k) % 2
        d.line([x - 2, y - flap, x, y + 1, x + 2, y - flap], fill=(30, 26, 40))


def scene(t, cal="cal_think", brody=None, rise_at=None, spook_at=None, birds_at=None, exclaim=False):
    img = WORLD.copy()
    water_fx(img, t)
    if rise_at is not None:
        ring(img, *RISE, t - rise_at)
        ring(img, *RISE, t - rise_at - 0.5, 18)
    if spook_at is not None:
        age = t - spook_at
        for k, (dx, dy) in enumerate([(0, 0), (-22, 10), (20, 16)]):
            ring(img, RISE[0] + dx, RISE[1] + dy, age - k * 0.12, 30)
            if 0 < age - k * 0.12 < 0.45:
                sp = sprite("fx_splash").resize((30, 25), Image.NEAREST)
                put(img, sp, RISE[0] + dx, RISE[1] + dy + 4)
    if birds_at is not None and t > birds_at:
        birds(img, t - birds_at)
    if brody:
        shadow(img, BRODY_X, BANK_Y, 40)
        put(img, lit(brody), BRODY_X, BANK_Y + breathe(t, 1.3))
        if exclaim:
            put(img, sprite("fx_exclaim").resize((30, 25), Image.NEAREST), BRODY_X + 26, BANK_Y - 150)
    if cal:
        shadow(img, CAL_X, BANK_Y, 36)
        put(img, lit(cal, flip=True), CAL_X, BANK_Y + breathe(t))
    return img


# ---------------------------------------------------------------- shots
WIDE_PAN = Cam(150, 240, 270, 240)
WIDE = Cam(214, 240)
CAL_CLOSE = Cam(CAL_X - 4, BANK_Y - 92, CAL_X - 4, BANK_Y - 100, zoom=2)
BRODY_CLOSE = Cam(BRODY_X + 4, BANK_Y - 96, zoom=2)


def s1(t, p):
    img = frame_from_world(scene(t, rise_at=1.2), WIDE_PAN, p).convert("RGBA")
    reeds(img, t)
    if t > 1.6:
        dialogue(img, "CAL", "...there. Rising.", t - 1.6, cps=12, portrait_name="cal_neutral")
    return img


def s2(t, p):
    img = frame_from_world(scene(3.4 + t, rise_at=1.2), CAL_CLOSE, p).convert("RGBA")
    reeds(img, 3.4 + t)
    dialogue(img, "CAL", "Nobody. Move.", t - 0.3, cps=10, portrait_name="cal_talk")
    return img


def s3(t, p):
    img = frame_from_world(scene(5.0 + t), WIDE, 0, shake=3).convert("RGBA")
    reeds(img, 5.0 + t)
    dialogue(img, "BRODY", "GOOOOD MORNING!!!", t, cps=26, shake=3, portrait_name="brody_excited")
    return img


def s4(t, p):
    img = frame_from_world(scene(6.5 + t, cal="cal_idle", brody="brody_pump", spook_at=6.6,
                                 birds_at=6.5, exclaim=t < 1.0), WIDE, 0, shake=2 if t < 0.4 else 0).convert("RGBA")
    reeds(img, 6.5 + t)
    return img


def s5(t, p):
    img = frame_from_world(scene(8.3 + t, cal="cal_arms_crossed", brody="brody_pump"),
                           CAL_CLOSE, p).convert("RGBA")
    reeds(img, 8.3 + t)
    return img


def s6(t, p):
    img = frame_from_world(scene(9.9 + t, cal="cal_arms_crossed", brody="brody_react"),
                           BRODY_CLOSE, p).convert("RGBA")
    reeds(img, 9.9 + t)
    dialogue(img, "BRODY", "...too loud?", t - 0.3, cps=9, portrait_name="brody_surprised")
    return img


def s7(t, p):
    img = frame_from_world(scene(11.5 + t, cal="cal_arms_crossed", brody="brody_think"), WIDE, 0).convert("RGBA")
    reeds(img, 11.5 + t)
    if t > 0.9:
        dialogue(img, "BRODY", "(good morning.)", t - 0.9, cps=8, portrait_name="brody_neutral")
    return img


LOGO_IMG = Image.open(LOGO).convert("RGB")
LOGO_BG = LOGO_IMG.getpixel((8, 8))
LOGO_FULL = LOGO_IMG.resize((720, 720), Image.LANCZOS)


def s8(t, p):
    small = Image.new("RGB", (CW, CH), LOGO_BG)
    dd = ImageDraw.Draw(small)
    if t > 0.5:
        msg = "LESS SEARCHING. MORE FISHING."
        dd.text(((CW - dd.textlength(msg, font=font(9))) / 2, 330), msg, font=font(9), fill=CREAM)
    full = small.resize((CW * UP, CH * UP), Image.NEAREST)
    full.paste(LOGO_FULL, ((CW * UP - 720) // 2, 480))
    return full


SHOTS = [Shot(3.4, s1, "S1"), Shot(1.6, s2, "S2"), Shot(1.5, s3, "S3"), Shot(1.8, s4, "S4"),
         Shot(1.6, s5, "S5"), Shot(1.6, s6, "S6"), Shot(2.8, s7, "S7"), Shot(2.3, s8, "S8")]
starts = np.cumsum([0] + [s.seconds for s in SHOTS])

# ---------------------------------------------------------------- audio (original)
dur = starts[-1]
track = river_bed(dur, 0.22)
for b in [0.4, 1.0, 2.3, 3.0, 4.2]:                                   # dawn birds
    place(track, bird(3300 + 200 * (b % 1)), b)
for i, m in enumerate([60, 64, 67, 71, 67, 64]):                      # soft plucked ostinato
    place(track, pluck(note(m), vol=0.07), 0.2 + i * 0.8)
typing(track, starts[0] + 1.6, "...there. Rising.", 12, 520, 0.06)
typing(track, starts[1] + 0.3, "Nobody. Move.", 10, 520, 0.06)
m = (np.arange(len(track)) / SR >= starts[2])                         # brody blows the quiet
track[m] *= 0.5
typing(track, starts[2], "GOOOOD MORNING!!!", 26, 260, 0.35)
for k, f in enumerate([392, 523, 659, 784]):                          # loud fanfare stab
    place(track, blip(f, 0.18, 0.18), starts[2] + 0.05 + k * 0.05)
for k in range(3):
    place(track, splash(0.6, k), starts[3] + 0.1 + k * 0.12)
for k in range(5):                                                    # wing flaps
    place(track, splash(0.15, 9 + k), starts[3] + 0.05 + k * 0.08)
t_ = np.arange(len(track)) / SR                                       # dead air on Cal's stare
track[(t_ >= starts[4]) & (t_ < starts[5])] *= 0.35
typing(track, starts[5] + 0.3, "...too loud?", 9, 300, 0.12)
typing(track, starts[6] + 0.9, "(good morning.)", 8, 300, 0.035)
for i, m_ in enumerate([67, 72, 76, 79]):                             # end-card signature
    place(track, pluck(note(m_), 0.9, 0.12), starts[7] + 0.4 + i * 0.12)
fade = int(SR * 0.6)
track[-fade:] *= np.linspace(1, 0, fade)

out = os.path.join(os.path.dirname(__file__), "previews" if PREVIEW else "", "FW-019_shhh" + ("_preview" if PREVIEW else "") + ".mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
secs = render(SHOTS, out, track, preview=PREVIEW)
print(out, round(secs, 1), "s")
