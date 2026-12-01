"""FISHWAY action library v2 - reusable character + fishing animation built ONLY from the
master-sheet poses (never redrawn, never non-integer scaled).

What it gives every reel:
  * Angler: draw a character with a real float rod in hand (cork handle, spinning reel,
    tapered blank), with body acting on top of the pose (slump, squash, hop, tremble, bob).
  * cast(): a recognisable overhead cast built from 4 pose keys
        ready (idle) -> load (rod back over the shoulder) -> drive -> follow-through,
    with the float flying out on a looping line and landing with a plop.
  * retrieve / hookset / fight states; float states: drift, dip, gone.
  * Fish: rise-roll (head, dorsal, tail break the surface), shadow swimming, bolt (spooked),
    leap (envlib.Steelhead), thrash at the end of a tight line.
  * FX: sweat, Zzz, cold breath, snow on caps, startle lines.
  * SFX: rod whoosh, float plop, reel ratchet, drag scream, heavy/soft footsteps.

Pose edits are limited to removing/offsetting whole pixel rows, so no new colours or
redesigns are ever introduced (see validate_ops()).
"""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from pixelstudio import SR, sprite

# --------------------------------------------------------------------------- hand anchors
# Approximate front-hand positions read off the sheet; snapped to the skin pixels at runtime.
HAND_GUESS = {
    "brody_idle": (83, 108), "brody_cheer": (100, 55), "brody_pump": (95, 58), "brody_point": (113, 68),
    "brody_react": (95, 105), "brody_agree": (80, 105), "brody_think": (60, 60), "brody_laugh": (85, 105),
    "brody_talk_a": (108, 76), "brody_talk_b": (112, 76),
    "cal_idle": (63, 104), "cal_point": (96, 60), "cal_think": (45, 62), "cal_react": (65, 108),
    "cal_excited": (77, 63), "cal_talk_a": (88, 85), "cal_talk_b": (84, 85), "cal_nod": (63, 104),
}
HIP = {"cal": 0.64, "brody": 0.66}


def _is_skin(px):
    r, g, b = int(px[0]), int(px[1]), int(px[2])
    return px[3] > 0 and r > 185 and 110 < g < 205 and 70 < b < 170 and r > g > b


@lru_cache(None)
def hand(name):
    """Front-hand pixel of a pose (unflipped sprite coords), snapped to the skin centroid."""
    gx, gy = HAND_GUESS[name]
    a = np.array(sprite(name))
    pts = [(x, y) for y in range(max(0, gy - 10), min(a.shape[0], gy + 11))
           for x in range(max(0, gx - 10), min(a.shape[1], gx + 11)) if _is_skin(a[y, x])]
    if not pts:
        return gx, gy
    xs, ys = zip(*pts)
    return int(round(np.mean(xs))), int(round(np.mean(ys)))


# --------------------------------------------------------------------------- body acting
CLEAN = {"brody_pump"}          # poses whose baked-in "!" marks must go when used mid-action


@lru_cache(None)
def clean(name):
    """Pose without detached effect marks (small alpha islands such as the yellow '!' lines)."""
    from scipy.ndimage import label
    a = np.array(sprite(name))
    lab, n = label(a[..., 3] > 0)
    sizes = np.bincount(lab.ravel())
    for k in range(1, n + 1):
        if sizes[k] < 80:
            a[lab == k] = 0
    return Image.fromarray(a)


def pose(name):
    return clean(name) if name in CLEAN else sprite(name)


FACE_ROWS = {"cal": (26, 60), "brody": (24, 62)}     # rows holding eyes/mouth/beard (not the cap brim)


