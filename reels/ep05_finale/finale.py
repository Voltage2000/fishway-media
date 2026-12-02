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
    a = R.moon(a, 150, 30, 0.45)
    a = a * 1.06 + 2
    return A.vignette(a, 0.5)


def bank(dx, t=0.0):
    return R.deep_forest(dx, GY, 1.0, t)


# ------------------------------------------------------------------ 1-2 the fallen tree
LOG_WORLD = -60                              # world x of the log's left end


def s_walk(t):                               # 2.6
    v = 34.0
    dx = -v * min(t, 2.2)                    # camera follows Cal left; he stops at 2.2 s
    a = bank(dx, t)
    a = R.put_log(a, int(LOG_WORLD - dx), GY + 2)
    g = R.gait(t, "walk") if t < 2.2 else R.gait(0, "stand")
    a = R.place(a, R.pose(R.CAL, **g), 52, 0)
    a = R.shadow(a, 68 + 52, GY, 30)
    a = R.near_trunks(a, dx)
    return look(a)


STOP_DX = -34.0 * 2.2


def s_grab(t):                               # 1.4
    a = bank(STOP_DX, 2.6 + t)
    rise = ease((t - 0.05) / 0.25)
    reach = ease((t - 0.32) / 0.1)
    by = int(round((1 - rise) * 92 + rise * 14))              # he stays crouched behind the trunk
    bx = 38 - int(round(reach * 8))                           # his hand lands on the back of Cal's shoulder
    a = R.place(a, R.pose(R.BRODY), bx, by, clip_y=GY - 8)      # behind the tree
    a = R.put_log(a, int(LOG_WORLD - STOP_DX), GY + 2)
    a = R.headlamp(a, 128 + bx, 210 + by, 0.55 * rise)
    jolt = 2 if 0.42 < t < 0.5 else 0
    sp = R.CAL_R if t >= 0.6 else R.CAL                        # he spins round to see who it is
    pull = int(round(ease((t - 0.65) / 0.3) * 3))
    a = R.place(a, R.pose(sp), 52 + pull, -jolt)
    a = R.shadow(a, 68 + 52, GY, 30)
    if 0.42 <= t < 0.6:                                         # Brody's hand on his shoulder, on top
        rgb, m, ox, oy = R.pose(R.BRODY)
        yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        hm = m & (xx + ox < 116) & (yy + oy > 244) & (yy + oy < 266)
        a = R.place(a, (rgb, hm, ox, oy), bx, by)
    a = R.near_trunks(a, STOP_DX + 46)                        # keep the near trees off their faces
    if 0.42 < t < 0.47:
        a = np.roll(a, 2, 1)
    return look(a)


# ------------------------------------------------------------------ 3 the line
def s_line(t):                               # 2.0  slow drift in, no dead hold
    a = E.seq(A.BRODY, t * 0.5)
    sh = int(np.sign(np.sin(t * 41))) if int(t * 14) % 3 == 0 else 0
    a = E.pan(a, sh - int(t * 3))
    a = A.night(a, 0.82, (4, 7, 12))
    a = R.headlamp(a, 150, 60, 0.35, 120)
    a = A.vignette(a, 0.6)
    c = Canvas(a)
    k = A.sub_k(t, 0.1, 1.9)
    if k > 0:
        subtitle(c, "WE NEED TO LEAVE. NOW.", k, "BRODY")
    return c.a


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


def s_emerge(t):                             # 1.3
    Fx = -46
    a = bank(STOP_DX + 46, 6.0 + t)
    k = ease((t - 0.05) / 0.8)
    a = far_fake(a, 186, 294, 2, alpha=k)                      # far back in the mist, right
    a = R.put_log(a, int(LOG_WORLD - STOP_DX) + Fx, GY + 2)
    turn = t > 0.6
    a = R.place(a, R.pose(R.BRODY_R if turn else R.BRODY), 6 + Fx, 0)
    a = R.headlamp(a, 128 + 6 + Fx, 210, 0.5)
    a = R.place(a, R.pose(R.CAL_R), 52 - 28 + Fx, 0)
    a = R.near_trunks(a, STOP_DX + 46)
    return look(a)


def fake_close(fr, t, ang=0.0, slip=0.0, reeds=True, seed=0, light=1.0):
    """EP03's own impostor close-up frames, cold-lit from below, partly behind the reeds."""
    a = A.close_grade(fr, 1.0, t) * light
    a = A.tilt(a, ang)
    if slip:
        a = A.slip(a, t, slip, seed)
    if reeds:
        a = A.reeds(a, t, A.SIDE, dx=-4, sway=0.4)
    return A.vignette(a, 0.55)


