"""FW-021 'Fishing is boring' - visual comedy, 13.8 s loop. Cal & Brody, no dialogue.

STORYBOARD
 S1 HOOK     0.0-2.0  Big text "Fishing is boring." Cal and Brody stand on the gravel bank, centerpin
                      rods out, floats trotting down the seam. Nothing happens. River only.
 S2 REBUTTAL 2.0-3.0  Text: "You just haven't fished with us." Music hits; Brody's eyebrows-up grin + fist pump.
 S3 CHAOS    3.0-10.0 (quick cuts, ~0.7-1.1 s each)
     a  Brody's big cast sails straight into the overhanging cedar. Snag. Leaves fall.
     b  Cal (2x medium): disbelief.
     c  Brody yanks it free - his line whips across Cal's. Both rods bent at each other, a bird's nest.
     d  Brody, untangling in the shallows, nearly goes over: arms windmilling, splashes.
     e  Cal laughing; Brody straightens his pack, "nothing happened".
     f  Close on Cal's float... it dips... GONE.
     g  Both explode: "!!!" - Cal grabs the rod, Brody hops.
 S4 PAYOFF   10.0-13.8
     a  Cal fights: rod bent to the fish, the steelhead jumps. Brody scrambles along the bank.
     b  Brody wades in and nets it.
     c  Cal holds the steelhead low over the water, both celebrating.
     -> hard cut to frame 1 (the quiet opening): loop.
Fishing accuracy: 13 ft centerpin float rods (long, slender, cork handles, drum reel under the rod
near the butt), balsa float trotted downstream WITH the current (current flows left), rod bend follows
line tension, a bright Great Lakes steelhead ~ 28 in, netted and held low over the water.
New supporting assets (this file): centerpin rod + reel, overhanging cedar branch with snag, line
tangle, landing net. Characters are only the Master Sprite Sheet V2 sprites (never redrawn).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
from pixelstudio import (CW, CH, SR, CREAM, Cam, Shot, sprite, frame_from_world, render, font, place,
                         river_bed, splash, pluck, note, subtitle)
from envlib import RiverWorld, Steelhead, ring, sway
import actlib as AL
from actlib import (Angler, cast, flight_pos, draw_line, draw_float, rod_points, thrash, hop, tremble, bob,
                    startle, whoosh, plop, drag, ratchet, thud, ROD_DARK, ROD_LIT, CORK)

PREVIEW = "--preview" in sys.argv
NO_MUSIC = "--no-music" in sys.argv
LIB = os.path.join(HERE, "..", "library")
ANIM = os.path.join(LIB, "characters/anim")
WALK = [Image.open(os.path.join(ANIM, f"brody_walk_{i}.png")).convert("RGBA") for i in range(4)]

# ------------------------------------------------------------------ the place (new composition:
# late-fall day, gravel bar, cedar far bank, a cedar leaning over the run on the right)
W = RiverWorld(420, "day", seed=21, horizon=226, bank_y=402, water="riffle", bank="gravel", far="cedars",
               boulders=[(248, 300, 5), (120, 268, 3)])
CAL_X, BRODY_X = 96, 176
FLOAT_Y = 318
WIDE = Cam(168, 240)
PIN = 214                                               # rod length in game px (~13 ft next to the sprites)


# ------------------------------------------------------------------ new asset: centerpin rod
def draw_pin_rod(img, hx, hy, ang, sgn, L=PIN, bend=0.0):
    """Long float rod with a centerpin: cork handle running past the hand, the drum reel
    hanging under the rod near the butt, many small guides, tapered blank."""
    pts = rod_points(hx, hy, ang, sgn, L, bend, butt=22, n=16)
    d = ImageDraw.Draw(img, "RGBA")
    d.line(pts[:3], fill=CORK, width=2)                                     # long cork handle
    d.line(pts[2:9], fill=ROD_DARK, width=2)
    d.line(pts[8:], fill=ROD_DARK, width=1)
    d.line([(p[0], p[1] - 1) for p in pts[2:8]], fill=ROD_LIT, width=1)
    for k in range(3, 16, 2):                                               # guides
        d.point(pts[k], fill=(206, 210, 214, 255))
    bx, by = pts[0]
    a = np.radians(ang)
    rx = (bx + hx) / 2 + np.sin(a) * 6 * (1 if sgn > 0 else -1) * 0
    ry = (by + hy) / 2 + 6                                                  # drum below the rod
    d.ellipse([rx - 6, ry - 6, rx + 6, ry + 6], fill=(150, 156, 162, 255), outline=(26, 28, 32, 255))
    d.ellipse([rx - 3, ry - 3, rx + 3, ry + 3], outline=(96, 102, 110, 255))
    d.point((rx, ry), fill=(40, 42, 46, 255))
    for k in range(6):                                                      # ported face
        t_ = k * np.pi / 3
        d.point((rx + np.cos(t_) * 4.5, ry + np.sin(t_) * 4.5), fill=(70, 74, 80, 255))
    d.point((rx + 4, ry - 1), fill=(20, 20, 22, 255))                       # handle knobs
    d.point((rx - 4, ry + 1), fill=(20, 20, 22, 255))
    return pts[-1]


AL.draw_rod = draw_pin_rod                                                  # Angler draws pins in this reel


def anglers():
    return Angler("cal", W, CAL_X, rod_len=PIN), Angler("brody", W, BRODY_X, rod_len=PIN)


# ------------------------------------------------------------------ new asset: the cedar over the water
def _cedar():
    """A white cedar on the near bank leaning out over the run: a thick trunk and dense, layered
    sprays (dark base, mid tone, sunlit top, ragged dithered edges), plus a long low branch
    reaching over the water - that's where the cast ends up."""
    w, h = 176, 312
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(4)
    trunk = [(156, h), (152, 240), (144, 160), (130, 92), (112, 30)]
    d.line(trunk, fill=(52, 40, 34, 255), width=11)
    d.line([(p[0] + 4, p[1]) for p in trunk], fill=(96, 78, 62, 255), width=2)
    for y in range(40, h, 9):                                           # bark
        x = np.interp(y, [p[1] for p in trunk[::-1]], [p[0] for p in trunk[::-1]])
        d.line([(x - 4, y), (x + 1, y + 3)], fill=(36, 28, 24, 255))
    branch = [(140, 128), (104, 118), (66, 110), (30, 104), (4, 106)]
    d.line(branch, fill=(52, 40, 34, 255), width=5)
    d.line([(p[0], p[1] - 2) for p in branch], fill=(96, 78, 62, 255), width=1)
    DARK, MID, LIT = (28, 62, 44, 255), (46, 92, 58, 255), (92, 140, 80, 255)
    clusters = [(112, 34, 30, 16), (138, 66, 34, 18), (96, 72, 26, 14), (64, 100, 26, 12), (30, 96, 22, 11),
                (8, 98, 14, 8), (150, 120, 26, 14), (158, 176, 20, 12), (126, 12, 18, 10)]
    for cx, cy, rx, ry in clusters:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=DARK)
        d.ellipse([cx - rx * 0.8, cy - ry * 1.05, cx + rx * 0.7, cy + ry * 0.35], fill=MID)
        d.ellipse([cx - rx * 0.55, cy - ry * 1.0, cx + rx * 0.3, cy - ry * 0.35], fill=LIT)
    a = np.array(img)
    al = a[..., 3] > 0
    edge = al & ~(np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1))
    bite = edge & (rng.random(al.shape) < 0.45)
    a[bite, 3] = 0                                                      # ragged spray edges
    tuft = (np.roll(edge, -1, 0)) & ~al & (rng.random(al.shape) < 0.25)
    a[tuft] = DARK
    for _ in range(500):                                                # needle texture
        y, x = rng.integers(0, h), rng.integers(0, w)
        if a[y, x, 3] and tuple(a[y, x]) != (52, 40, 34, 255):
            a[y, x, :3] = np.clip(a[y, x, :3] * rng.choice([0.75, 1.25]), 0, 255)
    return Image.fromarray(a)


