"""FISHWAY AFTER DARK - EP05 'IT LEARNED' (26 s). Continues directly from EP04 'DON'T ANSWER'.

Same pipeline as EP04: every picture is EP03's own art (216x384 grid, shown at 5x), reused through
ep04.py. Real Cal = his blue tones. Fake Cal = EP03's grey impostor grade.

 A  0.0- 3.0  Real Cal walks the dark bank. His own voice ahead: "One more cast." He stops.
 B  3.0- 7.0  Through the reeds: Brody pinned at the treeline, Fake Cal in front of him practising
              faces - head tilts, the smile comes, goes, comes back. "One more cast." (identical take)
 C  7.0- 9.0  Brody, whispering: "It's practicing."
 D  9.0-11.0  The face settles into a perfectly normal Cal. It turns toward the reeds.
 E 11.0-15.0  In Brody's exact voice: "Cal? Over here." The features slip and settle. Real Cal realises.
 F 15.0-20.0  He pulls Brody away; they run. Behind them it stands still... its head snaps round...
              then it follows in stop-start jumps, never like a person running.
 G 20.0-22.8  The trail. Ahead of them, in the dark: "One more cast." Cut to black.
 H 22.8-26.0  End card.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(HERE, "..", "ep04"))
import ep04 as E  # noqa: E402  (reuses EP04 plates, font, canvas and audio helpers)

W, H, UP, FPS, SR = E.W, E.H, E.UP, E.FPS, E.SR
PREVIEW = "--preview" in sys.argv
Canvas, ease, pan, seq, fade, black = E.Canvas, E.ease, E.pan, E.seq, E.fade, E.black
E.G["X"] = ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"]

CAL_A = E.CAL_A                                                    # Real Cal, medium
CAL_B = E.CAL_B                                                    # Cal close, turning to look left
FAKE = E.FAKE                                                      # impostor close (same framing as CAL_B)
JAW = [E.plate(f"fake_{k:02d}") for k in range(17, 30)]            # tighter open-jaw frames: flashes only
BRODY = [E.plate(f"cal_a_{k:02d}") for k in range(18, 36)]         # Brody medium (EP03)
WIDE = E.WIDE
SUB = (231, 223, 210)


# ------------------------------------------------------------------ grades
def lum(a):
    return (0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2])[..., None]


def impostor(a, k=1.0):
    """EP03's impostor grade: drained of colour, cold grey. k=0.45 reads as 'almost normal'."""
    g = lum(a) * np.array([0.84, 0.91, 1.04]) * 0.92
    return a * (1 - k) + g * k


def night(a, k=0.75, tint=(4, 8, 14)):
    return a * k + np.array(tint) * (1 - k)


def vignette(a, s=0.55):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
    return a * (1 - np.clip(d - 0.45, 0, 1)[..., None] * s * 1.6)


# ------------------------------------------------------------------ wide plate: sprites + clean background
def _wide_layers():
    a = WIDE
    strip = a[:, 0:26]
    tile = np.concatenate([strip, strip[:, ::-1]] * 5, axis=1)
    bg = a.copy()
    bg[150:336, 26:216] = tile[150:336, 0:190]
    d = np.abs(a - bg).sum(2)
    yy = np.arange(H)[:, None]
    # Cal: bright parts strict, dark trousers looser
    m = d > np.where(yy < 280, 50, 18)
    m[:, :38] = 0; m[:, 97:] = 0; m[:210] = 0; m[324:] = 0
    m[280:, 90:] = 0
    m = nd.binary_fill_holes(nd.binary_closing(m, iterations=1))
    lab, n = nd.label(m)
    s = nd.sum(m, lab, range(1, n + 1))
    cal = np.isin(lab, 1 + np.where(s > 200)[0])
    # Brody
    m = d > 50
    m[:, :96] = 0; m[:190] = 0; m[330:] = 0
    m = nd.binary_fill_holes(nd.binary_closing(m, iterations=1))
    lab, n = nd.label(m)
    s = nd.sum(m, lab, range(1, n + 1))
    brody = np.isin(lab, 1 + np.where(s > 300)[0])
    brody = nd.binary_fill_holes(nd.binary_closing(brody, iterations=2))
    return bg, cal, brody