def s_smile(t):                              # 1.0  the established smile, slowly turning wrong
    fr = A.FAKE[min(len(A.FAKE) - 1, 8 + int(t * 3))]
    a = fake_close(fr, t, -6 - 10 * ease(t / 1.0), reeds=False)
    return a * (0.35 + 0.65 * ease(t / 0.35))


def s_turnrun(t):                            # 0.6
    Fx = -46
    a = bank(STOP_DX + 46, 7.3 + t)
    a = far_fake(a, 186, 294, 2, head=12)
    a = R.put_log(a, int(LOG_WORLD - STOP_DX) + Fx, GY + 2)
    run = max(0.0, t - 0.08)
    x = -190 * run ** 1.2
    a = R.place(a, R.pose(R.BRODY, **R.gait(run, "run", phase=0.3)), 6 + Fx + x * 0.95, 0)
    a = R.headlamp(a, 128 + 6 + Fx + x, 210, 0.5)
    a = R.place(a, R.pose(R.CAL, **R.gait(run, "run")), 24 + Fx + x, 0)
    a = R.near_trunks(a, STOP_DX + 46)
    return look(a)


# ------------------------------------------------------------------ 6 the pursuit: cuts, not a side-scroller
def run_wide(t, extra=None, fake=None):
    v = 80.0
    dx = -v * t - 300
    a = bank(dx, t)
    if extra:
        a = extra(a, dx)
    if fake is not None:
        sx, head = fake
        a = R.place(a, fake_pose(head, legs=(30, -40), lean=-12), sx, 0)
    a = R.place(a, R.pose(R.BRODY, **R.gait(t, "run", phase=0.3)), -74, 0)
    a = R.headlamp(a, 128 - 74, 210, 0.45)
    a = R.place(a, R.pose(R.CAL, **R.gait(t, "run")), -40, 0)
    a = R.near_trunks(a, dx)
    return look(a)


def run_medium(frame, t, seed):
    """A running medium shot: stride bob, a lean, branches whipping past the lens."""
    p = t * 3.4 * 2 * np.pi
    a = np.roll(frame, int(round(abs(np.sin(p)) * -4 + 2)), 0)
    a = A.tilt(a, 2.5 * np.sin(p * 0.5), pivot=(108, 380), top=384)
    a = A.night(a, 0.8, (4, 7, 12))
    a = A.reeds(a, t, A.WHIP, dx=-t * 900 - seed * 50, sway=0.1, wrap=True)
    a = R.near_trunks(a, -t * 500 - seed * 90)
    a = (a + np.roll(a, 4, 1)) / 2
    return A.vignette(a, 0.7)


# The chase keeps one screen direction: Cal and Brody run left, Fake Cal is always behind them
# (screen right). It never runs: it stands frozen, then it is suddenly closer.
CHASE = [(0.85, "wideA"), (0.45, "brody"), (0.85, "wideB"), (0.40, "cal"), (0.28, "f2"), (0.90, "wideC")]
CHASE_T = np.cumsum([0] + [d for d, _ in CHASE])
CHASER = {"wideA": [(0.0, 152, -14), (0.45, 124, 20)],      # sx 96 = right at Brody's back
          "wideB": [(0.0, 136, -24), (0.40, 114, 16), (0.65, 100, -28)],
          "wideC": [(0.0, 112, -20), (0.50, 98, 24)]}
JUMP_TIMES = [CHASE_T[i] + tj for i, (_, k) in enumerate(CHASE) for (tj, _, _) in CHASER.get(k, [])[1:]] + [CHASE_T[4]]


def chaser_at(kind, tt):
    js = CHASER[kind]
    j = max(i for i, (tj, _, _) in enumerate(js) if tt >= tj)
    return js[j][1], js[j][2], (tt - js[j][0]) < 0.05 and j > 0