@lru_cache(None)
def face_swap(base_name, donor_name):
    """Lip-sync on any body pose: copy the face rows of a talking pose (official pixels only)
    onto the base pose, aligned on the cap so the head never shifts."""
    c = base_name.split("_")[0]
    base, donor = np.array(pose(base_name)), np.array(pose(donor_name))
    top = 24
    bm, dm = base[:top, :, 3] > 0, donor[:top, :, 3] > 0
    best, off = -1, (0, 0)
    for dy in range(-4, 5):
        for dx in range(-14, 15):
            sh = np.zeros_like(bm)
            ys, xs = np.where(dm)
            yy, xx = ys + dy, xs + dx
            ok = (yy >= 0) & (yy < top) & (xx >= 0) & (xx < bm.shape[1])
            sh[yy[ok], xx[ok]] = True
            score = (sh & bm).sum() - 0.5 * (sh ^ bm).sum()
            if score > best:
                best, off = score, (dy, dx)
    dy, dx = off
    r0, r1 = FACE_ROWS[c]
    out = base.copy()
    head_cols = np.where(bm.any(0))[0]
    c0, c1 = head_cols.min(), head_cols.max()
    for y in range(r0, r1):
        sy = y - dy
        if not 0 <= sy < donor.shape[0]:
            continue
        for x in range(c0, c1 + 1):
            sx = x - dx
            if 0 <= sx < donor.shape[1] and donor[sy, sx, 3] > 0 and base[y, x, 3] > 0:
                out[y, x] = donor[sy, sx]
    return Image.fromarray(out)

def slump(spr, n, hip):
    """Tired posture: drop everything above the hip by n rows (rows at the waist removed)."""
    if n <= 0:
        return spr
    a = np.array(spr)
    hy = int(a.shape[0] * hip)
    keep = list(range(0, hy - n)) + list(range(hy, a.shape[0]))
    b = np.zeros_like(a)
    b[n:] = a[keep]
    return Image.fromarray(b)


def squash(spr, n):
    """Anticipation/landing squash: remove n evenly spaced rows (whole rows only)."""
    if n <= 0:
        return spr
    a = np.array(spr)
    h = a.shape[0]
    drop = set(np.linspace(h * 0.25, h * 0.75, n).astype(int))
    rows = [r for r in range(h) if r not in drop]
    b = np.zeros_like(a)
    b[h - len(rows):] = a[rows]
    return Image.fromarray(b)


def hop(t, t0, height=8, dur=0.32):
    """Startle hop: integer px above the ground at time t for a hop starting at t0."""
    u = (t - t0) / dur
    return int(round(height * 4 * u * (1 - u))) if 0 <= u <= 1 else 0


def bob(t, period=1.4, amp=1):
    return int(round(amp * (0.5 + 0.5 * np.sin(2 * np.pi * t / period))))


def tremble(t, amp=1):
    return int(amp * ((int(t * 24) % 2) * 2 - 1))


# --------------------------------------------------------------------------- rod / line / float
ROD_DARK, ROD_LIT, CORK, REEL = (34, 30, 32, 255), (112, 104, 98, 255), (196, 160, 112, 255), (96, 102, 110, 255)
LINE = (232, 234, 224, 210)


def rod_points(hx, hy, ang, sgn, L=96, bend=0.0, butt=14, n=10):
    """Points from butt -> tip. ang: degrees above horizontal (forward = facing side).
    bend > 0 curls the tip down/forward (fish on), < 0 the other way (rod loading in a cast)."""
    a = np.radians(ang)
    pts = [(hx - sgn * np.cos(a) * butt, hy + np.sin(a) * butt)]
    x, y = hx, hy
    pts.append((x, y))
    seg = L / n
    for k in range(1, n + 1):
        u = k / n
        ak = a - np.radians(bend * 75 * u * u)
        x += sgn * np.cos(ak) * seg
        y -= np.sin(ak) * seg
        pts.append((x, y))
    return pts


def draw_rod(img, hx, hy, ang, sgn, L=96, bend=0.0):
    pts = rod_points(hx, hy, ang, sgn, L, bend)
    d = ImageDraw.Draw(img, "RGBA")
    d.line(pts[:2], fill=CORK, width=2)                                   # cork handle behind the hand
    d.line(pts[1:7], fill=ROD_DARK, width=2)                              # butt section
    d.line(pts[6:], fill=ROD_DARK, width=1)                               # tapered tip
    d.line([(p[0], p[1] - 1) for p in pts[1:6]], fill=ROD_LIT, width=1)   # lit edge
    rx, ry = hx - sgn * 4, hy + 2                                         # spinning reel under the rod
    d.rectangle([rx - 2, ry, rx + 2, ry + 3], fill=REEL, outline=(30, 32, 36, 255))
    for k in range(2, 9, 2):                                              # guides
        d.point(pts[k], fill=(200, 204, 210, 255))
    return pts[-1]