BG, CAL_M, BRODY_M = _wide_layers()
BGTILE = BG[:, 26:216]                                             # seamless (mirrored) forest strip
NECK = (66, 262)                                                   # Cal's neck on the wide plate


def sprite_rotate(rgb, mask, deg, pivot, top=None):
    """Rotate the part of a sprite above `top` about `pivot` on the art grid (nearest: no new pixels)."""
    if deg == 0:
        return rgb, mask
    top = pivot[1] if top is None else top
    im = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    mk = Image.fromarray((mask * 255).astype(np.uint8))
    head = mask.copy(); head[top:] = 0
    hm = Image.fromarray((head * 255).astype(np.uint8))
    r_im = np.asarray(im.rotate(deg, Image.NEAREST, center=pivot)).astype(np.float32)
    r_hm = np.asarray(hm.rotate(deg, Image.NEAREST, center=pivot)) > 127
    out, om = rgb.copy(), mask.copy()
    om[:top] = 0
    om |= r_hm
    out[r_hm] = r_im[r_hm]
    return out, om
    del mk


def put(base, rgb, mask, dx=0, dy=0):
    m = np.roll(np.roll(mask, dx, 1), dy, 0)
    s = np.roll(np.roll(rgb, dx, 1), dy, 0)
    out = base.copy()
    out[m] = s[m]
    return out


# ------------------------------------------------------------------ foreground vegetation
def _blades(seed, n, sides=True):
    rng = np.random.default_rng(seed)
    bl = []
    for i in range(n):
        if sides:
            x = rng.uniform(-14, 58) if i % 2 == 0 else rng.uniform(158, 230)
        else:
            x = rng.uniform(-14, 230)
        kind = rng.choice(["reed", "reed", "leaf", "grass"])
        bl.append(dict(x=x, kind=kind, h=rng.uniform(150, 340) if kind != "grass" else rng.uniform(40, 110),
                       bend=rng.uniform(18, 60) * rng.choice([-1, 1]), w=rng.uniform(3, 7),
                       ph=rng.uniform(0, 6.3), sp=rng.uniform(0.6, 1.4), tone=rng.uniform(0.0, 1.0)))
    return bl


def _blade_poly(b, x0, t, sway):
    """A tapered, curving blade: wide at the root, a point at the tip."""
    left, right = [], []
    n = 12
    for k in range(n + 1):
        u = k / n
        sw = np.sin(t * b["sp"] + b["ph"]) * 4 * sway * u * u
        cx = x0 + b["bend"] * u ** 2.2 + sw
        cy = H + 6 - b["h"] * u * (1 - 0.18 * u * (b["kind"] == "leaf"))
        hw = b["w"] * (1 - u) ** 0.8 * 0.5 + 0.5
        if b["kind"] == "leaf":
            hw *= 1.6 * np.sin(np.pi * min(1.0, u * 1.15 + 0.08)) + 0.3
        left.append((cx - hw, cy))
        right.append((cx + hw, cy))
    return left + right[::-1]


def reeds(a, t, blades, dx=0.0, sway=1.0, col=(4, 6, 9), rim=(30, 44, 60), wrap=False):
    """Near-camera reeds and grass on the art grid: tapered silhouettes, a cold moonlit edge."""
    ims = [Image.new("L", (W + 80, H), 0) for _ in range(2)]
    ds = [ImageDraw.Draw(im) for im in ims]
    for b in blades:
        x0 = b["x"] + dx
        if wrap:
            x0 = (x0 + 40) % (W + 80) - 40
        ds[int(b["tone"] > 0.6)].polygon(_blade_poly(b, x0 + 40, t, sway), fill=255)
    out = a.copy()
    for li, im in enumerate(ims):
        m = np.asarray(im)[:, 40:40 + W] > 0
        edge = m & ~np.roll(m, -1, 1) & (np.arange(H)[:, None] > 90)
        c = np.array(col) * (1.0 + 0.9 * li)
        out[m] = c
        out[edge] = out[edge] * 0.3 + np.array(rim) * (0.5 + 0.5 * li) * 0.7
    return out


SIDE = _blades(11, 26)
BANK = _blades(12, 14, sides=False)
WHIP = _blades(13, 10, sides=False)