def s_chase(t):                              # 3.73
    i = int(np.searchsorted(CHASE_T, t, side="right") - 1)
    i = min(i, len(CHASE) - 1)
    tt = t - CHASE_T[i]
    kind = CHASE[i][1]
    J = A.JAW
    if kind == "brody":
        return run_medium(E.seq(A.BRODY, tt), tt, 1)
    if kind == "cal":                                          # Cal looks back over his shoulder...
        return run_medium(A.CAL_B[6][:, ::-1], tt, 2)
    if kind == "f2":                                           # ...at what is right behind them
        return fake_close(J[6], tt, 14, 0.7 if tt < 0.06 else 0.2, seed=2)
    sx, head, snap = chaser_at(kind, tt)
    extra = None
    if kind == "wideC":                                        # the truck, parked ahead of them
        def extra(a, dx):
            return R.put_truck(a, -842 - dx, GY + 8)
    a = run_wide(t, extra=extra, fake=(sx, head))
    if snap:
        a = A.slip(a, tt, 0.9, int(sx))
    return a


# ------------------------------------------------------------------ 7-9 the truck
TRUCK_X, TRUCK_GY = -72, 330


def truck_bg(t=0.0):
    return R.deep_forest(400, TRUCK_GY, 1.1, t)


def heads():
    """Their heads (caps to eyes) as seen through the cab window once they are inside."""
    out = []
    for sp, hx in ((R.BRODY, 84), (R.CAL, 128)):
        rows = np.where(sp.a.any(1))[0]
        top = rows[0]
        m = sp.a[top:top + 28].copy()
        cols = np.where(m.any(0))[0]
        m = m[:, cols[0]:cols[-1] + 1]
        rgb = sp.rgb[top:top + 28, cols[0]:cols[-1] + 1] * 0.0 + 8   # silhouettes against the cab light
        out.append((hx, rgb, m))
    return out


HEADS = heads()


def s_truck(t):                              # 1.4  they reach it, round to the doors, slam, cab light
    a = truck_bg(t)
    clean = a.copy()
    x = 120 - 190 * t
    if t < 0.75:
        a = R.place(a, R.pose(R.BRODY, **R.gait(t, "run", phase=0.3)), x + 20, TRUCK_GY - GY - 6)
        a = R.place(a, R.pose(R.CAL, **R.gait(t, "run")), x + 10, TRUCK_GY - GY - 6)
    x0, x1 = max(0, TRUCK_X), min(W, TRUCK_X + R.TRUCK_W)                    # they are behind it:
    a[TRUCK_GY - 40:TRUCK_GY + 3, x0:x1] = clean[TRUCK_GY - 40:TRUCK_GY + 3, x0:x1]   # hide feet under the chassis
    dome = 0.9 if t > 0.85 else 0.0
    a = R.put_truck(a, TRUCK_X, TRUCK_GY, dome=dome, heads=HEADS)
    a = R.near_trunks(a, 400)
    shake = 2 if (0.8 < t < 0.85 or 1.0 < t < 1.05) else 0                   # door slams
    return look(np.roll(a, shake, 0))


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


def s_drive(t):                              # 1.1  ignition: headlights blast into the fog; it lurches off
    a = truck_bg(t)
    go = max(0.0, t - 0.45)
    tx = TRUCK_X - 150 * go ** 1.8
    on = t > 0.15
    a = R.put_truck(a, tx, TRUCK_GY, t_wheel=go * go * 12, lights=on, brake=0.15 < t < 0.45)
    if on:                                                   # headlight beams lit up in the fog
        Y, X = np.mgrid[0:H, 0:W]
        by = TRUCK_GY - R.TRUCK_H + 55
        bx = tx + 4
        dxp = bx - X
        cone = (dxp > -10) & (np.abs(Y - by - dxp * 0.1) < 4 + np.maximum(dxp, 0) * 0.3)
        g = (np.clip(1 - np.maximum(dxp, 0) / 260.0, 0, 1) * cone * 0.5)[..., None]
        a = a * (1 + g) + g * np.array([70, 70, 60])
    a = R.near_trunks(a, 400)
    shake = int(np.sign(np.sin(t * 70))) if 0.15 < t < 0.5 else 0
    return look(np.roll(a, shake, 0))


# ------------------------------------------------------------------ 10-14 don't look back
def s_brody_back(t):                         # 0.8
    a = E.seq(A.BRODY, t * 0.5)[:, ::-1]
    sh = int(np.sign(np.sin(t * 30))) if int(t * 10) % 2 else 0
    a = np.roll(a, sh, 0)
    a = A.night(a, 0.7, (6, 4, 6))
    yy = np.arange(H)[:, None, None] / H
    red = np.clip((yy - 0.35) / 0.65, 0, 1)
    a = a * (0.75 + 0.25 * red) + np.array([60, 6, 8]) * red * 0.45
    a[:, :18] *= 0.15
    a[:, 18:20] = a[:, 18:20] * 0.5 + np.array([40, 30, 28]) * 0.5
    return A.vignette(a, 0.75)