CEDAR = _cedar()
CEDAR_X, CEDAR_Y = 150, 402 - 312                                           # world position (top-left)
SNAG = (CEDAR_X + 30, CEDAR_Y + 104)                                        # where the float ends up


def put_cedar(img, t, shake=0.0):
    s = sway(CEDAR, t, amp=0.8 + shake * 3, speed=1.2 + shake * 12)
    img.alpha_composite(W.grade(s), (CEDAR_X, CEDAR_Y))


def leaves(img, t0, t, n=10):
    """Leaves shaken loose, fluttering down."""
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(9)
    age = t - t0
    if age < 0:
        return
    for k in range(n):
        x0, y0 = SNAG[0] + rng.uniform(-30, 30), SNAG[1] + rng.uniform(-20, 0)
        x = x0 + np.sin(age * 5 + k) * 5 - age * 6
        y = y0 + age * (26 + k * 2)
        if y < FLOAT_Y + 10:
            d.rectangle([x, y, x + 1, y], fill=(170, 120, 54, 255) if k % 2 else (196, 150, 70, 255))


# ------------------------------------------------------------------ new asset: tangle + net
def tangle(img, a, b, cx, cy, t):
    """Two lines meeting in a bird's nest of loops."""
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(int(t * 8))
    for tip in (a, b):
        d.line([tip, (cx, cy)], fill=AL.LINE, width=1)
    for k in range(9):
        r = rng.uniform(3, 8)
        ox, oy = rng.uniform(-4, 4), rng.uniform(-4, 4)
        d.ellipse([cx + ox - r, cy + oy - r * 0.7, cx + ox + r, cy + oy + r * 0.7], outline=AL.LINE)