def draw_line(img, a, b, sag=6, colour=LINE):
    (x0, y0), (x1, y1) = a, b
    mx, my = (x0 + x1) / 2, max(y0, y1) + sag
    pts = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1,
            (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1) for u in np.linspace(0, 1, 14)]
    ImageDraw.Draw(img, "RGBA").line(pts, fill=colour, width=1)


def draw_float(img, x, y, state="drift", age=0.0):
    """FISHWAY-style balsa stick float. y = waterline. state: air | drift | dip | gone."""
    d = ImageDraw.Draw(img, "RGBA")
    x, y = int(round(x)), int(round(y))
    if state == "air":
        d.rectangle([x - 1, y - 8, x, y - 7], fill=(240, 86, 56, 255))
        d.point((x, y - 6), fill=(20, 20, 20, 255))
        d.rectangle([x - 1, y - 6, x, y], fill=(243, 233, 210, 255))
        return
    if state == "gone":
        r = 3 + age * 14
        if age < 1.2:
            d.ellipse([x - r, y - r / 3, x + r, y + r / 3], outline=(230, 236, 240, int(200 * (1 - age / 1.2))))
        return
    vis = 5 if state == "drift" else 2                                    # dip: only the red tip shows
    bobv = int(round(np.sin(age * 5) * 0.6)) if state == "drift" else 0
    top = y - vis + bobv
    d.rectangle([x - 1, top, x, top + 1], fill=(240, 86, 56, 255))
    if vis > 2:
        d.point((x, top + 2), fill=(20, 20, 20, 255))
        d.rectangle([x - 1, top + 2, x - 1, y + bobv], fill=(243, 233, 210, 255))
    d.ellipse([x - 4, y, x + 4, y + 2], outline=(220, 230, 235, 110))


# --------------------------------------------------------------------------- cast cycle
CAST_POSES = {
    "brody": dict(ready="brody_idle", load="brody_cheer", drive="brody_pump", follow="brody_point", hold="brody_point"),
    "cal": dict(ready="cal_idle", load="cal_think", drive="cal_point", follow="cal_point", hold="cal_point"),
}


def _ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def cast(c, t, dur=1.4, power=1.0):
    """State of one overhead cast at local time t (0..dur, then holds).
    Returns dict(pose, ang, bend, flight) where flight is None before release, 0..1 while
    the float is in the air, and >=1 once it has landed."""
    P = CAST_POSES[c]
    u = t / dur
    top = 95 + 65 * power                                                 # how far back the rod loads
    if u < 0.08:
        return dict(pose=P["ready"], ang=50, bend=0, flight=None)
    if u < 0.34:                                                          # lift + back cast
        k = _ease((u - 0.08) / 0.26)
        return dict(pose=P["load"], ang=50 + (top - 50) * k, bend=-0.10 * k, flight=None)
    if u < 0.46:                                                          # drive forward, rod loads
        k = _ease((u - 0.34) / 0.12)
        return dict(pose=P["drive"], ang=top - (top - 85) * k, bend=-0.35, flight=None)
    if u < 0.60:                                                          # follow-through, release
        k = _ease((u - 0.46) / 0.14)
        fl = max(0.0, (u - 0.50) / 0.34)
        return dict(pose=P["follow"], ang=85 - 63 * k, bend=0.15 * (1 - k), flight=fl if u >= 0.50 else None)
    fl = (u - 0.50) / 0.34
    k = _ease((u - 0.60) / 0.40)
    return dict(pose=P["hold"], ang=22 + 18 * k, bend=0, flight=fl)