def road_view(base_dx=900, vy=170):
    a = R.forest(base_dx, 0.45)
    yy, xx = np.mgrid[0:H, 0:W]
    road = (yy > vy) & (np.abs(xx - 108) < 4 + (yy - vy) * 0.9)
    rr = np.clip((yy - vy) / (H - vy), 0, 1)
    a[road] = (np.array([24, 24, 26]) * (0.6 + 0.6 * rr[..., None]))[road]
    return a, yy, xx


def s_road(t):                               # 1.9  behind it: the truck's tail lights pull away
    a, yy, xx = road_view(950, 170)
    u = ease(t / 1.9)
    w = 150 * (1 - u) + 22 * u
    bottom = 330 * (1 - u) + 196 * u
    for k in range(6):                                       # the centre line, painted on the road first
        y0 = 172 + ((k / 6) ** 2) * 210
        a[int(y0):int(y0 + 1 + k), 106:110] = np.array([120, 112, 84])
    a = R.truck_rear(a, 108, bottom, w, brake=0.6 + 0.4 * (np.sin(t * 9) > 0.6))
    # it stands in the road, motionless, black against the red light
    a = R.place(a, R.silhouette(fake_pose(-14)), 62, 46)
    fog = np.clip(1 - np.abs(yy - 300) / 60.0, 0, 1)[..., None] * 0.25
    a = a * (1 - fog) + np.array([40, 20, 26]) * fog
    return A.vignette(a, 0.75)


SIZES = [(0.0, 1, 248), (0.8, 2, 206), (1.5, 3, 190), (2.1, 0, 0)]   # 0: gone into the dark


def window_frame(a, yy, xx, t):
    win = (xx > 14) & (xx < 202) & (yy > 70) & (yy < 300)
    corner = ((np.minimum(xx - 14, 202 - xx) < 10) & (np.minimum(yy - 70, 300 - yy) < 10) &
              (((np.minimum(xx - 14, 202 - xx) - 10) ** 2 + (np.minimum(yy - 70, 300 - yy) - 10) ** 2) > 100))
    inside = win & ~corner
    for y in range(90, 300, 14):
        a[y, 18:198] = a[y, 18:198] * 0.75
    a[inside & (((xx + yy) % 41) < 2)] *= 1.25
    a[~inside] = np.array([6, 5, 6])
    for hx in (60, 156):
        head = ((xx - hx) / 30.0) ** 2 + ((yy - 318) / 34.0) ** 2 < 1
        a[head] = np.array([3, 3, 4])
    return a


def s_rear(t):                               # 3.0  through the rear window: smaller, smaller, gone. Quiet.
    a, yy, xx = road_view(900, 150)
    for k in range(8):
        u = ((k / 8) + t * 0.55) % 1.0
        y0 = 150 + (1 - u) ** 2 * (H - 150)
        a[(yy >= y0) & (yy < y0 + 1 + (1 - u) ** 2 * 10) & (np.abs(xx - 108) < 1 + (1 - u) ** 2 * 3)] = np.array([140, 132, 96])
    j = max(i for i, (ts, _, _) in enumerate(SIZES) if t >= ts)
    _, k, foot = SIZES[j]
    if k:
        rgb, m, ox, oy = fake_pose(-14)
        rgb, m = rgb[::k, ::k], m[::k, ::k]
        fh, fw = m.shape
        X, Y = 108 - (68 - ox) // k, foot - (GY - oy) // k
        reg = a[Y:Y + fh, X:X + fw]
        mm = m[:reg.shape[0], :reg.shape[1]]
        reg[mm] = rgb[:reg.shape[0], :reg.shape[1]][mm]
    calm = 1.0 - 0.6 * ease((t - 2.1) / 0.8)                   # the road empties; the light settles
    red = np.clip((yy - 150) / (H - 150), 0, 1) ** 1.5 * (1.0 - 0.18 * min(j, 3)) * calm
    a = a * (1 + red[..., None] * 0.8) + red[..., None] * np.array([90, 8, 8])
    a = window_frame(a, yy, xx, t)
    a = np.roll(a, int(np.sign(np.sin(t * 23))) if int(t * 8) % 3 == 0 else 0, 0)
    return A.vignette(a, 0.6)