def net(img, hx, hy, cx, cy, fish=False, t=0):
    """Landing net: handle from the hand, hoop, mesh bag (with the fish in it)."""
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(hx, hy), (cx, cy)], fill=(40, 36, 34, 255), width=2)
    d.ellipse([cx - 28, cy - 7, cx + 28, cy + 7], outline=(30, 30, 32, 255), width=2)
    for k in range(-26, 27, 5):
        d.line([(cx + k, cy), (cx + k * 0.6, cy + 22)], fill=(200, 204, 196, 170))
    for k in range(5, 23, 5):
        w = 27 - k * 0.5
        d.line([(cx - w, cy + k), (cx + w, cy + k)], fill=(200, 204, 196, 140))
    if fish:
        f = Steelhead.frame(bend=int(np.sign(np.sin(t * 20))))
        img.alpha_composite(W.grade(f), (int(cx - 25), int(cy - 2)))


# ------------------------------------------------------------------ the quiet scene (also the loop point)
def drift_x(x0, t):
    return x0 - 7.0 * t                                                     # floats trot left with the current


def quiet(t, img=None, brody_pose="brody_idle", cal_pose="cal_idle", brody_lift=0):
    cal, brody = anglers()
    img = W.render(t) if img is None else img
    put_cedar(img, t)
    for a, pose, x0, lift in ((cal, cal_pose, 214, 0), (brody, brody_pose, 290, brody_lift)):
        tip = a.draw(img, t, pose, rod=dict(ang=34, bend=0.05), slump_n=bob(t + x0, 1.6, 1), lift=lift)
        fx = drift_x(x0, (t % 6))
        draw_line(img, tip, (fx, FLOAT_Y - 4), sag=12)
        draw_float(img, fx, FLOAT_Y, "drift", t)
    return img


def frame(img, cam, p, t, shake=0, fg=True):
    out = frame_from_world(img, cam, p, shake=shake).convert("RGBA")
    if cam.zoom == 1 and fg:
        W.foreground(out, t)
    return out


TXT_Y = 64


def big(out, lines, size):
    for i, ln in enumerate(lines):
        subtitle(out, ln, TXT_Y + i * (size + 12), size)


def s1(t, p):                                                               # 2.0
    out = frame(quiet(t), WIDE, 0, t)
    big(out, ["Fishing is", "boring."], 28)
    return out


def s2(t, p):                                                               # 1.0
    T = 2.0 + t
    lift = hop(t, 0.35, 6, 0.3)
    out = frame(quiet(T, brody_pose="brody_pump" if t > 0.3 else "brody_idle", brody_lift=lift), WIDE, 0, T)
    big(out, ["You just haven't", "fished with us."], 22)
    return out


