"""FISHWAY AFTER DARK - EP05 'DON'T LOOK BACK' (FINALE), 27.4 s.

 1  0.0- 3.4  Real Cal (blue) walks the dark bank past a fallen tree, then stops.
 2  3.4- 5.0  Brody rises from behind the fallen tree and grabs Cal's shoulder. Cal turns.
 3  5.0- 7.4  Brody, lit by his headlamp: "We need to leave. Now."
 4  7.4- 9.0  Out of the dark behind them: Fake Cal (grey, hollow eyes, the grin). They turn to it.
 5  9.0-10.2  Close: the established smile.
 6 10.2-14.2  They run. It follows in stop-start jumps - frozen, then suddenly closer.
 7 14.2-15.9  The truck. They run behind it to the doors. Two slams. Cab light: both inside.
 8 15.9-16.4  Lock.
 9 16.4-18.6  Engine, headlights. It steps into the road. They drive away.
10 18.6-20.0  Brody looks back.
11 20.0-23.6  Through the rear window: Fake Cal, motionless in the middle of the road, smiling,
              smaller and smaller as they leave it behind.
12 23.6-24.0  Black.
13 24.0-27.4  FISHWAY AFTER DARK / THE END. / FOLLOW FOR MORE STORIES FROM THE WATER.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
import art as R  # noqa: E402

E, A = R.E, R.A
W, H, UP, FPS, SR = E.W, E.H, E.UP, E.FPS, E.SR
PREVIEW = "--preview" in sys.argv
ease, Canvas = E.ease, E.Canvas
GY = 322                                    # ground line of the wide shots
SUB = (231, 223, 210)


def subtitle(c, line, k, name=None):
    if name:
        c.ctext(name, 60, E.GOLD, k, "n")
    c.ctext(line, 70, SUB, k, "b")


def look(a, k=1.0):
    """Night look for the wide shots: readable, still night."""
    a = R.moon(a, 120, 40, 0.5)
    a = a * 1.08 + 3
    return A.vignette(a, 0.5)


def bank(dx):
    return R.ground(R.forest(dx, 0.98), GY, dx=dx)


# ------------------------------------------------------------------ 1-2 the fallen tree
LOG_WORLD = -60                              # world x of the log's left end


def s_walk(t):                               # 3.4
    stop = 2.6
    v = 34.0                                 # art px / s
    travel = v * min(t, stop) - v * 0.5 * max(0, min(t, stop + 0.3) - stop) ** 2 / 0.3 * 0.0
    dx = -travel                             # camera follows Cal left: world slides right
    a = bank(dx)
    a = R.put_log(a, int(LOG_WORLD - dx), GY + 2)
    g = R.gait(t, "walk") if t < stop else R.gait(0, "stand")
    a = R.place(a, R.pose(R.CAL, **g), 52, 0)
    a = R.shadow(a, 68 + 52, GY, 30)
    a = A.reeds(a, t, A.BANK, dx=-dx * 1.8 + 40, sway=0.4, wrap=True)
    return look(a)


STOP_DX = -34.0 * 2.6


def s_grab(t):                               # 1.6
    a = bank(STOP_DX)
    rise = ease((t - 0.1) / 0.28)
    reach = ease((t - 0.42) / 0.12)
    by = int(round((1 - rise) * 92))
    bx = 20 - int(round(reach * 9))
    a = R.place(a, R.pose(R.BRODY), bx, by, clip_y=GY - 8)      # behind the tree
    a = R.put_log(a, int(LOG_WORLD - STOP_DX), GY + 2)
    a = R.headlamp(a, 128 + bx, 210 + by, 0.55 * rise)
    jolt = 2 if 0.54 < t < 0.62 else 0
    sp = R.CAL_R if t >= 0.75 else R.CAL                       # he spins round to see who it is
    pull = int(round(ease((t - 0.8) / 0.3) * 3))
    a = R.place(a, R.pose(sp), 52 + pull, -jolt)
    a = R.shadow(a, 68 + 52, GY, 30)
    if 0.54 <= t:                                               # Brody's hand on his shoulder, on top
        hand = R.pose(R.BRODY)
        rgb, m, ox, oy = hand
        hm = m.copy()
        yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        hm &= (xx + ox < 116) & (yy + oy > 244) & (yy + oy < 266)
        a = R.place(a, (rgb, hm, ox, oy), bx, by)
    return look(a)


# ------------------------------------------------------------------ 3 the line
def s_line(t):                               # 2.4
    a = E.seq(A.BRODY, t * 0.5)
    sh = int(np.sign(np.sin(t * 41))) if int(t * 14) % 3 == 0 else 0
    a = E.pan(a, sh)
    a = A.night(a, 0.8, (4, 7, 12))
    a = R.headlamp(a, 150, 60, 0.35, 120)
    a = A.vignette(a, 0.6)
    c = Canvas(a)
    k = A.sub_k(t, 0.2, 2.25)
    if k > 0:
        subtitle(c, "WE NEED TO LEAVE. NOW.", k, "BRODY")
    return c.a


# ------------------------------------------------------------------ 4-5 it comes out of the dark
FAKE_NECK = R.CAL_NECK


def fake_pose(head=-14, legs=(0, 0), lean=0):
    return R.pose(R.FAKE, legs=legs, lean=lean, head=head, neck=FAKE_NECK)


def far_fake(a, cx, foot, k=2, alpha=1.0, head=-14):
    """Fake Cal further away: the sprite at 1/k on the same pixel grid (as EP04's small avatar)."""
    rgb, m, ox, oy = fake_pose(head)
    rgb, m = rgb[::k, ::k], m[::k, ::k]
    fh, fw = m.shape
    X, Y = int(cx - (68 - ox) // k), int(foot - (GY - oy) // k)
    out = a.copy()
    y0, y1, x0, x1 = max(0, Y), min(H, Y + fh), max(0, X), min(W, X + fw)
    if y1 > y0 and x1 > x0:
        sub = m[y0 - Y:y1 - Y, x0 - X:x1 - X]
        reg = out[y0:y1, x0:x1]
        reg[sub] = reg[sub] * (1 - alpha) + rgb[y0 - Y:y1 - Y, x0 - X:x1 - X][sub] * alpha
    return out


def s_emerge(t):                             # 1.6
    F = -46                                                    # camera a step to the right
    a = bank(STOP_DX + 46)
    k = ease((t - 0.1) / 0.9)
    a = far_fake(a, 186, 294, 2, alpha=k)                      # far back at the treeline, right
    a = R.put_log(a, int(LOG_WORLD - STOP_DX) + F, GY + 2)
    turn = t > 0.85
    a = R.place(a, R.pose(R.BRODY_R if turn else R.BRODY), 6 + F, 0)
    a = R.headlamp(a, 128 + 6 + F, 210, 0.5)
    a = R.place(a, R.pose(R.CAL_R), 52 - 28 + F, 0)            # Cal beside him, both now facing it
    a = R.shadow(a, 68 + 24 + F, GY, 30)
    return look(a)


def s_smile(t):                              # 1.2
    fr = A.FAKE[min(len(A.FAKE) - 1, 8 + int(t * 3))]
    a = A.close_grade(fr, 1.0, t)
    a = A.tilt(a, -8 - 4 * ease(t / 1.2))
    a = a * (0.35 + 0.65 * ease(t / 0.5))
    return A.vignette(a, 0.55)


# ------------------------------------------------------------------ 6 the chase
def s_turnrun(t):                            # 0.8 they turn and break into a run, out of frame left
    F = -46
    a = bank(STOP_DX + 46)
    a = far_fake(a, 186, 294, 2, head=10 if t > 0.4 else -14)  # its head snaps as they run
    a = R.put_log(a, int(LOG_WORLD - STOP_DX) + F, GY + 2)
    run = max(0.0, t - 0.15)
    x = -150 * run ** 1.3
    a = R.place(a, R.pose(R.BRODY, **R.gait(run, "run", phase=0.3)), 6 + F + x * 0.95, 0)
    a = R.headlamp(a, 128 + 6 + F + x, 210, 0.5)
    a = R.place(a, R.pose(R.CAL, **R.gait(run, "run")), 24 + F + x, 0)
    return look(a)


# Fake Cal's moves in the chase (world x relative to the runners' start, head angle).
# It stands perfectly still - then it is somewhere closer. Never a run cycle.
JUMPS = [(0.0, 190, -14), (0.75, 150, 22), (1.35, 118, -30), (1.9, 96, 8), (2.45, 80, -24), (3.0, 70, 30)]


def s_chase(t):                              # 4.0
    v = 70.0
    dx = -v * t                              # camera tracks the runners left
    a = bank(dx)
    # Fake Cal: fixed in the world between jumps (so it falls back as we run), then much closer
    j = max(i for i, (tj, _, _) in enumerate(JUMPS) if t >= tj)
    tj, fx, head = JUMPS[j]
    sx = fx + (dx - (-v * tj)) * -1.0 * -1.0
    sx = fx - (dx + v * tj) * -1.0
    sx = fx + v * (t - tj)                   # world-still while the camera moves away from it
    glitch = (t - tj) < 0.05 and j > 0
    fp = fake_pose(head, legs=(28, -40) if j % 2 else (-35, 22), lean=-12 if j % 2 else 10)
    if sx < W + 40:
        a = R.place(a, fp, sx - 40, 0)
        if glitch:
            a = A.slip(a, t, 0.8, j)
    a = R.place(a, R.pose(R.BRODY, **R.gait(t, "run", phase=0.3)), -54, 0)
    a = R.headlamp(a, 128 - 54, 210, 0.45)
    a = R.place(a, R.pose(R.CAL, **R.gait(t, "run")), -30, 0)   # Cal a stride ahead, nearer the camera
    a = A.reeds(a, t, R.FEW, dx=-dx * 2.2, sway=0.2, wrap=True)
    return look(a)


# ------------------------------------------------------------------ 7-9 the truck
TRUCK_X, TRUCK_GY = -72, 330


def truck_bg():
    a = R.ground(R.forest(400, 0.95), TRUCK_GY, col=(26, 28, 30))
    return a


def heads():
    """Their heads (caps to eyes) as seen through the cab window once they are inside."""
    out = []
    for sp, hx in ((R.BRODY, 84), (R.CAL, 128)):
        rows = np.where(sp.a.any(1))[0]
        top = rows[0]
        m = sp.a[top:top + 28].copy()
        cols = np.where(m.any(0))[0]
        m = m[:, cols[0]:cols[-1] + 1]
        rgb = sp.rgb[top:top + 28, cols[0]:cols[-1] + 1] * 0.7
        out.append((hx, rgb, m))
    return out


HEADS = heads()


def s_truck(t):                              # 1.7  they reach it, round to the doors, slam, cab light
    a = truck_bg()
    # runners enter from the right, run left behind the truck (it is nearer the camera than they are)
    x = 150 - 170 * t
    if t < 0.95:
        a = R.place(a, R.pose(R.BRODY, **R.gait(t, "run", phase=0.3)), x + 20, TRUCK_GY - GY - 6)
        a = R.place(a, R.pose(R.CAL, **R.gait(t, "run")), x - 30 + 40, TRUCK_GY - GY - 6)
    dome = 0.9 if t > 1.05 else 0.0
    a = R.put_truck(a, TRUCK_X, TRUCK_GY, dome=dome, heads=HEADS)
    return look(a)


def s_lock(t):                               # 0.5  inside the cab: the door lock goes down
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.zeros((H, W, 3), np.float32)
    # the door window: the dark forest outside, framed by the door
    view = R.forest(700, 0.75)
    win = (yy > 40) & (yy < 196) & (xx > 10) & (xx < 206)
    a[win] = view[win]
    a[win & (((xx + yy) % 37) < 2)] *= 1.3                                  # glass glint
    # door panel: dark trim, a chrome sill, an armrest, the handle
    panel = ~win
    a[panel] = (np.array([22, 24, 26]) * (1.0 - 0.35 * (yy / H))[..., None])[panel]
    a[(yy >= 196) & (yy < 202)] = np.array([70, 76, 80])                    # sill (chrome)
    a[(yy >= 202) & (yy < 204)] = np.array([12, 13, 14])
    arm = (yy > 280) & (yy < 300) & (xx > 20) & (xx < 196)
    a[arm] = np.array([34, 36, 38])
    a[(yy == 280) & (xx > 20) & (xx < 196)] = np.array([60, 64, 68])
    handle = (yy > 236) & (yy < 246) & (xx > 40) & (xx < 74)
    a[handle] = np.array([80, 86, 90])
    a[(yy == 236) & (xx > 40) & (xx < 74)] = np.array([130, 136, 140])
    # the lock: a knob standing on the sill, pushed down
    drop = 0 if t < 0.12 else (5 if t < 0.15 else 9)
    cx = 150
    knob_top = 182 + drop
    k = (yy >= knob_top) & (yy < 197) & (np.abs(xx - cx) <= 2)
    a[k] = np.array([170, 176, 178])
    a[k & (xx == cx - 2)] = np.array([220, 226, 228])
    a[(yy == knob_top) & (np.abs(xx - cx) <= 2)] = np.array([230, 234, 236])
    a[(yy >= 196) & (yy < 198) & (np.abs(xx - cx) <= 5)] = np.array([20, 22, 24])   # its bezel
    # cab light from above
    g = np.clip(1 - np.sqrt(((xx - 130) / 150.0) ** 2 + ((yy - 120) / 220.0) ** 2), 0, 1)[..., None]
    a = a * (0.7 + 0.9 * g) + g * np.array([26, 22, 14])
    c = Canvas(A.vignette(a, 0.6))
    return c.a


def s_drive(t):                              # 2.2  engine, lights; it steps into the road; they go
    a = truck_bg()
    go = max(0.0, t - 0.8)
    tx = TRUCK_X - 60 * go ** 2.0 * 2.2
    # Fake Cal arrives in jerks and then stays exactly where it stops
    steps = [(0.35, 200, 20), (0.75, 168, -26), (1.15, 140, -10)]
    fx, head = None, -14
    for (ts, xs, hd) in steps:
        if t >= ts:
            fx, head = xs, hd
    if fx is not None:
        a = R.place(a, fake_pose(head), fx - 68 + 0, TRUCK_GY - GY - 6)
    a = R.put_truck(a, tx, TRUCK_GY, t_wheel=go * go * 9, lights=t > 0.25, brake=0.25 < t < 0.8)
    return look(a)


# ------------------------------------------------------------------ 10-11 don't look back
def s_brody_back(t):                         # 1.4
    a = E.seq(A.BRODY, t * 0.5)[:, ::-1]                              # he turns to the back window
    sh = int(np.sign(np.sin(t * 30))) if int(t * 10) % 2 else 0
    a = np.roll(a, sh, 0)
    a = A.night(a, 0.7, (6, 4, 6))
    yy = np.arange(H)[:, None, None] / H
    red = np.clip((yy - 0.35) / 0.65, 0, 1)
    a = a * (0.75 + 0.25 * red) + np.array([60, 6, 8]) * red * 0.45         # tail-light red from behind
    a[:, :18] *= 0.15                                                   # B-pillar of the cab
    a[:, 18:20] = a[:, 18:20] * 0.5 + np.array([40, 30, 28]) * 0.5
    return A.vignette(a, 0.75)


SIZES = [(0.0, 1, 248), (1.2, 2, 206), (2.4, 3, 190)]


def s_rear(t):                               # 3.6  through the rear window
    a = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    vy = 150
    view = R.forest(900, 0.5)
    a[:] = view
    road = (yy > vy) & (np.abs(xx - 108) < 6 + (yy - vy) * 0.95)
    rr = np.clip((yy - vy) / (H - vy), 0, 1)
    a[road] = (np.array([26, 26, 28]) * (0.6 + 0.6 * rr[..., None]))[road]
    for k in range(8):                                                 # centre dashes receding
        u = ((k / 8) + t * 0.55) % 1.0
        y0 = vy + (1 - u) ** 2 * (H - vy)
        hgt = 1 + (1 - u) ** 2 * 10
        wd = 1 + (1 - u) ** 2 * 3
        a[(yy >= y0) & (yy < y0 + hgt) & (np.abs(xx - 108) < wd)] = np.array([140, 132, 96])
    # Fake Cal standing in the road, a step further away each time
    j = max(i for i, (ts, _, _) in enumerate(SIZES) if t >= ts)
    _, k, foot = SIZES[j]
    rgb, m, ox, oy = fake_pose(-14)
    rgb, m = rgb[::k, ::k], m[::k, ::k]
    fh, fw = m.shape
    X, Y = 108 - (68 - ox) // k, foot - (GY - oy) // k
    reg = a[Y:Y + fh, X:X + fw]
    reg[m[:reg.shape[0], :reg.shape[1]]] = rgb[:reg.shape[0], :reg.shape[1]][m[:reg.shape[0], :reg.shape[1]]]
    # tail-light red on the road and on it, fading as we pull away
    red = np.clip((yy - vy) / (H - vy), 0, 1) ** 1.5 * (1.0 - 0.25 * j)
    a = a * (1 + red[..., None] * 0.8) + red[..., None] * np.array([90, 8, 8])
    # the cab: rear window frame, defroster lines, headrests
    win = (xx > 14) & (xx < 202) & (yy > 70) & (yy < 300)
    corner = ((np.minimum(xx - 14, 202 - xx) < 10) & (np.minimum(yy - 70, 300 - yy) < 10) &
              (((np.minimum(xx - 14, 202 - xx) - 10) ** 2 + (np.minimum(yy - 70, 300 - yy) - 10) ** 2) > 100))
    inside = win & ~corner
    for y in range(90, 300, 14):
        a[y, 18:198] = a[y, 18:198] * 0.75
    a[inside & (((xx + yy) % 41) < 2)] *= 1.25                          # a glint on the glass
    a[~inside] = np.array([6, 5, 6])
    for hx in (60, 156):                                                # headrests, black
        head = ((xx - hx) / 30.0) ** 2 + ((yy - 318) / 34.0) ** 2 < 1
        a[head] = np.array([3, 3, 4])
    a = np.roll(a, int(np.sign(np.sin(t * 23))) if int(t * 8) % 3 == 0 else 0, 0)
    return A.vignette(a, 0.6)


def s_black(t):
    return E.black()


def s_end(t):                                # 3.4
    c = Canvas(E.TITLE)
    c.rect(14, 180, 202, 250, E.TITLE[300, 100])
    k1, k2 = ease((t - 0.3) / 0.5), ease((t - 1.0) / 0.5)
    c.ctext("THE END.", 190, (214, 210, 202), k1, "b")
    c.ctext("FOLLOW FOR MORE STORIES", 216, (179, 182, 181), k2)
    c.ctext("FROM THE WATER.", 228, (179, 182, 181), k2)
    a = c.a
    if t < 0.4:
        a = E.fade(a, 1 - t / 0.4)
    return a


SHOTS = [(3.4, s_walk), (1.6, s_grab), (2.4, s_line), (1.6, s_emerge), (1.2, s_smile), (0.8, s_turnrun),
         (3.2, s_chase), (1.7, s_truck), (0.5, s_lock), (2.2, s_drive), (1.4, s_brody_back), (3.6, s_rear),
         (0.4, s_black), (3.4, s_end)]
NAMES = ["walk", "grab", "line", "emerge", "smile", "turnrun", "chase", "truck", "lock", "drive", "back", "rear",
         "black", "end"]
ST = np.cumsum([0] + [d for d, _ in SHOTS])
T0 = dict(zip(NAMES, ST[:-1]))
DUR = float(ST[-1])


# ------------------------------------------------------------------ sound
def load(name, pre=400, post=1600):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(ROOT, "library", "voices", name),
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).copy()
    nz = np.where(np.abs(v) > 0.01)[0]
    return v[max(0, nz[0] - pre): nz[-1] + post]


def thump(vol=0.5, f=60, d=0.35, seed=1):
    t = np.arange(int(SR * d)) / SR
    body = np.sin(2 * np.pi * f * t * (1 - 0.3 * t)) * np.exp(-t * 14)
    click = E.lowpass(E.noise(len(t), seed), 3) * np.exp(-t * 60) * 0.5
    return ((body + click) * vol).astype(np.float32)


def engine(d, rpm0, rpm1, vol, seed=3):
    t = np.arange(int(SR * d)) / SR
    f = np.interp(t, [0, d], [rpm0, rpm1])
    ph = np.cumsum(2 * np.pi * f / SR)
    x = np.sign(np.sin(ph)) * 0.5 + np.sin(ph * 0.5) * 0.5
    x = E.lowpass(x.astype(np.float32), 18) + E.lowpass(E.noise(len(t), seed), 10) * 0.15
    return (x * vol).astype(np.float32)


def build_audio(line):
    m = E.Mix(DUR)
    T = T0
    n = int(SR * (DUR + 1))
    ta = np.arange(n) / SR
    nature = E.river(DUR + 1, 3) * 0.16 + E.lowpass(E.noise(n, 55), 60) * 0.22 * (0.6 + 0.4 * np.sin(ta * 0.4))
    g = np.interp(ta, [0, T["emerge"], T["emerge"] + 0.8, T["truck"], T["back"], DUR + 1],
                  [1.0, 1.0, 0.35, 0.5, 0.0, 0.0])
    m.add((nature * g).astype(np.float32), 0)
    drone = (np.sin(2 * np.pi * 55 * ta) + 0.45 * np.sin(2 * np.pi * 82.4 * ta) + 0.2 * np.sin(2 * np.pi * 110.6 * ta)) * 0.024
    high = np.sin(2 * np.pi * 622.3 * ta + 0.4 * np.sin(ta * 1.3)) * 0.007
    mg = np.interp(ta, [0, 2.0, T["emerge"], T["smile"], T["chase"], T["lock"], T["rear"], T["black"], T["black"] + 0.01, DUR + 1],
                   [0.2, 0.6, 1.0, 1.7, 1.3, 0.8, 1.2, 1.4, 0.0, 0.0])
    hg = np.interp(ta, [0, T["emerge"], T["smile"], T["turnrun"], T["rear"], T["black"], T["black"] + 0.01, DUR + 1],
                   [0, 0.3, 1.2, 0.5, 1.0, 1.4, 0, 0])
    m.add((drone * mg + high * hg).astype(np.float32), 0)
    # 1 walk
    for i, k in enumerate(np.arange(0.12, 2.6, 0.295)):
        m.add(E.gravel(200 + i) * 0.55, T["walk"] + k, 0.1 if i % 2 else -0.1)
    m.add(A.breath(0.9, 1.2, 0.03, 9), T["walk"] + 2.6)
    # 2 grab
    m.add(A.crack(11, 0.18), T["grab"] + 0.12, 0.3)
    m.add(E.lowpass(E.noise(int(SR * 0.25), 12), 2) * np.hanning(int(SR * 0.25)) * 0.12, T["grab"] + 0.1, 0.25)
    m.add(thump(0.25, 90, 0.12, 4), T["grab"] + 0.54, 0.15)                 # hand lands on his shoulder
    m.add(A.breath(0.5, 3.0, 0.06, 4), T["grab"] + 0.56)
    # 3 line
    m.add(E.reverb(line, 0.5, 0.12, 3) * 1.5, T["line"] + 0.2)
    # 4-5 it is there
    m.add(A.crack(21, 0.1), T["emerge"] + 0.5, 0.6)
    # 6 chase
    for i, k in enumerate(np.arange(T["turnrun"] + 0.15, T["truck"] + 0.95, 0.15)):
        m.add(E.gravel(300 + i) * 0.85, k, -0.3 if i % 2 else 0.3)
        if i % 4 == 2:
            m.add(A.crack(500 + i, 0.1), k + 0.03, (i % 5 - 2) / 3)
    m.add(A.breath(T["truck"] + 1.0 - T["turnrun"], 4.4, 0.07, 14), T["turnrun"], -0.15)
    m.add(A.breath(T["truck"] + 1.0 - T["turnrun"], 5.1, 0.06, 15), T["turnrun"] + 0.1, 0.15)
    for (tj, _, _) in JUMPS[1:]:                                            # each sudden jump: one hard snap
        m.add(A.crack(int(tj * 100) + 7, 0.32), T["chase"] + tj, 0.45)
    # 7-8 doors, lock
    m.add(thump(0.6, 55, 0.4, 5), T["truck"] + 1.0, -0.2)
    m.add(thump(0.55, 62, 0.4, 6), T["truck"] + 1.22, -0.1)
    m.add(A.breath(1.4, 4.0, 0.05, 16), T["truck"] + 1.05)
    m.add(thump(0.45, 140, 0.1, 8), T["lock"] + 0.15)
    # 9 engine, away
    m.add(E.lowpass(E.noise(int(SR * 0.45), 30), 4) * 0.2 * np.hanning(int(SR * 0.45)), T["drive"] + 0.05)
    eng = engine(DUR - T["drive"] - 0.3, 28, 46, 0.12)
    env = np.interp(np.arange(len(eng)) / SR, [0, 0.3, 0.8, 2.2, 3.6, 7.4, 7.5], [0, 1, 0.8, 1.2, 0.8, 0.7, 0.0])
    m.add((eng * env).astype(np.float32), T["drive"] + 0.25)
    for (ts, _, _) in [(0.35, 0, 0), (0.75, 0, 0), (1.15, 0, 0)]:
        m.add(A.crack(int(ts * 77) + 3, 0.22), T["drive"] + ts, 0.5)
    gravel_roll = E.lowpass(E.noise(int(SR * 1.4), 66), 5) * 0.08
    m.add(gravel_roll * np.hanning(len(gravel_roll)), T["drive"] + 0.8, -0.3)
    m.add(A.breath(1.4, 3.0, 0.05, 18), T["back"])
    i0 = int(T["black"] * SR)
    i1 = int(T["end"] * SR)
    m.L[i0:i1] = 0
    m.R[i0:i1] = 0
    tt = np.arange(int(SR * 3.4)) / SR
    tail = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt)) * np.minimum(1, tt / 0.8) * \
        np.minimum(1, (3.4 - tt) / 1.0) * 0.05
    m.add(tail.astype(np.float32), T["end"])
    nn = int(DUR * SR)
    st = np.stack([m.L[:nn], m.R[:nn]], 1)
    st = st / max(1e-6, np.percentile(np.abs(st), 99.95))
    st = np.tanh(st * 0.9) / np.tanh(0.9)                                    # tame door/lock transients
    return st / max(1e-6, np.abs(st).max()) * 0.80