def s_redface(t):                            # 0.45  no warning: its face fills the window, lit red
    fr = A.JAW[8]
    lum = A.lum(fr) / 255.0
    k = 1.0 if t < 0.3 else 1 - ease((t - 0.3) / 0.15)
    a = np.concatenate([lum * 400, lum * 48, lum * 40], 2) * k
    a = A.tilt(a, -10)
    a = A.slip(a, t, 0.5 if t < 0.08 else 0.0, 13)
    a = np.roll(a, [3, -3, 2, -2, 1, 0, 0][min(6, int(t * 30))], 1)              # the hit shakes the frame
    yy, xx = np.mgrid[0:H, 0:W]
    a = window_frame(a, yy, xx, t)
    return A.vignette(a, 0.45)


def s_black(t):
    return E.black()


def s_end(t):                                # 3.2
    c = Canvas(E.TITLE)
    c.rect(14, 180, 202, 250, E.TITLE[300, 100])
    k1, k2, k3 = ease((t - 0.3) / 0.5), ease((t - 1.1) / 0.35), ease((t - 1.7) / 0.5)
    c.ctext("THE END.", 186, (214, 210, 202), k1, "b")
    c.ctext("...OR IS IT?", 200, (196, 60, 52), k2)              # After Dark red
    c.ctext("FOLLOW FOR MORE STORIES", 220, (179, 182, 181), k3)
    c.ctext("FROM THE WATER.", 232, (179, 182, 181), k3)
    a = c.a
    if t < 0.4:
        a = E.fade(a, 1 - t / 0.4)
    return a


SHOTS = [(2.6, s_walk), (1.4, s_grab), (2.0, s_line), (1.3, s_emerge), (1.0, s_smile), (0.6, s_turnrun),
         (float(CHASE_T[-1]), s_chase), (1.4, s_truck), (0.45, s_lock), (1.1, s_drive), (0.8, s_brody_back), (1.9, s_road),
         (3.0, s_rear), (0.45, s_redface), (0.6, s_black), (3.2, s_end)]