# ------------------------------------------------------------------ the chaos
def c_cast(t, p):                                                           # 1.1 into the tree
    T = 3.0 + t
    cal, brody = anglers()
    img = W.render(T)
    snagged = t > 0.62
    put_cedar(img, T, shake=max(0, 1 - (t - 0.62) * 2.5) if snagged else 0)
    cal.draw(img, T, "cal_idle", rod=dict(ang=34, bend=0.05))
    st = cast("brody", t, dur=0.75, power=1.0)
    if not snagged:
        r = brody.cast_and_drift(img, T, t, SNAG, dur=0.75, power=1.0, drift=0, hold_pose="brody_point")
    else:
        tip = brody.draw(img, T, "brody_react", rod=dict(ang=40, bend=-0.25))     # pulling, it won't come
        draw_line(img, tip, SNAG, sag=0)
        draw_float(img, SNAG[0], SNAG[1] + 8, "air")
        leaves(img, 3.62, T)
    out = frame(img, WIDE, 0, T, shake=1 if 0.62 < t < 0.8 else 0)
    return out


def c_snag(t, p):                                                           # 0.6 insert: stuck in the cedar
    T = 3.7 + t
    cal, brody = anglers()
    img = W.render(T)
    put_cedar(img, T, shake=max(0.0, 0.8 - t * 1.2))
    tug = np.sin(t * 22) * 3
    tip = brody.draw(img, T, "brody_react", rod=dict(ang=44 + tug, bend=-0.3))
    draw_line(img, tip, SNAG, sag=0)
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(5):                                                      # line wrapped round the branch
        d.arc([SNAG[0] - 4 - k, SNAG[1] - 3, SNAG[0] + 4 + k, SNAG[1] + 3 + k], 200, 520, fill=AL.LINE)
    draw_float(img, SNAG[0] + 1, SNAG[1] + 14 + int(abs(tug)), "air")
    leaves(img, 3.62, T, 16)
    return frame(img, Cam(SNAG[0] - 4, SNAG[1] + 34, zoom=2), 0, T, fg=False)


CAL_MED = Cam(CAL_X + 6, W.bank_y - 82, zoom=2)


def c_cal(t, p):                                                            # 0.7 disbelief
    T = 4.1 + t
    cal, brody = anglers()
    img = W.render(T)
    put_cedar(img, T)
    cal.draw(img, T, "cal_react", rod=dict(ang=34, bend=0.05), lift=hop(t, 0.05, 3, 0.2))
    tip = brody.draw(img, T, "brody_react", rod=dict(ang=40, bend=-0.25))
    draw_line(img, tip, SNAG, sag=0)
    return frame(img, CAL_MED, 0, T)


def c_tangle(t, p):                                                         # 1.1 the yank and the bird's nest
    T = 4.8 + t
    cal, brody = anglers()
    img = W.render(T)
    put_cedar(img, T, shake=0.6 if t < 0.25 else 0)
    if t < 0.25:                                                            # yank: rod swings back over Cal
        k = t / 0.25
        tipb = brody.draw(img, T, "brody_cheer", rod=dict(ang=40 + 80 * k, bend=-0.2))
        tipc = cal.draw(img, T, "cal_idle", rod=dict(ang=34, bend=0.05))
        fl = flight_pos(SNAG, (150, 250), k, arc=-20)
        draw_line(img, tipb, fl, sag=-6)
        draw_float(img, fl[0], fl[1], "air")
        draw_line(img, tipc, (drift_x(214, 4.8), FLOAT_Y - 4), sag=12)
    else:                                                                   # both rods bent at each other
        k = (t - 0.25)
        wob = np.sin(k * 18) * 4
        tipc = cal.draw(img, T, "cal_react", rod=dict(ang=56 + wob, bend=0.35))
        tipb = brody.draw(img, T, "brody_react", rod=dict(ang=70 - wob, bend=0.4), dx=tremble(T))
        kx, ky = 150 + np.sin(k * 9) * 2, 214                             # the bird's nest, right above their heads
        tangle(img, tipc, tipb, kx, ky, T)
        return frame(img, Cam(150, 262, zoom=2), 0, T)
    return frame(img, WIDE, 0, T)


