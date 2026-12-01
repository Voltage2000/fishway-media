"""FW-CREW 'Join the First Crew' - community recruitment reel (~18 s). Not a horror piece.

STORYBOARD
 S1 0.0-3.0   Dawn on an Ontario river: fog, riffle, boulder seam, a steelhead rolls, birds.
              Slow pan. Text: ONTARIO ANGLERS. / WE'RE LOOKING FOR YOU.
 S2 3.0-5.6   Glassy pool, grass bank: Cal checks his rig (float swinging), then casts.
 S3 5.6-8.0   Riffle run, day: Brody wading, a big overhead cast, float lands and drifts.
              Narration (S2-S3): "We're building fishing gear, and we want real anglers to help shape it."
 S4 8.0-12.0  Golden dusk: Cal standing in the river, float drifting the seam, mist, birds. Slow drift.
              Narration: "You don't need thousands of followers. Just a passion for fishing."
              Text: REAL ANGLERS. / REAL FEEDBACK.
 S5 12.0-18.0 End card: official logo over animated pixel waves in the logo's colours.
              JOIN THE FIRST CREW. / FOLLOW @FISHWAYGEAR / COMMENT "CREW" / WE'LL BE IN TOUCH.
              CTA fully visible from 12.6 s (5.4 s on screen).
Rules kept: one 270x480 canvas at exact 4x everywhere (no zoom cuts), master-sheet sprites only,
official logo unmodified, one CTA, no promises of free product / sponsorship.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from pixelstudio import (CW, CH, UP, SR, CREAM, GOLD, Cam, Shot, frame_from_world, render, font, LOGO, BAYER,
                         place, river_bed, bird, splash, pluck, note, load_voice)
from envlib import RiverWorld, birds, ring
from actlib import Angler, fish_roll, draw_line, draw_float, whoosh, plop

PREVIEW = "--preview" in sys.argv
LIB = os.path.join(HERE, "..", "library")
NARR = load_voice(os.path.join(LIB, "voices", "narrator_first_crew.mp3"))

# three places, three times of day
DAWN = RiverWorld(470, "dawn", seed=31, horizon=214, bank_y=444, water="riffle", far="cedars",
                  boulders=[(250, 300, 6), (90, 268, 4), (380, 330, 7)], weather="fog")
POOL = RiverWorld(420, "dawn", seed=19, horizon=206, bank_y=392, water="glassy", bank="grass", far="cedars",
                  props=[("env_tree", 356, 394, False), ("env_log", 4, 404, False)])
RUN = RiverWorld(420, "day", seed=20, horizon=236, bank_y=394, water="riffle", far="hills",
                 boulders=[(326, 298, 6), (60, 262, 4)])
DUSK = RiverWorld(470, "dusk", seed=33, horizon=226, bank_y=410, water="riffle", far="pines",
                  boulders=[(330, 300, 7), (120, 262, 4)])


def headline(img, lines, y, size=24, colour=CREAM, k=1.0, plate=True):
    """Big mobile-first headline. k (0..1) = reveal: slides up 6 px and fades in."""
    if k <= 0:
        return
    layer = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(layer, "RGBA")
    while max(d.textlength(t_, font=font(size)) for t_, _ in lines) > CW - 40 and size > 12:
        size -= 1                                                # auto-fit inside the 9:16 safe width
    f = font(size)
    yy = y + int((1 - k) * 6)
    for i, (txt, col) in enumerate(lines):
        w = d.textlength(txt, font=f)
        x = (CW - w) / 2
        ty = yy + i * (size + 10)
        if plate:
            d.rectangle([x - 8, ty - 5, x + w + 8, ty + size + 5], fill=(8, 12, 18, 175))
        for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            d.text((x + ox, ty + oy), txt, font=f, fill=(8, 12, 18, 255))
        d.text((x, ty), txt, font=f, fill=(col or colour) + (255,))
    a = np.array(layer)
    a[..., 3] = (a[..., 3] * min(1, k)).astype(np.uint8)
    img.alpha_composite(Image.fromarray(a))


def caption(img, text, k=1.0, y0=88):
    """Narration caption, lower third (readable with the sound off)."""
    if k <= 0:
        return
    d = ImageDraw.Draw(img, "RGBA")
    f = font(14)
    words, lines, cur = text.split(), [], ""
    for wd in words:
        if d.textlength((cur + " " + wd).strip(), font=f) > CW - 50:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    lines.append(cur)
    y = y0                                                       # top area: clear of Instagram's caption/buttons
    for i, ln in enumerate(lines):
        w = d.textlength(ln, font=f)
        x = (CW - w) / 2
        d.rectangle([x - 6, y + i * 19 - 3, x + w + 6, y + i * 19 + 16], fill=(8, 12, 18, int(190 * k)))
        d.text((x, y + i * 19), ln, font=f, fill=CREAM + (int(255 * k),))


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def fg(world, img, t, cam_x):
    world.foreground(img, t, cam_x=cam_x)


# ------------------------------------------------------------------ shots
S1 = Cam(150, 240, 320, 240)


def s1(t, p):
    w = DAWN.render(t)
    fish_roll(w, 300, 312, (t - 1.1) / 0.9, facing_right=True, water=DAWN.p["water"])
    ring(w, 300, 314, t - 1.4, 30, 2.0)
    birds(w, t * 0.7, 420, 190, n=7)
    cx, _ = S1.at(p)
    img = frame_from_world(w, S1, p).convert("RGBA")
    fg(DAWN, img, t, cx)
    headline(img, [("ONTARIO ANGLERS.", CREAM)], 96, 24, k=ease((t - 0.25) / 0.4))
    headline(img, [("WE'RE LOOKING FOR YOU.", GOLD)], 132, 19, k=ease((t - 1.0) / 0.4))
    return img


S2 = Cam(260, 240, 236, 240)
CAL_POOL = Angler("cal", POOL, 300, facing_left=True)


def s2(t, p):                                                    # Cal checks his rig, then casts
    T = 4 + t
    w = POOL.render(T)
    if t < 0.9:                                                  # rod up, float swinging under the tip
        tip = CAL_POOL.draw(w, T, "cal_think", rod=dict(ang=96))
        sw = np.sin(t * 7) * 5
        f = (tip[0] + sw, tip[1] + 20)
        draw_line(w, tip, f, sag=0)
        draw_float(w, f[0], f[1] + 6, "air")
    else:
        CAL_POOL.cast_and_drift(w, T, t - 0.9, (196, 300), dur=1.3, power=0.8, drift=-3,
                                hold_pose="cal_point", hold_ang=38)
    cx, _ = S2.at(p)
    img = frame_from_world(w, S2, p).convert("RGBA")
    fg(POOL, img, T, cx)
    caption(img, "We're building fishing gear,", ease((t - 0.25) / 0.2))
    return img


S3 = Cam(170, 240, 196, 240)
BRODY_RUN = Angler("brody", RUN, 176, y=362, rod_len=104)


def s3(t, p):                                                    # Brody wading, big cast
    T = 9 + t
    w = RUN.render(T)
    BRODY_RUN.cast_and_drift(w, T, t + 0.05, (290, 288), dur=1.15, power=1.0, drift=-14,
                             hold_pose="brody_point", hold_ang=40, wade=334)
    cx, _ = S3.at(p)
    img = frame_from_world(w, S3, p).convert("RGBA")
    fg(RUN, img, T, cx)
    caption(img, "and we want real anglers to help shape it.")
    return img


S4 = Cam(190, 240, 228, 240)
CAL_DUSK = Angler("cal", DUSK, 200, y=372, rod_len=100)


def s4(t, p):                                                    # angler standing in the river
    T = 14 + t
    w = DUSK.render(T)
    birds(w, 1.2 + t * 0.5, 160, 200, n=9)
    k = t / 4.0
    flt = (330 - 40 * k, 292)
    tip = CAL_DUSK.draw(w, T, "cal_point", rod=dict(ang=34 + np.sin(T * 1.3)), wade=346)
    draw_line(w, tip, (flt[0], flt[1] - 4), sag=12)
    draw_float(w, *flt, "drift", T)
    cx, _ = S4.at(p)
    img = frame_from_world(w, S4, p).convert("RGBA")
    fg(DUSK, img, T, cx)
    headline(img, [("REAL ANGLERS.", CREAM), ("REAL FEEDBACK.", GOLD)], 92, 24, k=ease((t - 0.6) / 0.4))
    caption(img, "You don't need thousands of followers. Just a passion for fishing.", ease(t / 0.2), y0=164)
    if t > 3.6:                                                  # dip toward the end card colour
        bg = Image.new("RGBA", img.size, LOGO_BG + (255,))
        img = Image.blend(img, bg, ease((t - 3.6) / 0.4))
    return img


LOGO_IMG = Image.open(LOGO).convert("RGB")
LOGO_BG = LOGO_IMG.getpixel((8, 8))
LOGO_FULL = LOGO_IMG.resize((640, 640), Image.LANCZOS)
WAVE_COLS = [(64, 112, 138), (92, 140, 160), (120, 132, 76), (150, 160, 96)]   # logo blue + olive


def waves(img, t, y0=382):
    """Animated pixel river band in the logo's colours (Bayer-dithered, flowing left)."""
    a = np.array(img).astype(np.float32)
    h = CH - y0
    yy, xx = np.mgrid[0:h, 0:CW]
    band = (yy / h)
    phase = np.sin(xx * 0.07 + t * 2.0 + yy * 0.25) * 0.5 + np.sin(xx * 0.023 - t * 1.1) * 0.5
    v = band * 0.85 + phase * 0.18
    thr = np.tile(BAYER, (h // 4 + 1, CW // 4 + 1))[:h, :CW]
    idx = np.clip(np.floor(v * 4 + thr - 0.5), -1, 3).astype(int)
    for i, c in enumerate(WAVE_COLS):
        m = idx == i
        a[y0:][m, :3] = c
    crest = (np.abs(np.sin(xx * 0.07 + t * 2.0 + yy * 0.25)) > 0.985) & (yy % 9 == 0)
    a[y0:][crest, :3] = (226, 232, 222)
    return Image.fromarray(a.astype(np.uint8))


def s5(t, p):
    small = Image.new("RGBA", (CW, CH), LOGO_BG + (255,))
    small = waves(small, t)
    headline(small, [("JOIN THE FIRST CREW.", GOLD)], 212, 23, k=ease((t - 0.15) / 0.35), plate=False)
    d = ImageDraw.Draw(small)
    f = font(20)
    k = ease((t - 0.45) / 0.3)
    lines = [("FOLLOW @FISHWAYGEAR", CREAM), ('COMMENT "CREW"', CREAM)]
    for i, (txt, col) in enumerate(lines):
        w = d.textlength(txt, font=f)
        y = 256 + i * 34 + int((1 - k) * 6)
        if k > 0:
            d.rectangle([(CW - w) / 2 - 8, y - 4, (CW + w) / 2 + 8, y + 25], outline=col + (int(200 * k),))
            d.text(((CW - w) / 2, y), txt, font=f, fill=col + (int(255 * k),))
    k2 = ease((t - 0.7) / 0.3)
    f2 = font(15)
    msg = "WE'LL BE IN TOUCH."
    if k2 > 0:
        d.text(((CW - d.textlength(msg, font=f2)) / 2, 334), msg, font=f2, fill=(200, 196, 184, int(255 * k2)))
    full = small.convert("RGB").resize((CW * UP, CH * UP), Image.NEAREST)
    lk = ease(t / 0.35)
    logo = Image.blend(Image.new("RGB", LOGO_FULL.size, LOGO_BG), LOGO_FULL, lk)
    full.paste(logo, ((CW * UP - 640) // 2, 150 - int((1 - lk) * 16)))
    return full


SHOTS = [Shot(3.0, s1), Shot(2.6, s2), Shot(2.4, s3), Shot(4.0, s4), Shot(6.0, s5)]
st = np.cumsum([0] + [s.seconds for s in SHOTS])

# ------------------------------------------------------------------ audio (narration-first mix)
dur = st[-1]
track = river_bed(dur, 0.10)
amb = np.ones(len(track), np.float32)
amb[int(st[4] * SR):] = np.linspace(1, 0.35, len(track) - int(st[4] * SR))      # river fades under the end card
track *= amb


def pad(chord, at, length, vol=0.035):
    t = np.arange(int(SR * length)) / SR
    env = np.minimum(1, t / 0.8) * np.minimum(1, (length - t) / 1.0)
    x = sum(np.sin(2 * np.pi * note(m) * t) + 0.3 * np.sin(2 * np.pi * note(m) * 2.003 * t) for m in chord)
    place(track, (x * env * vol).astype(np.float32), at)


for i, ch in enumerate([[50, 57, 62, 66], [47, 54, 59, 62], [43, 50, 55, 59], [45, 52, 57, 61],
                        [50, 57, 62, 66], [43, 50, 55, 62]]):                        # slow, warm D-major pads
    pad(ch, i * 3.0, 3.6)
for i, m in enumerate([74, 78, 81, 78, 76, 74, 73, 74]):                            # sparse plucked melody
    place(track, pluck(note(m), 1.2, 0.03), 0.6 + i * 1.5)
for b in [0.8, 1.9, 9.6, 10.4]:
    place(track, bird(3200 + 250 * (b % 1), vol=0.04), b)
place(track, splash(0.08, 61), 1.4)
place(track, whoosh(0.3, 0.08), st[1] + 0.9 + 0.45)
place(track, plop(0.14), st[1] + 0.9 + 1.1)
place(track, whoosh(0.3, 0.10, 3), st[2] + 0.35)
place(track, plop(0.15), st[2] + 0.95)
for i, m in enumerate([62, 66, 69, 74]):                                             # end-card signature
    place(track, pluck(note(m), 1.4, 0.07), st[4] + 0.1 + i * 0.12)

# narration: line 1 across S2-S3, line 2 in S4 (split at the pause)
env = np.convolve(np.abs(NARR), np.ones(2205) / 2205, "same")
quiet = env < 0.012
mid = len(NARR) // 2
gaps = [i for i in range(int(len(NARR) * 0.3), int(len(NARR) * 0.7)) if quiet[i]]
cut = int(np.median(gaps)) if gaps else mid
L1, L2 = NARR[:cut], NARR[cut:]
L2 = L2[np.argmax(np.abs(L2) > 0.01):]
place(track, L1 * 1.0, st[1] + 0.25)
place(track, L2 * 1.0, st[3] + 0.1)
print("narration lines:", round(len(L1) / SR, 2), round(len(L2) / SR, 2), "s")

out = os.path.join(HERE, "previews" if PREVIEW else "", "FW-CREW_first_crew" + ("_preview" if PREVIEW else "") + ".mp4")
os.makedirs(os.path.dirname(out), exist_ok=True)
print(out, round(render(SHOTS, out, track, preview=PREVIEW), 1), "s")