# ------------------------------------------------------------------ face tools
def tilt(a, deg, pivot=(108, 300), top=None):
    """Head tilt on a close-up: rotate the frame about the neck, keep the body below `top`."""
    if deg == 0:
        return a
    top = pivot[1] if top is None else top
    r = np.asarray(Image.fromarray(a.clip(0, 255).astype(np.uint8)).rotate(deg, Image.NEAREST, center=pivot))
    r = r.astype(np.float32)
    out = a.copy()
    k = np.clip((top - np.arange(H)) / 14.0, 0, 1)[:, None, None]
    return out * (1 - k) + r * k


def slip(a, t, amt, seed=0):
    """Row-slice displacement: bands of the face slide sideways and settle."""
    if amt <= 0:
        return a
    rng = np.random.default_rng(seed + int(t * 30))
    out = a.copy()
    for _ in range(int(3 + amt * 6)):
        y0 = int(rng.integers(90, 300))
        hgt = int(rng.integers(3, 14))
        out[y0:y0 + hgt] = np.roll(a[y0:y0 + hgt], int(rng.integers(-9, 10) * amt), axis=1)
    return out


def close_grade(a, k_imp, t):
    a = impostor(a, k_imp)
    yy = np.arange(H)[:, None, None] / H
    a = a * (0.7 + 0.3 * np.clip((yy - 0.3) / 0.7, 0, 1))         # moonlight from below/side
    return night(a, 0.85)


def subtitle(c, line, k, name=None):
    if name:
        c.ctext(name, 60, E.GOLD, k, "n")
    c.ctext(line, 70, SUB, k, "b")


def sub_k(t, t0, t1):
    return ease((t - t0) / 0.15) * (1 - ease((t - t1) / 0.2))


# ================================================================== shots
def a_hear(t):                                       # 3.0  Real Cal walking; the voice ahead; he stops
    walk = 1 - ease((t - 2.2) / 0.35)                # he stops at ~2.3 s
    step = np.sin(t * np.pi * 3.2) * walk
    a = seq(CAL_A, t, loop=True)
    a = pan(a, 0)
    a = np.roll(a, int(round(abs(step) * 1.2)), axis=0)
    a = night(a, 0.8)
    dist = 60 * t - 18 * max(0, t - 2.2) ** 2 if t < 2.6 else 60 * 2.6 - 18 * 0.16
    dist = 60 * min(t, 2.2) + 30 * max(0, min(t, 2.6) - 2.2)
    a = reeds(a, t, BANK, dx=-dist, sway=0.6, wrap=True)
    a = vignette(a)
    c = Canvas(a)
    k = sub_k(t, 1.15, 2.55)
    if k > 0:
        subtitle(c, "ONE MORE CAST.", k)
    return c.a


def wide_fake(t, tilt_deg, tremble=True, fg_dx=0.0):
    """Brody pinned at the treeline; the impostor in front of him."""
    rgb = impostor(WIDE, 1.0)
    rgb, m = sprite_rotate(rgb, CAL_M, tilt_deg, NECK, top=262)
    base = night(BG, 0.7)
    jit = int(np.sign(np.sin(t * 61))) if tremble and int(t * 15) % 3 == 0 else 0
    base = put(base, night(WIDE, 0.72), BRODY_M, dx=jit)
    base = put(base, night(rgb, 0.85), m)
    base = reeds(base, t, SIDE, dx=fg_dx, sway=0.8)
    return vignette(base, 0.7)