def c_slip(t, p):                                                           # 1.1 nearly goes over in the shallows
    T = 5.9 + t
    cal, brody = anglers()
    img = W.render(T)
    put_cedar(img, T)
    cal.draw(img, T, "cal_idle", rod=dict(ang=34, bend=0.05))
    wx, wl, feet = 214, 372, 392                                           # shin-deep at the edge of the run
    k = t / 1.1
    windmill = ["brody_cheer", "brody_react", "brody_pump", "brody_react"][int(t * 9) % 4] if k < 0.75 else "brody_agree"
    dx = (np.sin(t * 14) * 7) * (1 - k) + 0
    lift = int(abs(np.sin(t * 9)) * 4) if k < 0.75 else 0
    spr = Angler("brody", W, 0).body(windmill)
    W.place_wading(img, spr, wx + dx, T, wl, feet - lift)
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(int(t * 20))
    if k < 0.8:                                                             # flailing splashes
        for _ in range(22):
            a = rng.uniform(0.2, np.pi - 0.2)
            r = rng.uniform(4, 22)
            d.point((wx + dx + np.cos(a) * r * 1.6, wl - np.sin(a) * r), fill=(236, 244, 250, 230))
    return frame(img, WIDE, 0, T)


def c_laugh(t, p):                                                          # 0.9 Cal laughs, Brody composes himself
    T = 7.0 + t
    cal, brody = anglers()
    img = W.render(T)
    put_cedar(img, T)
    cal.draw(img, T, "cal_laugh", lift=int(abs(np.sin(t * 16)) * 2))
    W.place_wading(img, sprite("brody_pack_adjust"), 214, T, 372, 392)
    return frame(img, Cam(150, W.bank_y - 96, zoom=2), 0, T)


FLOAT_MED = Cam(150, FLOAT_Y - 10, zoom=2)


def c_float(t, p):                                                          # 0.8 ...dip... GONE
    T = 7.9 + t
    cal, brody = anglers()
    img = W.render(T)
    tip = cal.draw(img, T, "cal_idle", rod=dict(ang=34, bend=0.05 if t < 0.45 else 0.3))
    fx = 160 - 7 * t
    state = "drift" if t < 0.3 else ("dip" if t < 0.45 else "gone")
    draw_line(img, tip, (fx, FLOAT_Y - 4 if t < 0.45 else FLOAT_Y + 2), sag=12 if t < 0.45 else 0)
    draw_float(img, fx, FLOAT_Y, state, max(0, t - 0.45) if state == "gone" else T)
    if state == "gone":
        ring(img, fx, FLOAT_Y + 1, t - 0.45, 18, 0.6)
    return frame(img, FLOAT_MED, 0, T)


def c_panic(t, p):                                                          # 1.2 both explode
    T = 8.7 + t
    cal, brody = anglers()
    img = W.render(T)
    put_cedar(img, T)
    fish = (170 - 20 * t, FLOAT_Y + 2)
    lift_c = hop(t, 0.0, 10, 0.35)
    tip = cal.draw(img, T, "cal_excited" if t < 0.45 else "cal_point",
                   rod=dict(ang=60 + 20 * min(1, t * 3), bend=0.75), lift=lift_c)
    draw_line(img, tip, fish, sag=0)
    thrash(img, *fish, T, 0.8)
    W.place_wading(img, sprite("brody_react"), 214, T, 372, 392 - hop(t, 0.0, 10, 0.4))
    startle(img, CAL_X + 4, W.bank_y - 160 - lift_c, t)
    startle(img, 214, 392 - 160, t)
    return frame(img, WIDE, 0, T, shake=2 if t < 0.4 else 0)