def flight_pos(tip, land, k, arc=46):
    """Float position flying from the rod tip to the landing spot (k 0..1)."""
    k = min(1.0, max(0.0, k))
    x = tip[0] + (land[0] - tip[0]) * k
    y = tip[1] + (land[1] - tip[1]) * k - arc * np.sin(np.pi * k)
    return x, y


# --------------------------------------------------------------------------- angler
class Angler:
    """One character on a RiverWorld: pose + acting + rod."""

    def __init__(self, c, world, x, facing_left=False, y=None, rod_len=96):
        self.c, self.w, self.x, self.left = c, world, x, facing_left
        self.y = world.bank_y if y is None else y
        self.rod_len = rod_len

    def body(self, name, slump_n=0, squash_n=0, talk=None):
        s = face_swap(name, talk) if talk else pose(name)
        s = slump(s, slump_n, HIP[self.c])
        return squash(s, squash_n)

    def hand_world(self, name, spr, dx=0, lift=0, slump_n=0, squash_n=0):
        if name not in HAND_GUESS:                                       # pose without a free hand
            return self.x + dx, self.y - lift - spr.height * 0.6
        hx, hy = hand(name)
        hipy = sprite(name).height * HIP[self.c]
        if hy < hipy:
            hy += slump_n
        hy += squash_n * (1 - hy / sprite(name).height)
        if self.left:
            hx = spr.width - 1 - hx
        return self.x + dx - spr.width / 2 + hx, self.y - lift - spr.height + hy

    def draw(self, img, t, name, rod=None, dx=0, lift=0, slump_n=0, squash_n=0, wade=None, talk=None):
        """rod: None or dict(ang, bend). wade: waterline y (feet below it are submerged).
        talk: a talking pose whose face is swapped onto this body (lip-sync without losing the action).
        Returns the rod tip position (or the hand when there is no rod)."""
        spr = self.body(name, slump_n, squash_n, talk)
        if wade is not None:
            self.w.place_wading(img, spr, self.x + dx, t, wade, self.y - lift, face_left=self.left)
        else:
            self.w.place(img, spr, self.x + dx, t, y=self.y - lift, face_left=self.left)
        hx, hy = self.hand_world(name, spr if not self.left else spr, dx, lift, slump_n, squash_n)
        if rod is None:
            return hx, hy
        return draw_rod(img, hx, hy, rod["ang"], -1 if self.left else 1, self.rod_len, rod.get("bend", 0))

    # ---- fishing routines
    def cast_and_drift(self, img, t, tl, land, dur=1.4, power=1.0, drift=-6.0, hold_pose=None, hold_ang=None,
                       float_state="drift", **body):
        """One full cast at local time tl, then the float drifts downstream (px/s, - = left).
        Returns dict(float=(x, y) or None, tip, landed=bool, age=seconds since landing)."""
        st = cast(self.c, tl, dur, power)
        pose = st["pose"]
        land_t = dur * 0.84
        if tl > dur and hold_pose:
            pose = hold_pose
        rod = dict(ang=hold_ang if (tl > dur and hold_ang is not None) else st["ang"], bend=st["bend"])
        tip = self.draw(img, t, pose, rod=rod, **body)
        if st["flight"] is None:                                         # float hanging under the tip
            fpos = (tip[0], tip[1] + 12)
            draw_line(img, tip, fpos, sag=0)
            draw_float(img, fpos[0], fpos[1] + 6, "air")
            return dict(float=None, tip=tip, landed=False, age=0)
        if tl < land_t:
            fpos = flight_pos(tip, land, st["flight"])
            draw_line(img, tip, fpos, sag=-4)
            draw_float(img, fpos[0], fpos[1], "air")
            return dict(float=None, tip=tip, landed=False, age=0)
        age = tl - land_t
        fx, fy = land[0] + drift * age, land[1]
        draw_line(img, tip, (fx, fy - 4), sag=10)
        draw_float(img, fx, fy, float_state, age)
        return dict(float=(fx, fy), tip=tip, landed=True, age=age)

    def fish_on(self, img, t, pose, fish_xy, ang=95, bend=0.9, **body):
        """Hooked: rod high and bent toward the fish, line tight."""
        tip = self.draw(img, t, pose, rod=dict(ang=ang, bend=bend), **body)
        draw_line(img, tip, fish_xy, sag=0, colour=(240, 242, 234, 240))
        return tip