def b_practice(t):                                   # 4.0  through the reeds: the rehearsal
    if t < 1.5:                                      # wide: what Cal sees
        ang = [0, 0, 9, 9, 15, 15, 15, 4, 0, 0, -6, -6][int(t * 8) % 12]
        return wide_fake(t, ang)
    tt = t - 1.5                                     # close: the face being learned (hero shot)
    beats = [(0.30, "n", 0), (0.25, "n", 11), (0.22, "g", 11), (0.30, "n", 4), (0.18, "n", -7),
             (0.45, "g", -12), (0.25, "n", 0), (0.55, "g", 6)]
    acc = 0.0
    kind, ang, j = "n", 0, 0
    for j, (d, kd, an) in enumerate(beats):
        if tt < acc + d:
            kind, ang = kd, an
            break
        acc += d
    else:
        kind, ang = beats[-1][1], beats[-1][2]
    if kind == "n":
        a = CAL_B[0]
    else:                                            # the smile it is trying on
        a = FAKE[min(len(FAKE) - 1, 8 + (j % 3))]
    a = close_grade(a, 1.0, tt)
    a = tilt(a, ang)
    a = reeds(a, t, SIDE, dx=-4, sway=0.5)
    a = vignette(a, 0.6)
    c = Canvas(a)
    k = sub_k(tt, 0.85, 2.35)
    if k > 0:
        subtitle(c, "ONE MORE CAST.", k)
    return c.a


def c_brody(t):                                      # 2.0  "It's practicing."
    a = seq(BRODY, t * 0.5)
    sh = int(np.sign(np.sin(t * 47))) if int(t * 20) % 2 else 0
    a = pan(a, sh)
    a = night(a, 0.62, (3, 6, 12))
    a = vignette(a, 0.75)
    c = Canvas(a)
    k = sub_k(t, 0.25, 1.85)
    if k > 0:
        subtitle(c, "IT'S PRACTICING.", k, "BRODY")
    return c.a


def d_settle(t):                                     # 2.0  the face goes perfectly normal, then turns
    if t < 1.05:                                     # facing Brody (mirrored), settling: the last tics stop
        a = CAL_B[min(14, int(t * 8))][:, ::-1]
        ang = [-4, 0, 2, 0][int(t * 6) % 4] if t < 0.45 else 0
    else:                                            # one frame of slip, then it is looking at the reeds
        a = CAL_B[min(14, int((t - 1.05) * 10))]
        ang = 0
    a = close_grade(a, 0.45, t)                      # almost Cal - only the cold light is wrong
    a = tilt(a, ang)
    if 1.0 <= t < 1.1:
        a = slip(a, t, 1.0, 21)
    a = reeds(a, t, SIDE, dx=-4, sway=0.5)
    return vignette(a, 0.6)


def e_mimic(t):                                      # 2.6  Brody's voice out of Cal's face
    a = CAL_B[14]
    amt = 0.0
    flash = None
    if 0.45 < t < 1.7:
        amt = 0.6 + 0.4 * np.sin(t * 9) ** 2
    if 0.95 < t < 1.02:
        flash = JAW[2]
    if 1.40 < t < 1.47:
        flash = JAW[6]
    if flash is not None:
        a = close_grade(flash, 1.0, t)
    else:
        a = close_grade(a, 0.45 + 0.4 * min(1, amt), t)
        a = slip(a, t, amt * (1 - ease((t - 1.5) / 0.4)), seed=5)
    a = reeds(a, t, SIDE, dx=-4, sway=0.5)
    a = vignette(a, 0.6)
    c = Canvas(a)
    k = sub_k(t, 0.3, 2.2)
    if k > 0:
        subtitle(c, "CAL? OVER HERE.", k)
    return c.a


def f_realise(t):                                    # 1.4  Real Cal: it can be either of them
    a = CAL_A[0]
    sh = int(np.sign(np.sin(t * 53))) if t > 0.5 and int(t * 20) % 2 else 0
    a = pan(a, sh)
    a = night(a, 0.72)
    return vignette(a, 0.8)


def g_grab(t):                                       # 0.9  he grabs Brody - yanked out of frame
    a = seq(BRODY, t)
    dx = -int(round(420 * ease((t - 0.35) / 0.45) ** 1.6)) if t > 0.35 else 0
    a = night(a, 0.62, (3, 6, 12))
    if dx:
        a = np.roll(a, dx, axis=1)
        a[:, W + dx if W + dx > 0 else 0:] = night(BGTILE[:, :1], 0.5)
        a = (a + np.roll(a, 6, 1) + np.roll(a, 12, 1)) / 3     # whip smear
    return vignette(a, 0.75)