# ------------------------------------------------------------------ the payoff
def p_fight(t, p):                                                          # 1.4 Cal fights, Brody scrambles
    T = 9.9 + t
    cal = Angler("cal", W, CAL_X, rod_len=PIN)
    img = W.render(T)
    put_cedar(img, T)
    if 0.15 < t < 1.25:
        Steelhead.leap(img, t - 0.15, 196, FLOAT_Y + 4, dur=1.1, height=58, length=-40)
        fish = getattr(Steelhead, "last", (180, FLOAT_Y))
    else:
        fish = (200 - 30 * t, FLOAT_Y + 2)
        thrash(img, *fish, T)
    cal.fish_on(img, T, "cal_point", fish, ang=74 + 6 * np.sin(T * 7), bend=0.85)
    bx = 300 - 110 * t                                                      # Brody scrambling down the bar
    spr = WALK[int(t * 14) % 4].transpose(Image.FLIP_LEFT_RIGHT)
    W.place(img, spr, bx, T, y=W.bank_y - int(abs(np.sin(t * 14)) * 3))
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(4):                                                      # gravel kicked up
        age = (t * 7 + k / 4) % 1
        d.point((bx + 18 + age * 10, W.bank_y - 2 - age * 6), fill=(150, 140, 126, int(220 * (1 - age))))
    return frame(img, WIDE, 0, T)


def p_net(t, p):                                                            # 1.2 netted
    T = 11.3 + t
    cal = Angler("cal", W, CAL_X, rod_len=PIN)
    img = W.render(T)
    put_cedar(img, T)
    k = min(1.0, t / 0.6)
    fish = (196 - 20 * k, FLOAT_Y + 14 - 4 * k)
    tip = cal.fish_on(img, T, "cal_point", (fish[0], fish[1] - 2), ang=68, bend=0.7 - 0.4 * (t > 0.6))
    W.place_wading(img, sprite("brody_wade"), 214, T, 380, 398)
    hand = (190, 352)
    cx, cy = 196 - 18 * k, FLOAT_Y + 16 - 8 * k
    in_net = t > 0.6
    if not in_net:
        thrash(img, *fish, T, 0.9)
    net(img, *hand, cx, cy, fish=in_net, t=T)
    return frame(img, Cam(186, FLOAT_Y + 14, zoom=2), 0, T, shake=1 if 0.55 < t < 0.7 else 0)


def p_celebrate(t, p):                                                      # 1.2 the fish, low over the water
    T = 12.5 + t
    img = W.render(T)
    put_cedar(img, T)
    cal = Angler("cal", W, CAL_X + 30, rod_len=PIN)
    lift = 0
    cal.draw(img, T, "cal_excited", lift=lift)
    f = Steelhead.frame(0)
    img.alpha_composite(W.grade(f), (CAL_X + 30 - 25, W.bank_y - 94))      # held across both hands, chest height
    W.place(img, sprite("brody_cheer"), 214, T, y=W.bank_y - hop(t, 0.1, 10, 0.38) - hop(t, 0.6, 8, 0.36))
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(10):                                                     # drips off the fish
        age = (t * 2.5 + k / 10) % 1
        d.point((CAL_X + 10 + k * 5, W.bank_y - 86 + age * 30), fill=(220, 232, 240, int(200 * (1 - age))))
    return frame(img, Cam(172, W.bank_y - 96, zoom=2), 0, T)


SHOTS = [Shot(2.0, s1), Shot(1.0, s2),
         Shot(0.7, c_cast), Shot(0.6, c_snag), Shot(0.6, c_cal), Shot(1.1, c_tangle), Shot(1.0, c_slip),
         Shot(0.8, c_laugh), Shot(0.8, c_float), Shot(1.0, c_panic),
         Shot(1.4, p_fight), Shot(1.2, p_net), Shot(1.3, p_celebrate)]
ST = np.cumsum([0] + [s.seconds for s in SHOTS])
T = dict(zip(["s1", "s2", "cast", "snag", "cal", "tangle", "slip", "laugh", "float", "panic", "fight", "net", "celebrate"], ST))
DUR = float(ST[-1])


# ------------------------------------------------------------------ audio
def square(f, d, vol):
    t = np.arange(int(SR * d)) / SR
    return (np.sign(np.sin(2 * np.pi * f * t)) * np.exp(-t * 6) * vol).astype(np.float32)


def kick(vol=0.35):
    t = np.arange(int(SR * 0.16)) / SR
    return (np.sin(2 * np.pi * (110 - 60 * t / 0.16) * t) * np.exp(-t * 26) * vol).astype(np.float32)