# --------------------------------------------------------------------------- fish
def _steelhead(facing_right=True):
    from envlib import Steelhead
    f = Steelhead.frame(0)
    return f.transpose(Image.FLIP_LEFT_RIGHT) if facing_right else f


def fish_roll(img, cx, wy, u, facing_right=True, water=(46, 70, 104)):
    """A steelhead rolling at the surface (u 0..1): nose, dorsal, then tail break the water
    in a porpoise arc. wy = surface y at that spot. Below-surface pixels are darkened."""
    if not 0 <= u <= 1:
        return
    sgn = 1 if facing_right else -1
    f = _steelhead(facing_right)
    ang = (-28 + 56 * u) * sgn                                           # nose up -> nose down
    fr = f.rotate(ang, expand=True, resample=Image.NEAREST)
    x = cx + sgn * (-18 + 36 * u)
    y = wy + 7 - 9 * np.sin(np.pi * u)
    layer = Image.new("RGBA", img.size)
    layer.alpha_composite(fr, (int(x - fr.width / 2), int(y - fr.height / 2)))
    a = np.array(layer)
    under = np.zeros(a.shape[:2], bool)
    under[int(wy) + 1:] = True
    a[under, :3] = (a[under, :3] * 0.25 + np.array(water) * 0.75).astype(np.uint8)
    a[under, 3] = (a[under, 3] * 0.55).astype(np.uint8)
    img.alpha_composite(Image.fromarray(a))
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(8):                                                    # droplets as it breaks
        for base, age in ((cx - sgn * 14, u), (cx + sgn * 14, u - 0.7)):
            if 0 < age < 0.3:
                ang2 = k * 0.4 + 0.3
                d.point((base + np.cos(ang2) * 9 * age / 0.3, wy - np.sin(ang2) * 8 * age / 0.3 + 10 * (age / 0.3) ** 2),
                        fill=(236, 244, 250, 220))


def fish_shadow(img, x, y, t, length=26, facing_right=True, alpha=90):
    """Dark fish shape just under the surface, tail sweeping."""
    d = ImageDraw.Draw(img, "RGBA")
    sgn = 1 if facing_right else -1
    for k in range(length):
        u = k / (length - 1)
        th = 3.2 * np.sin(np.pi * min(1, u * 1.1)) + 0.6
        sway = np.sin(t * 9 - u * 3) * 2.2 * u * u
        xx = x - sgn * k
        d.line([xx, y - th + sway, xx, y + th + sway], fill=(10, 16, 22, alpha))


def thrash(img, x, y, t, intensity=1.0):
    """Hooked fish fighting at the surface: churning spray at the end of the line."""
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(int(t * 30))
    for _ in range(int(18 * intensity)):
        a = rng.uniform(0, np.pi)
        r = rng.uniform(2, 12) * intensity
        d.point((x + np.cos(a) * r * 1.4, y - np.sin(a) * r), fill=(236, 244, 250, 230))
    d.ellipse([x - 10, y - 2, x + 10, y + 3], outline=(230, 238, 242, 160))


# --------------------------------------------------------------------------- fx
def sweat(img, x, y, t, period=0.9):
    u = (t % period) / period
    d = ImageDraw.Draw(img, "RGBA")
    yy = y + u * 8
    d.point((x, yy), fill=(150, 210, 245, 255))
    d.rectangle([x - 1, yy + 1, x + 1, yy + 2], fill=(150, 210, 245, int(255 * (1 - u))))


def zzz(img, x, y, t, font_):
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(3):
        u = ((t * 0.8 + k / 3) % 1)
        d.text((x + u * 14 + k * 2, y - u * 22), "z", font=font_, fill=(235, 238, 245, int(255 * (1 - u))))