NAMES = ["walk", "grab", "line", "emerge", "smile", "turnrun", "chase", "truck", "lock", "drive", "back", "road",
         "rear", "redface", "black", "end"]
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
    g = np.interp(ta, [0, T["emerge"], T["emerge"] + 0.8, T["truck"], T["back"], T["road"], T["rear"], DUR + 1],
                  [1.0, 1.0, 0.35, 0.5, 0.0, 0.3, 0.0, 0.0])
    m.add((nature * g).astype(np.float32), 0)
    drone = (np.sin(2 * np.pi * 55 * ta) + 0.45 * np.sin(2 * np.pi * 82.4 * ta) + 0.2 * np.sin(2 * np.pi * 110.6 * ta)) * 0.024
    high = np.sin(2 * np.pi * 622.3 * ta + 0.4 * np.sin(ta * 1.3)) * 0.007
    lull = T["rear"] + 2.1                                                  # the false calm before the hit
    mg = np.interp(ta, [0, 2.0, T["emerge"], T["smile"], T["chase"], T["lock"], T["rear"], lull, lull + 0.6, DUR + 1],
                   [0.2, 0.6, 1.0, 1.7, 1.3, 0.8, 1.1, 0.6, 0.0, 0.0])
    hg = np.interp(ta, [0, T["emerge"], T["smile"], T["turnrun"], T["rear"], lull, lull + 0.5, DUR + 1],
                   [0, 0.3, 1.2, 0.5, 0.8, 0.3, 0, 0])
    m.add((drone * mg + high * hg).astype(np.float32), 0)
    # 1 walk
    for i, k in enumerate(np.arange(0.12, 2.2, 0.295)):
        m.add(E.gravel(200 + i) * 0.55, T["walk"] + k, 0.1 if i % 2 else -0.1)
    m.add(A.breath(0.9, 1.2, 0.03, 9), T["walk"] + 2.2)
    # 2 grab
    m.add(A.crack(11, 0.18), T["grab"] + 0.12, 0.3)
    m.add(E.lowpass(E.noise(int(SR * 0.25), 12), 2) * np.hanning(int(SR * 0.25)) * 0.12, T["grab"] + 0.1, 0.25)
    m.add(thump(0.25, 90, 0.12, 4), T["grab"] + 0.42, 0.15)                 # hand lands on his shoulder
    m.add(A.breath(0.5, 3.0, 0.06, 4), T["grab"] + 0.44)
    # 3 line
    m.add(E.reverb(line, 0.5, 0.12, 3) * 1.15, T["line"] + 0.1)
    # 4-5 it is there
    m.add(A.crack(21, 0.1), T["emerge"] + 0.4, 0.6)
    # 6 chase
    for i, k in enumerate(np.arange(T["turnrun"] + 0.15, T["truck"] + 0.95, 0.15)):
        m.add(E.gravel(300 + i) * 0.85, k, -0.3 if i % 2 else 0.3)
        if i % 4 == 2:
            m.add(A.crack(500 + i, 0.1), k + 0.03, (i % 5 - 2) / 3)
    m.add(A.breath(T["truck"] + 1.0 - T["turnrun"], 4.4, 0.07, 14), T["turnrun"], -0.15)
    m.add(A.breath(T["truck"] + 1.0 - T["turnrun"], 5.1, 0.06, 15), T["turnrun"] + 0.1, 0.15)
    for tj in JUMP_TIMES:                                                   # each time it is closer
        m.add(A.crack(int(tj * 100) + 7, 0.32), T["chase"] + tj, 0.45)
        m.add(thump(0.18, 45, 0.3, int(tj * 10)), T["chase"] + tj, 0.0)
    # 7-8 doors, lock
    m.add(thump(0.42, 55, 0.4, 5), T["truck"] + 0.8, -0.2)
    m.add(thump(0.38, 62, 0.4, 6), T["truck"] + 1.0, -0.1)
    m.add(A.breath(1.4, 4.0, 0.05, 16), T["truck"] + 0.85)
    m.add(thump(0.45, 140, 0.1, 8), T["lock"] + 0.15)
    # 9 engine, away
    m.add(E.lowpass(E.noise(int(SR * 0.35), 30), 4) * 0.2 * np.hanning(int(SR * 0.35)), T["drive"] + 0.02)
    ed = T["black"] - T["drive"] - 0.1
    eng = engine(ed, 28, 50, 0.075)
    tt_ = np.arange(len(eng)) / SR
    L0 = lull - T["drive"] - 0.15
    env = np.interp(tt_, [0, 0.12, 0.45, 1.0, T["road"] - T["drive"], T["road"] - T["drive"] + 1.9, L0, L0 + 0.7, ed],
                    [0, 1, 0.8, 1.3, 1.0, 0.25, 0.4, 0.06, 0.06])        # recedes, then only a low hum
    m.add((eng * env).astype(np.float32), T["drive"] + 0.15)
    gravel_roll = E.lowpass(E.noise(int(SR * 1.2), 66), 5) * 0.09
    m.add(gravel_roll * np.hanning(len(gravel_roll)), T["drive"] + 0.45, -0.3)
    m.add(A.breath(1.2, 1.0, 0.035, 21), lull + 0.1)                       # Brody breathes out. Safe.
    # the hit: a sub boom, a burst of noise and a dissonant high cluster, all at once, no build-up
    tf = np.arange(int(SR * 1.1)) / SR
    boom = np.sin(2 * np.pi * (52 - 20 * tf) * tf) * np.exp(-tf * 4.5) * 0.9
    burst = E.lowpass(E.noise(len(tf), 99), 3) * np.exp(-tf * 9) * 0.9
    clus = sum(np.sin(2 * np.pi * fq * tf + 3 * np.sin(2 * np.pi * 7.3 * tf)) for fq in (1244.5, 1318.5, 1396.9, 1864.7)) \
        * np.exp(-tf * 3.2) * 0.12
    hit = (boom + burst + clus) * 0.9 * np.minimum(1, tf / 0.006)          # 6 ms attack: no encoder overshoot
    m.add(hit.astype(np.float32), T["redface"], 0.0, 1.0)
    m.add(A.breath(0.8, 3.0, 0.05, 18), T["back"])
    i0 = int((T["black"] + 0.45) * SR)                                      # let the hit ring into the black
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
    st = st / max(1e-6, np.abs(st).max()) * 0.80
    st = 0.62 * np.tanh(st * 2.8 / 0.62)                                     # gain + soft limit here, not in ffmpeg
    # the scare is the loudest moment, but kept below the level where the AAC encoder overshoots
    tt_ = np.arange(len(st)) / SR
    duck = 1 - 0.42 * np.clip(1 - np.abs(tt_ - (T["redface"] + 0.5)) / 0.62, 0, 1) ** 0.3
    return st * duck[:, None]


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
                             "-af", "alimiter=limit=0.8:attack=2:release=50:level=disabled",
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
