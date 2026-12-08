"""FISHWAY | The Empty Fishing Spot V2: 14.5 s, 1080x1920, rendered at 60 fps (genuine samples), 30 fps = every
other frame. No music (add 'I Must Apologise' by PinkPantheress in the edit). Local render, no paid services.

Shots (seconds)                                              camera
  S1 0.0-2.5   arrival: both walk to the river (rear 3/4)       tracking behind, slow rise + pan to the water
  S2 2.5-4.0   discovery: wide over the empty river             high wide, slow drift
  S3 4.0-5.0   Brody close-up: eyes widen, grin, looks at Cal   push-in (camera dollies, background parallax)
  S3b 5.0-5.5  Cal close-up: small smile + nod                  slow push
  S4 5.5-8.5   the dance, medium shot                           push-in
  S5 8.5-10.0  Cal close-up reaction, Brody dancing behind      slow push
  S6 10.0-12.5 Brody hero shot, low angle, grass in front       push-in
  S7 12.5-14.5 wide: Cal walks off to fish, Brody keeps going   static wide
Brody dances from 5.5 s to the end (14.5 s), on screen in S4, S5 (background), S6 and S7.

Characters: canonical Master Sprite Sheet V2 sprites only. Rear walk/idle = the established WalkRig (EP02, with the
rigid-pack fix). Front = brody_dance.py / cal_rig.py rigs, drawn at 1x and scaled up per shot (whole-number
scales use nearest-neighbour; fractional push-in scales are nearest-upscaled then box-filtered down, so pixels
stay square and stable instead of crawling). Close-ups are the same full-body sprites rendered closer, never
an enlargement of the finished video.

Run: --worker [i n]  render missing 60 fps frames (/tmp/e2/es2_frames)
     --encode        30 fps + 60 fps MP4s (ambience only) into library/reels/empty_spot/
     --still T       one frame -> /tmp/e2/es2_still.png
"""
import math
import os
import subprocess
import sys

D = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(D, "..", ".."))
sys.path[:0] = [D] + [os.path.join(D, p) for p in ("../skilltree", "../../tools", "../feels_anim", "../feels_ep03", "../feels_ep02", "../feels")]

import numpy as np
from PIL import Image, ImageDraw

import empty_spot_v2_env                    # noqa: F401  autumn palette, before the world is built
import ep02_v3 as V3                        # world, rear walk rigs (rigid pack), lighting, rod drawing
import humber as Hm
import fwtitle as TT
from crewlook import grade
from walkrig import Proj
import brody_dance as BD
import cal_rig as CR

EV, P2, WORLD, O3 = V3.EV, V3.P2, V3.WORLD, V3.O3
FPS, DUR = 60, 14.5
NF = int(round(FPS * DUR))
FR = "/tmp/e2/es2_frames"
OUT = os.path.join(ROOT, "library", "reels", "empty_spot")
HOOK = ["When you get to your fishing spot", "and nobody's there"]
TOD = "golden"
R = math.radians
MPP = 1.8 / 151.0                           # metres per sprite pixel (Brody's canonical height)
T_DANCE = 5.5

ZS = 36.0
BANK = float(Hm.centre(ZS) + Hm.edge_e(ZS))
BX, BZ = BANK + 1.0, 36.6                   # Brody's spot (facing the river, i.e. west / -X)
CX0, CZ0 = BANK + 1.15, 35.3                # Cal's spot


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def pace(t, a, b):
    return ease((t - a) / (b - a))


def lerp(a, b, u):
    return a + (b - a) * u


def look_cam(x, z, h, tx, tz, f, hor):
    return O3.Cam(x, z, h, math.atan2(tx - x, tz - z), f=f, hor=hor)


# ================================================================== drawing front sprites at any scale
def scaled(spr, s):
    """1x sprite -> s output px per sprite px. Whole numbers: nearest. Otherwise nearest to the next whole
    number, then a box filter down (square, stable pixels during push-ins)."""
    w, h = spr.size
    if abs(s - round(s)) < 0.02:
        n = int(round(s))
        return spr.resize((w * n, h * n), Image.NEAREST)
    n = int(math.ceil(s))
    big = spr.resize((w * n, h * n), Image.NEAREST).convert("RGBa")
    return big.resize((max(1, int(round(w * s))), max(1, int(round(h * s)))), Image.BOX).convert("RGBA")