def breath(img, x, y, t, period=1.6, sgn=1):
    """Cold-weather breath puff drifting from the mouth."""
    u = (t % period) / period
    if u > 0.55:
        return
    k = u / 0.55
    d = ImageDraw.Draw(img, "RGBA")
    r = 2 + k * 6
    cx = x + sgn * (3 + k * 10)
    d.ellipse([cx - r, y - r * 0.6 - k * 4, cx + r, y + r * 0.6 - k * 4], fill=(236, 240, 246, int(120 * (1 - k))))


def startle(img, x, y, age):
    """Comic shock lines around a head for 0.4 s."""
    if not 0 <= age < 0.4:
        return
    d = ImageDraw.Draw(img, "RGBA")
    k = age / 0.4
    for a in np.linspace(-2.6, -0.5, 5):
        r0, r1 = 12 + k * 6, 18 + k * 8
        d.line([x + np.cos(a) * r0, y + np.sin(a) * r0, x + np.cos(a) * r1, y + np.sin(a) * r1],
               fill=(255, 226, 120, int(255 * (1 - k))), width=2)


def snow_cap(img, x0, y0, w):
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(int(x0), int(x0 + w), 2):
        d.point((x, y0), fill=(244, 246, 250, 255))
        if (x // 2) % 3 == 0:
            d.point((x + 1, y0 - 1), fill=(244, 246, 250, 255))


# --------------------------------------------------------------------------- sfx
def _noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n).astype(np.float32)


def whoosh(dur=0.32, vol=0.22, seed=7):
    n = int(SR * dur)
    x = _noise(n, seed)
    x = np.convolve(x, np.ones(9) / 9, "same")
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return (x * env * vol).astype(np.float32)


def plop(vol=0.35):
    t = np.arange(int(SR * 0.18)) / SR
    f = 900 * np.exp(-t * 18) + 220
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22) * vol).astype(np.float32)


def ratchet(dur=0.8, rate=26, vol=0.10):
    out = np.zeros(int(SR * dur), np.float32)
    click = (_noise(160, 3) * np.exp(-np.arange(160) / 30)).astype(np.float32)
    for k in range(int(dur * rate)):
        i = int(k / rate * SR)
        out[i:i + 160] += click[: len(out) - i] * vol
    return out


def drag(dur=1.4, vol=0.16):
    """Reel drag screaming as a fish runs: accelerating clicks."""
    out = np.zeros(int(SR * dur), np.float32)
    click = (_noise(120, 9) * np.exp(-np.arange(120) / 18)).astype(np.float32)
    t, k = 0.0, 0
    while t < dur:
        i = int(t * SR)
        out[i:i + 120] += click[: len(out) - i] * vol
        t += max(0.008, 0.04 - k * 0.002)
        k += 1
    return out


def thud(vol=0.22, seed=11):
    """Heavy boot on gravel."""
    t = np.arange(int(SR * 0.16)) / SR
    low = np.sin(2 * np.pi * 70 * t) * np.exp(-t * 30)
    grit = np.convolve(_noise(len(t), seed), np.ones(3) / 3, "same") * np.exp(-t * 40) * 0.5
    return ((low + grit) * vol).astype(np.float32)


# --------------------------------------------------------------------------- validation
def validate_ops(names=("brody_idle", "brody_cheer", "brody_point", "cal_idle", "cal_point", "cal_arms_crossed")):
    """Every acting op must only reuse the pose's own colours (no repainting)."""
    report = []
    for n in names:
        base = sprite(n)
        cols = set(map(tuple, np.array(base).reshape(-1, 4)[np.array(base).reshape(-1, 4)[:, 3] > 0][:, :3]))
        c = n.split("_")[0]
        for label, img in [("slump4", slump(base, 4, HIP[c])), ("squash3", squash(base, 3))]:
            a = np.array(img).reshape(-1, 4)
            new = set(map(tuple, a[a[:, 3] > 0][:, :3])) - cols
            report.append((n, label, len(new) == 0, img.size == base.size))
        report.append((n, "hand", hand(n) if n in HAND_GUESS else None, True))
    return report


if __name__ == "__main__":
    for r in validate_ops():
        print(r)