def run_pov(t, speed=150, dark=0.85):
    x = int(t * speed)
    bg = np.roll(np.concatenate([BGTILE, BGTILE], 1), -x % BGTILE.shape[1], axis=1)[:, :W]
    bob = int(round(np.sin(t * np.pi * 5.4) * 3))
    a = np.roll(bg, bob, axis=0)
    a = night(a, dark)
    a = reeds(a, t, WHIP, dx=-t * speed * 2.2, sway=0.2, wrap=True)
    a = (a + np.roll(a, 3, 1)) / 2
    return vignette(a, 0.95)


def h_run(t):                                        # 1.6  running
    return run_pov(t)


def fake_on_bg(t, dx, head, dark=0.7):
    rgb = impostor(WIDE, 1.0)
    rgb, m = sprite_rotate(rgb, CAL_M, head, NECK, top=262)
    base = night(BG, dark)
    base = put(base, night(rgb, 0.8), m, dx=dx)
    return base


def i_still(t):                                      # 1.1  behind them: it hasn't moved. Then the head.
    head = 0 if t < 0.65 else -22
    a = fake_on_bg(t, 70, head)
    if 0.65 <= t < 0.72:
        a = slip(a, t, 1.0, 9)
    a = reeds(a, t, SIDE, dx=10, sway=0.3)
    return vignette(a, 0.8)


def j_pursue(t):                                     # 1.6  stop-start: never a run
    cuts = [(0.22, "run"), (0.16, ("fake", 30, -22)), (0.20, "run"), (0.16, "med"),
            (0.24, "run"), (0.10, "face"), (0.52, "run")]
    acc = 0.0
    for d, what in cuts:
        if t < acc + d:
            break
        acc += d
    tt = t - acc
    if what == "run":
        return run_pov(t + 2.0, 170, 0.8 - 0.2 * t / 1.6)
    if what == "med":                                # closer: the medium framing, head still wrong
        a = close_grade(CAL_A[0], 1.0, tt)
        a = tilt(a, 18, pivot=(108, 262))
        a = slip(a, tt, 0.5 if tt < 0.05 else 0.0, 4)
        a = reeds(a, t, SIDE, dx=6, sway=0.2)
        return vignette(a, 0.8)
    if what == "face":
        a = close_grade(FAKE[-1], 1.0, tt)
        return vignette(slip(tilt(a, -14), tt, 0.7, 3), 0.7)
    _, dx, head = what
    a = fake_on_bg(tt, dx, head, 0.6)
    if tt < 0.05:
        a = slip(a, tt, 1.0, dx)
    a = reeds(a, t, SIDE, dx=dx * 0.4, sway=0.2)
    return vignette(a, 0.85)


def k_trail(t):                                      # 2.8  the trail. The voice is ahead of them.
    breathe = t < 1.0
    b = int(round(np.sin(t * 9) * 0.8)) if breathe else 0
    base = night(BG, 0.55)
    yy = np.arange(H)[:, None]
    trail = (yy > 318) & (yy < 330)
    base[trail[:, 0]] = base[trail[:, 0]] * 1.25 + np.array([6, 7, 8])
    base = put(base, night(WIDE, 0.62), CAL_M, dy=b)              # Real Cal: his own blue
    base = put(base, night(WIDE, 0.62), BRODY_M, dy=-b)
    a = vignette(base, 0.9)
    c = Canvas(a)
    k = sub_k(t, 1.1, 2.6)
    if k > 0:
        subtitle(c, "ONE MORE CAST.", k)
    if t > 2.55:
        return black()
    return c.a


def l_black(t):
    return black()


def m_title(t):                                      # 3.2  end card (EP03/EP04 title plate)
    c = Canvas(E.TITLE)
    c.rect(14, 180, 202, 246, E.TITLE[300, 100])
    k1, k2, k3 = ease((t - 0.2) / 0.4), ease((t - 0.6) / 0.4), ease((t - 1.0) / 0.4)
    c.ctext("EP. 05 - IT LEARNED", 186, (179, 182, 181), k1)
    c.ctext("THE FINAL PART IS NEXT.", 204, (179, 182, 181), k2)
    c.ctext("FOLLOW FOR THE FINALE.", 224, (214, 210, 202), k3, "b")
    a = c.a
    if t < 0.3:
        a = fade(a, 1 - t / 0.3)
    return a