def look(img):
    """Same grade the world gets in Hm.finish (golden), applied to a character layer, alpha kept."""
    a = np.asarray(img)
    g = np.asarray(grade(img, sat=0.9, shadow=(30, 24, 22), light=(255, 222, 170), amt=0.14, levels=40).convert("RGB"))
    return Image.fromarray(np.dstack([g, a[..., 3]]))


def _clip_paste(out, img, x, y):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(out.width, x + img.width), min(out.height, y + img.height)
    if x1 > x0 and y1 > y0:
        out.alpha_composite(img.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def place(out, spr, anchor, cam, X, Z, who, t, shadow=True):
    """Draws a front sprite standing at world (X, Z) seen by `cam`, on the 1080x1920 output."""
    sx, sy, d = cam.proj(X, 0.0, Z)
    sx, sy, d = float(sx), float(sy), float(d)
    if d <= 0.2:
        return
    s = 2 * cam.f * MPP / d
    lit = EV.light(spr, t, who, TOD)
    big = look(scaled(lit, s))
    ox, oy = int(round(2 * sx - anchor[0] * s)), int(round(2 * sy - anchor[1] * s))
    if shadow and 0 < 2 * sy < 1960:
        lay = Image.new("RGBA", out.size)
        w = 30 * s
        ImageDraw.Draw(lay).ellipse([2 * sx - w, 2 * sy - 0.06 * w, 2 * sx + w, 2 * sy + 0.10 * w], fill=(22, 16, 10, 80))
        out.alpha_composite(lay)
    _clip_paste(out, big, ox, oy)


def depth(cam, X, Z):
    return float(cam.proj(X, 0.0, Z)[2])


# ================================================================== characters per time
def brody_front(t):
    """Brody's front state through the whole film (before the dance: standing / close-up beats)."""
    if t >= T_DANCE:
        return BD.dance_frame(t - T_DANCE)
    if t < 4.32:                                                     # neutral, a blink of stillness
        return BD.rig("brody_idle")
    if t < 4.62:                                                     # eyes go wide, grin arrives
        k = pace(t, 4.32, 4.42)
        return BD.rig("brody_react", hop=2 * math.sin(math.pi * min(1, (t - 4.32) / 0.16)), head=1.5 * k)
    k = pace(t, 4.62, 4.85)                                          # turns to Cal (screen right), still grinning
    return BD.rig("brody_react", head=-5 * k, headx=2 * k, torso=-2 * k, squat=3 * pace(t, 4.85, 5.0))


def cal_front(t):
    """Cal standing beside Brody (S3b, S4, S5, start of S7) - never frozen."""
    if t < 5.5:                                                      # S3b: small smile, a nod back to Brody
        nod = 1 if 5.15 < t < 5.32 else 0
        return CR.cal(t, look=-2 * pace(t, 5.0, 5.1), nod=nod)
    if t < 8.5:                                                      # S4: watching, smile fading
        mood = CR.Mood("smile" if t < 7.2 else "flat", 0.0, -1 if t > 7.8 else 0)
        return CR.cal(t, look=-2, mood=mood)
    if t < 10.0:                                                     # S5: progressively unimpressed
        mouth = "flat"
        brow = -1 if t > 8.95 else 0
        lids = 0.5 if t > 9.25 else 0.0
        shake = 0.0
        if 9.55 < t < 9.95:
            lids = 1.0
            shake = 2.0 * math.sin(2 * math.pi * 2.5 * (t - 9.55))
        lk = -2 if t < 9.55 else -1
        return CR.cal(t, look=lk, mood=CR.Mood(mouth, lids, brow), shake=shake)
    return CR.cal(t, look=-1, mood=CR.Mood("flat", 0.5, -1))


# Cal's walk to the water in S7 (front view, coming toward camera-right)
W0, W1 = 12.75, 14.5
CAL_PATH = ((CX0, CZ0), (BANK - 0.9, CZ0 - 1.5))
WALK_SPEED = 1.05
STEP_CYCLE = 0.92                                                     # s per full walk cycle (two steps)


def cal_walk_state(t):
    if t < W0:
        return (CX0, CZ0), None, 0.0, 0.0, CR.Mood("flat", 0.5, -1)
    (x0, z0), (x1, z1) = CAL_PATH
    L = math.hypot(x1 - x0, z1 - z0)
    tt = t - W0
    stop = 13.32 <= t < 13.85                                         # pauses, looks back, shakes his head
    moved = WALK_SPEED * (min(tt, 13.32 - W0) + max(0.0, t - 13.85))
    u = min(1.0, moved / L)
    pos = (lerp(x0, x1, u), lerp(z0, z1, u))
    if stop:
        lk = -3 * pace(t, 13.32, 13.45) * (1 - pace(t, 13.72, 13.85))
        sh = 2.0 * math.sin(2 * math.pi * 2.6 * (t - 13.5)) if 13.5 < t < 13.75 else 0.0
        return pos, None, lk, sh, CR.Mood("flat", 0.5, -1)
    ph = (moved / (WALK_SPEED * STEP_CYCLE)) % 1
    return pos, ph, 0.0, 0.0, CR.Mood("flat", 0.0, 0)


# ================================================================== rear shots (WalkRig, inside the world)
def rear_actor(cam, rig, ph, X, Z, t, who, rod=False, head_dx=0):
    def fn(img):
        sh = V3.Shim(cam, X, Z)
        spr, anchor, feet, hands, info = rig.frame(ph, Proj(f=cam.f, h=cam.h, z=Z - sh.z))
        if head_dx:
            a = np.asarray(spr).copy()
            rows = np.nonzero(a[..., 3].any(1))[0]
            top, hgt = rows[0], rows[-1] - rows[0]
            neck = top + int(0.2 * hgt) if who == "cal" else top + int(0.24 * hgt)
            cols = np.nonzero(a[top:neck, :, 3].any(0))[0]
            c0, c1 = cols.min(), cols.max()
            if who == "brody":                                       # only the head, not the rods beside it
                mid = (c0 + c1) // 2
                c0, c1 = mid - int(0.12 * a.shape[1]), mid + int(0.22 * a.shape[1])
            band = a[top:neck, c0:c1 + 1].copy()
            a[top:neck - 2, c0:c1 + 1] = 0
            sub = np.roll(band, head_dx, 1)
            reg = a[top:neck, c0:c1 + 1]
            m = sub[..., 3] > 0
            reg[m] = sub[m]
            spr = Image.fromarray(a)
        sx, gy = sh.sx(X, Z), sh.sy(0, Z)
        ox, oy = int(round(sx - anchor[0])), int(round(gy - anchor[1]))
        EV.cast_shadow(img, spr, ox, gy, TOD)
        img.alpha_composite(EV.light(spr, t, who, TOD), (ox, oy))
        if rod:                                                      # rod carried pointing the way he walks
            hx, hy = ox + hands[0][0] + 1, oy + hands[0][1] + 3
            tx, ty, _ = cam.proj(X - 1.7, 2.25, Z - 0.35)
            ImageDraw.Draw(img).line([(hx, hy), (float(tx), float(ty))], fill=(28, 24, 24, 255), width=1)
    return ((X, Z), fn)


def _stride(rig):
    return 2 * getattr(rig, "step", 0.4)


def s1(t):
    """Arrival: rear three-quarter tracking shot, both walk west to the bank and stop."""
    dist = 3.5
    u = min(1.0, t / 2.5)
    k = (u * 2.5 - 0.5 * max(0.0, u * 2.5 - 2.0) ** 2 / 0.5) / (2.5 - 0.25)   # constant speed, eases to a stop
    k = min(1.0, k)
    xb = BX + dist * (1 - k)
    xc = CX0 + 0.35 + dist * (1 - k)
    zc = CZ0
    cam = look_cam(xb + 2.7 + 0.5 * k, 35.15 + 0.3 * k, 1.5 + 0.15 * k, BANK - 8, 38.4 - 1.6 * k, 360, 470)
    ph_b = (dist * k / _stride(P2.RIG_BRO) + 0.47) % 1
    ph_c = (dist * k / _stride(P2.RIG_CAL)) % 1
    acts = [rear_actor(cam, P2.RIG_CAL, ph_c, xc, zc, t, "cal", rod=True),
            rear_actor(cam, P2.RIG_BRO, ph_b, xb, BZ, t, "brody")]
    return WORLD.render(cam, t, TOD, actors=acts)


def s2(t):
    """Discovery: wide over the empty river; they look around, each on his own timing."""
    u = pace(t, 2.5, 4.0)
    cam = look_cam(BANK + 5.6 - 0.35 * u, 35.75 + 0.15 * u, 2.9, BANK - 20, 36.6 + 1.0 * u, 300, 430)
    cal_dx = int(round(-2 * pace(t, 2.7, 2.85) * (1 - pace(t, 3.2, 3.35)) + 2 * pace(t, 3.35, 3.5)))
    bro_dx = int(round(2 * pace(t, 2.85, 3.0) * (1 - pace(t, 3.35, 3.5)) - 2 * pace(t, 3.55, 3.7)))
    acts = [rear_actor(cam, EV.IDLE_CAL, 0.0, CX0 + 0.35, CZ0, t, "cal", rod=True, head_dx=cal_dx),
            rear_actor(cam, EV.IDLE_BRO, 0.0, BX, BZ, t, "brody", head_dx=bro_dx)]
    return WORLD.render(cam, t, TOD, actors=acts)


# ================================================================== front shots (camera on the water side, facing east)
def front_cam(target_x, target_z, d, h, hor, f=420, dz=0.0):
    x = target_x - d
    return look_cam(x, target_z + dz, h, target_x + 50, target_z + dz, f, hor)


def draw_pair(out, cam, t, cal_state=None, bro=True, cal=True):
    items = []
    if bro:
        items.append((depth(cam, BX, BZ), "brody", BX, BZ, brody_front(t)))
    if cal:
        if cal_state is None:
            items.append((depth(cam, CX0, CZ0), "cal", CX0, CZ0, cal_front(t)))
        else:
            (x, z), img_anchor = cal_state
            items.append((depth(cam, x, z), "cal", x, z, img_anchor))
    for d, who, X, Z, (spr, anc) in sorted(items, key=lambda i: -i[0]):
        place(out, spr, anc, cam, X, Z, who, t)


def finish(img):
    return Hm.finish(img, TOD).convert("RGBA")


def s3(t):
    u = pace(t, 4.0, 5.0)
    cam = front_cam(BX, BZ, lerp(1.12, 0.9, u), 1.52, 470, dz=0.05)
    out = finish(WORLD.render(cam, t, TOD))
    draw_pair(out, cam, t, cal=False)
    return out


def s3b(t):
    u = pace(t, 5.0, 5.5)
    cam = front_cam(CX0, CZ0, lerp(1.0, 0.94, u), 1.5, 470, dz=-0.05)
    out = finish(WORLD.render(cam, t, TOD))
    draw_pair(out, cam, t, bro=False)
    return out


def s4(t):
    u = pace(t, 5.5, 8.5)
    cam = front_cam(BX, BZ, lerp(2.25, 1.8, u), 1.2, 600, dz=-0.45)
    out = finish(WORLD.render(cam, t, TOD))
    draw_pair(out, cam, t)
    return out


def s5(t):
    """Cal close-up, camera off his right shoulder-front so Brody dances behind him, small and to the left."""
    u = pace(t, 8.5, 10.0)
    d = lerp(1.05, 0.95, u)
    cam = look_cam(CX0 - d, CZ0 - 0.75, 1.5, CX0 + 2.0, CZ0 + 1.55, 420, 480)
    out = finish(WORLD.render(cam, t, TOD))
    draw_pair(out, cam, t)
    return out


GRASS = Image.open(os.path.join(BD.SPR, "env_grass.png")).convert("RGBA")
BUSH = Image.open(os.path.join(BD.SPR, "env_bush.png")).convert("RGBA")


def s6(t):
    """Hero shot: low camera, low horizon, Brody against the sky and the tallest trees; grass in the foreground."""
    u = pace(t, 10.0, 12.5)
    cam = front_cam(BX, BZ, lerp(1.95, 1.62, u), 0.36, 800, dz=0.12)
    out = finish(WORLD.render(cam, t, TOD))
    draw_pair(out, cam, t, cal=False)
    sway = math.sin(t * 2.1)                                          # foreground grass, slight wind + parallax
    for spr, x, s, par in ((GRASS, -40, 9.0, -60), (BUSH, 760, 8.0, 70), (GRASS, 300, 7.0, 0)):
        g = look(scaled(spr, s))
        if abs(sway) > 0.5:
            g = g.transform(g.size, Image.AFFINE, (1, 0.02 * (1 if sway > 0 else -1), 0, 0, 1, 0), resample=Image.NEAREST)
        _clip_paste(out, g, int(x + par * u), 1920 - g.height + int(0.35 * g.height))
    return out


def s7(t):
    cam = front_cam(BX, BZ, 3.1, 1.6, 560, f=380, dz=-0.9)
    out = finish(WORLD.render(cam, t, TOD))
    pos, ph, lk, sh, mood = cal_walk_state(t)
    if t < W0:
        cimg = cal_front(t)
    else:
        cimg = CR.cal(t, look=lk, shake=sh, mood=mood, walk=ph)
    draw_pair(out, cam, t, cal_state=(pos, cimg))
    return out


SHOTS = [(0.0, 2.5, s1, True), (2.5, 4.0, s2, True), (4.0, 5.0, s3, False), (5.0, 5.5, s3b, False),
         (5.5, 8.5, s4, False), (8.5, 10.0, s5, False), (10.0, 12.5, s6, False), (12.5, 14.5, s7, False)]


def frame(t):
    for a, b, fn, needs_finish in SHOTS:
        if a <= t < b or (fn is s7 and t >= b):
            img = fn(t)
            if needs_finish:
                img = finish(img)
            break
    txt = Image.new("RGBA", (540, 960))
    txt = TT.title(txt, HOOK, 1.0, y=150, size=24)
    img.alpha_composite(txt.resize((1080, 1920), Image.NEAREST))
    return img.convert("RGB")


# ================================================================== audio: river + footsteps, no music
SR = 48000


def sound():
    n = int(SR * DUR)
    rng = np.random.default_rng(11)
    w = rng.standard_normal(n)
    river = np.convolve(w, np.ones(80) / 80, "same")
    river = river / (np.abs(river).max() + 1e-9) * 0.09
    a = river.copy()
    tt = np.arange(int(SR * 0.06)) / SR
    step = (rng.standard_normal(len(tt)) * np.exp(-tt * 70)) * 0.10       # gravel crunch
    stomp = np.sin(2 * np.pi * 70 * np.arange(int(SR * 0.09)) / SR) * np.exp(-np.arange(int(SR * 0.09)) / SR * 40) * 0.30

    def add(x, at):
        s = int(at * SR)
        e = min(n, s + len(x))
        if 0 <= s < n:
            a[s:e] += x[:e - s]
    for k in range(10):                                               # walking steps, both characters
        add(step, 0.12 + k * 0.25)
    b = 0
    while T_DANCE + b * BD.BEAT < DUR:
        add(stomp, T_DANCE + b * BD.BEAT)
        b += 1
    return np.stack([a, a], 1)


def write_wav(path, x):
    import wave
    y = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(y.tobytes())


if __name__ == "__main__":
    os.makedirs(FR, exist_ok=True)
    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1:]]
        ims = [frame(T).resize((540, 960)) for T in ts]
        s = Image.new("RGB", (540 * len(ims), 960))
        for i, im in enumerate(ims):
            s.paste(im, (540 * i, 0))
        s.save("/tmp/e2/es2_still.png")
        frame(ts[-1]).save("/tmp/e2/es2_still_full.png")
        print("ok")
    elif "--worker" in sys.argv:
        args = sys.argv[sys.argv.index("--worker") + 1:]
        i0, step = (int(args[0]), int(args[1])) if len(args) >= 2 else (0, 1)
        limit = int(os.environ.get("ES2_LIMIT", "120"))              # caches grow: render in chunks, then exit
        done = 0
        for i in range(i0, NF, step):
            p = os.path.join(FR, f"f{i:04d}.png")
            if not os.path.exists(p):
                if done >= limit:
                    print("chunk done", flush=True)
                    sys.exit(3)
                done += 1
                frame(i / FPS).save(p + ".tmp.png")
                os.replace(p + ".tmp.png", p)
            if i % 60 == 0:
                print("frame", i, flush=True)
        print("rendered")
    elif "--encode" in sys.argv:
        os.makedirs(OUT, exist_ok=True)
        write_wav("/tmp/e2/_es2.wav", sound())
        base = os.path.join(OUT, "FISHWAY_EMPTY_FISHING_SPOT_V2")
        for fps, name, extra in ((60, base + "_60FPS_NO_MUSIC.mp4", []),
                                 (30, base + "_NO_MUSIC.mp4", ["-vf", "select='not(mod(n\\,2))',setpts=N/30/TB"])):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "60", "-i", os.path.join(FR, "f%04d.png"),
                            "-i", "/tmp/e2/_es2.wav", *extra, "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", name], check=True)
        print("done")