def snare(vol=0.12, seed=4):
    t = np.arange(int(SR * 0.12)) / SR
    return (np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 30) * vol).astype(np.float32)


def music(start, end):
    """Original upbeat chiptune, 150 bpm: kick/snare, square bass, bright lead hook."""
    out = np.zeros(int(SR * DUR) + SR, np.float32)
    beat = 60 / 150
    bass = [45, 45, 52, 52, 50, 50, 47, 52]
    lead = [69, 72, 76, 74, 72, 69, 71, 72, 74, 76, 79, 76, 74, 72, 71, 69]
    n = int((end - start) / beat * 2)
    for i in range(n):
        tt = start + i * beat / 2
        if tt >= end:
            break
        if i % 2 == 0:
            place(out, kick(0.32), tt)
        if i % 4 == 2:
            place(out, snare(0.10, i), tt)
        place(out, square(note(bass[(i // 2) % 8]), beat / 2 * 0.9, 0.05), tt)
        place(out, pluck(note(lead[i % 16]), beat / 2, 0.06), tt)
    return out


def build(with_music=True):
    tr = np.zeros(int(SR * DUR) + SR, np.float32)
    rb = river_bed(DUR + 1, 0.16)
    tr += rb
    if with_music:
        tr += music(T["s2"], DUR)
    # S2: the hit
    place(tr, splash(0.18, 2), T["s2"])
    # cast into the tree
    place(tr, whoosh(0.3, 0.22), T["cast"] + 0.28)
    rust = np.random.default_rng(3).standard_normal(int(SR * 0.5)).astype(np.float32)
    rust = np.convolve(rust, np.ones(6) / 6, "same") * np.exp(-np.arange(len(rust)) / SR * 6) * 0.25
    place(tr, rust, T["cast"] + 0.62)                                      # branches
    place(tr, thud(0.12), T["cast"] + 0.62)
    place(tr, rust * 0.6, T["snag"] + 0.1)                                  # tugging at the branch
    place(tr, pluck(note(55), 0.4, 0.08), T["cal"] + 0.05)                  # Cal's "really?" sting
    place(tr, pluck(note(50), 0.4, 0.08), T["cal"] + 0.2)
    place(tr, whoosh(0.22, 0.2, 9), T["tangle"])                            # the yank
    for k in range(3):
        place(tr, square(note(84 + k * 3), 0.08, 0.04), T["tangle"] + 0.3 + k * 0.12)   # line twangs
    for k in range(6):
        place(tr, splash(0.22, 40 + k), T["slip"] + k * 0.13)
    place(tr, plop(0.3), T["float"] + 0.3)
    place(tr, plop(0.45), T["float"] + 0.46)                                # GONE
    place(tr, ratchet(0.6, 40, 0.08), T["panic"] + 0.1)
    for i, m in enumerate([72, 76, 79, 84]):
        place(tr, pluck(note(m), 0.3, 0.07), T["panic"] + i * 0.05)
    place(tr, drag(1.4, 0.13), T["fight"])
    place(tr, splash(0.5, 61), T["fight"] + 0.15)
    place(tr, splash(0.5, 62), T["fight"] + 1.25)
    for k in range(8):
        place(tr, splash(0.05, 80 + k), T["fight"] + 0.1 + k * 0.14)        # Brody's gravel steps
    place(tr, splash(0.4, 70), T["net"] + 0.6)
    for i, m in enumerate([72, 76, 79, 84, 88]):
        place(tr, pluck(note(m), 0.5, 0.09), T["celebrate"] + i * 0.07)
    tr = tr[: int(SR * DUR)]
    # hard cut to the quiet opening: the last 40 ms fades so the loop doesn't click
    tr[-int(SR * 0.04):] *= np.linspace(1, 0, int(SR * 0.04))
    return tr


if __name__ == "__main__":
    tag = "_NO_MUSIC" if NO_MUSIC else "_FINAL"
    out = os.path.join(HERE, "previews" if PREVIEW else "fw021", "FISHWAY_FISHING_IS_BORING" + tag +
                       ("_preview" if PREVIEW else "") + ".mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print(out, round(render(SHOTS, out, build(not NO_MUSIC), preview=PREVIEW), 2), "s")