SHOTS = [(3.0, a_hear), (4.0, b_practice), (2.0, c_brody), (2.0, d_settle), (2.6, e_mimic),
         (1.4, f_realise), (0.9, g_grab), (1.6, h_run), (1.1, i_still), (1.6, j_pursue),
         (2.8, k_trail), (0.2, l_black), (3.0, m_title)]
NAMES = ["hear", "practice", "brody", "settle", "mimic", "realise", "grab", "run", "still", "pursue",
         "trail", "black", "title"]
ST = np.cumsum([0] + [d for d, _ in SHOTS])
T0 = dict(zip(NAMES, ST[:-1]))
DUR = float(ST[-1])


# ------------------------------------------------------------------ audio
def load(name, pre=400, post=1600):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(ROOT, "library", "voices", name),
                          "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.float32).copy()
    nz = np.where(np.abs(v) > 0.01)[0]
    return v[max(0, nz[0] - pre): nz[-1] + post]


def crack(seed, vol=0.25):
    n = int(SR * 0.09)
    x = E.noise(n, seed)
    x = x - E.lowpass(x, 5)
    return x * np.exp(-np.arange(n) / (SR * 0.012)) * vol


def breath(d, rate, vol, seed):
    """Breathing: band-limited noise in inhale/exhale swells."""
    n = int(SR * d)
    t = np.arange(n) / SR
    x = E.lowpass(E.noise(n, seed), 4) - E.lowpass(E.noise(n, seed), 30) * 0.5
    env = np.clip(np.sin(t * np.pi * rate), 0, 1) ** 2 * (0.7 + 0.3 * np.sin(t * np.pi * rate * 0.5) ** 2)
    return (x * env * vol).astype(np.float32)


def step(seed, vol=1.0):
    return E.gravel(seed) * vol