# ------------------------------------------------------------------ render
def frame_at(t):
    for (d, fn), t0 in zip(SHOTS, ST[:-1]):
        if t < t0 + d:
            return fn(t - t0)
    return SHOTS[-1][1](SHOTS[-1][0] - 1e-3)


def main():
    import wave
    out = os.path.join(HERE, "FW-AD-EP05_dont_look_back" + ("_preview" if PREVIEW else "") + ".mp4")
    audio = build_audio(load("brody_we_need_to_leave_ad.mp3"))
    wav = out + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((audio * 32767).astype(np.int16).tobytes())
    step = 2 if PREVIEW else 1
    scale = 1 if PREVIEW else UP
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W * scale}x{H * scale}", "-r", str(FPS // step), "-i", "-", "-i", wav,
                             "-af", "volume=4.5dB,alimiter=limit=0.55:attack=1:release=40:level=disabled",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                            stdin=subprocess.PIPE)
    for k in range(0, int(round(DUR * FPS)), step):
        a = frame_at(k / FPS).clip(0, 255).astype(np.uint8)
        if scale > 1:
            a = np.repeat(np.repeat(a, scale, 0), scale, 1)
        proc.stdin.write(a.tobytes())
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print(out, DUR, "s")


if __name__ == "__main__":
    main()