def build_audio(cal, brody_whisper, brody_call):
    m = E.Mix(DUR)
    T = T0
    n_all = int(SR * (DUR + 1))
    t_all = np.arange(n_all) / SR
    # the world: river, wind, water lapping - drained away step by step
    nature = E.river(DUR + 1, 3) * 0.20 + E.lowpass(E.noise(n_all, 55), 60) * 0.25 * (0.6 + 0.4 * np.sin(t_all * 0.4))
    for k in np.arange(0.3, T["mimic"], 1.3):
        lap = E.lowpass(E.noise(int(SR * 0.25), int(k * 10)), 12) * np.hanning(int(SR * 0.25)) * 0.06
        nature[int(k * SR): int(k * SR) + len(lap)] += lap
    g = np.interp(t_all, [0, T["brody"], T["settle"], T["mimic"], T["realise"], T["grab"], T["trail"],
                          T["trail"] + 0.6, DUR + 1],
                  [1.0, 1.0, 0.65, 0.4, 0.15, 0.35, 0.35, 0.0, 0.0])
    m.add((nature * g).astype(np.float32), 0, 0.0)
    # restrained music: a low bed, a high held tone that slowly appears
    drone = (np.sin(2 * np.pi * 55 * t_all) + 0.45 * np.sin(2 * np.pi * 82.4 * t_all) +
             0.25 * np.sin(2 * np.pi * 110.3 * t_all)) * 0.022
    high = np.sin(2 * np.pi * 659.3 * t_all + 0.3 * np.sin(t_all * 1.7)) * 0.006 * np.clip((t_all - 7) / 12, 0, 1)
    mg = np.interp(t_all, [0, 2.0, T["trail"] + 1.0, T["trail"] + 2.55, T["trail"] + 2.56, DUR + 1],
                   [0.0, 1.0, 1.4, 1.6, 0.0, 0.0])
    m.add(((drone + high) * mg).astype(np.float32), 0, 0.0)
    # A: footsteps on the bank, then he stops
    for i, k in enumerate(np.arange(0.1, 2.3, 0.31)):
        m.add(step(200 + i, 0.6), T["hear"] + k, 0.1 if i % 2 else -0.1)
    rv = E.reverb(cal, 1.4, 0.45, 7)
    m.add(rv, T["hear"] + 1.15, -0.45, 0.85)                       # ahead of him in the dark
    m.add(breath(1.6, 1.4, 0.035, 9), T["hear"] + 2.4, 0.0)       # held breath
    # B: the same take - identical every time
    m.add(rv, T["practice"] + 0.35, 0.25, 0.75)
    m.add(rv, T["practice"] + 1.5 + 0.85, 0.15, 0.9)
    m.add(crack(31, 0.08), T["practice"] + 1.2, 0.5)
    # C: Brody's whisper, close
    m.add(E.reverb(brody_whisper, 0.6, 0.15, 3) * 1.7, T["brody"] + 0.22, 0.0)
    # D: it turns - a single branch under Cal's foot? no: silence. A tiny water drip only.
    m.add(E.tone(1900, 0.03, 0.012), T["settle"] + 1.2, -0.3)
    # E: Brody's voice from Cal's face
    m.add(E.reverb(brody_call, 1.0, 0.3, 5) * 0.7, T["mimic"] + 0.3, 0.2)
    # F: realise -> grab -> run
    m.add(breath(1.4, 2.2, 0.05, 12), T["realise"], 0.0)
    m.add(crack(40, 0.3), T["grab"] + 0.35, -0.2)
    m.add(crack(41, 0.22), T["grab"] + 0.5, 0.3)
    run_end = T["trail"] + 0.2
    for i, k in enumerate(np.arange(T["grab"] + 0.45, run_end, 0.185)):
        m.add(step(300 + i, 0.9), k, -0.25 if i % 2 else 0.25)
        if i % 3 == 1:
            m.add(crack(500 + i, 0.12), k + 0.05, (i % 5 - 2) / 3)
    m.add(breath(run_end - T["grab"], 4.6, 0.07, 14), T["grab"] + 0.3, -0.1)
    m.add(breath(run_end - T["grab"], 5.3, 0.06, 15), T["grab"] + 0.4, 0.15)
    # behind them: it stands still (its footfalls stop), the head snaps, then irregular knocks
    m.add(crack(60, 0.16), T["still"] + 0.65, 0.0)
    for k, p in [(0.22, -0.4), (0.62, 0.35), (0.97, 0.1), (1.04, 0.1)]:
        m.add(crack(70 + int(k * 100), 0.22), T["pursue"] + k, p)
    # G: the trail - everything stops but breathing; the voice is ahead
    m.add(breath(1.0, 3.8, 0.07, 16), T["trail"], 0.0)
    m.add(rv, T["trail"] + 1.05, 0.0, 1.0)
    cut = int((T["trail"] + 2.55) * SR)
    m.L[cut:int(T["title"] * SR)] = 0
    m.R[cut:int(T["title"] * SR)] = 0
    # H: title tail
    tt = np.arange(int(SR * 3.0)) / SR
    tail = (np.sin(2 * np.pi * 55 * tt) + 0.5 * np.sin(2 * np.pi * 82.4 * tt)) * np.minimum(1, tt / 0.6) * \
        np.minimum(1, (3.0 - tt) / 0.8) * 0.05
    m.add(tail.astype(np.float32), T["title"])
    n = int(DUR * SR)
    st = np.stack([m.L[:n], m.R[:n]], 1)
    return st / max(1e-6, np.abs(st).max()) * 0.80


# ------------------------------------------------------------------ render
def frame_at(t):
    for (d, fn), t0 in zip(SHOTS, ST[:-1]):
        if t < t0 + d:
            return fn(t - t0)
    return SHOTS[-1][1](SHOTS[-1][0] - 1e-3)


def main():
    import wave
    out = os.path.join(HERE, "FW-AD-EP05_it_learned" + ("_preview" if PREVIEW else "") + ".mp4")
    audio = build_audio(load("cal_one_more_cast_ad.mp3"), load("brody_its_practicing_ad.mp3"),
                        load("brody_cal_over_here_ad.mp3"))
    wav = out + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((audio * 32767).astype(np.int16).tobytes())
    step_ = 2 if PREVIEW else 1
    scale = 1 if PREVIEW else UP
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W * scale}x{H * scale}", "-r", str(FPS // step_), "-i", "-", "-i", wav,
                             "-af", "volume=6.5dB,alimiter=limit=0.66:level=disabled",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                             "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                            stdin=subprocess.PIPE)
    for k in range(0, int(round(DUR * FPS)), step_):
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
