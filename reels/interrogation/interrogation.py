"""FISHWAY - CAL & BRODY: THE INTERROGATION   (17.9 s, 270x480 game grid -> 1080x1920, 30 fps)

A straight-faced police interrogation that turns out to be about a leaked fishing spot.

 S1a 0.00-0.80  XCU (2x grid): evidence folder slams onto the metal table.            [visual hook]
 S1b 0.80-3.00  WIDE (1x): Brody under the light, chair, mirror, clock 2:47, recorder.  [text hook]
                Cal (off): "I'm only going to ask you once."                             [verbal hook]
 S2a 3.00-4.60  MCU Cal (2x), leaning in, slow push.  "Who did you tell?"
 S2b 4.60-6.00  OTS past Cal's shoulder onto Brody (2x).  "Nobody."  He looks away, back.
 S3  6.00-9.00  OVERHEAD (1x): Cal's hand slides a face-down photo across the table.  "Then explain this."
 S4  9.00-12.50 REVEAL (1x): the photo - their quiet spot, now 37 anglers.  Cal (off): "Thirty-seven people, Brody."
 S5 12.50-17.30 XCU Brody (4x): looks down, silence, looks back up.  "...Does the group chat count?"
 S6 17.30-17.90 Black, bass hit; the official logo, small, in the last half second.

Cal on the LEFT facing right, Brody on the RIGHT facing left in every shot (180-degree rule).
Characters: master sheet sprites; close-up acting frames from tools/expressions.py (derived:
expressionless Cal, nervous Brody, blinks, eyes down) and Brody's consistent net from tools/netfix.py.
Each shot keeps ONE pixel scale (1x, 2x or 4x of the game grid); nothing is smooth-scaled.

python3 reels/interrogation/interrogation.py [A|B|C] [--clean]
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from pixelstudio import CW, CH, UP, SR, CREAM, Shot, sprite, render, finish, font, LOGO
from actlib import bob
from netfix import brody as brody_frame
from expressions import bust
import labkit as K

LIB = os.path.join(ROOT, "library")
OUT = os.path.join(LIB, "reels", "interrogation")
os.makedirs(OUT, exist_ok=True)

HOOKS = {"A": ["THE SUSPECT", "02:47 AM"], "B": ["HE HAD ONE JOB."], "C": ["THE INVESTIGATION", "DAY 01"]}
HOOK = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in HOOKS else "A"
CLEAN = "--clean" in sys.argv

# ================================================================== palette
CON = (58, 66, 76); CON_D = (44, 50, 60); CON_L = (72, 80, 90)       # concrete (blue-grey)
METAL = (96, 104, 112); METAL_D = (62, 68, 76); METAL_L = (150, 158, 166)
WARM = (255, 214, 150)
GLASS = (20, 26, 36)

# ================================================================== voices
def raw(path, a, b, fade=0.02):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.float32)[int(a * SR): int(b * SR)].copy()
    n = int(fade * SR)
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x


CALV = os.path.join(LIB, "voices", "cal_interrogation.mp3")
BROV = os.path.join(LIB, "voices", "brody_interrogation.mp3")
V = {"once": raw(CALV, 0.14, 2.06), "tell": raw(CALV, 2.44, 3.58), "explain": raw(CALV, 3.80, 5.14),
     "37": raw(CALV, 5.32, 7.12), "nobody": raw(BROV, 0.42, 1.48), "chat": raw(BROV, 1.86, 4.08)}
AT = {"once": 1.00, "tell": 3.35, "nobody": 4.80, "explain": 6.25, "37": 9.75, "chat": 14.75}
SUBS = {"once": "I'm only going to ask you once.", "tell": "Who did you tell?", "nobody": "Nobody.",
        "explain": "Then explain this.", "37": "Thirty-seven people, Brody.", "chat": "...Does the group chat count?"}
CUTS = [0.0, 0.80, 3.00, 4.60, 6.00, 9.00, 12.50, 17.30, 17.90]
DUR = CUTS[-1]


def dur(k):
    return len(V[k]) / SR


def speaking(k, T):
    return AT[k] <= T < AT[k] + dur(k)


def mouth_open(k, T):
    """Mouth frames follow the actual loudness of the line (not a fixed flap)."""
    if not speaking(k, T):
        return False
    i = int((T - AT[k]) * SR)
    seg = V[k][max(0, i - 600): i + 600]
    return float(np.sqrt(np.mean(seg ** 2))) > 0.035


def blink(T, times, d=0.12):
    return any(t0 <= T < t0 + d for t0 in times)


# ================================================================== captions + hook text (1x canvas)
def caption(img, text, y=348):
    """Cinematic captions: white, 1 px black outline, one consistent line inside the safe zone."""
    if CLEAN:
        return
    d = ImageDraw.Draw(img)
    size = 15
    f = font(size)
    while d.textlength(text, font=f) > CW - 28:
        size -= 1; f = font(size)
    w = d.textlength(text, font=f)
    x = (CW - w) / 2
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)]:
        d.text((x + dx, y + dy), text, font=f, fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=(242, 240, 236))


def shot_of(T):
    return max(i for i, c in enumerate(CUTS[:-1]) if T >= c)


def captions(img, T):
    """A caption shows while its line is spoken, lingers 0.25 s, and never crosses a cut."""
    for k in AT:
        if AT[k] <= T < AT[k] + dur(k) + 0.25 and (speaking(k, T) or shot_of(T) == shot_of(AT[k] + dur(k) - 0.01)):
            caption(img, SUBS[k])


def hook_text(img, T):
    if CLEAN or T < 0.85:
        return
    d = ImageDraw.Draw(img)
    lines = HOOKS[HOOK]
    y = 70
    d.line([(18, y - 6), (40, y - 6)], fill=(190, 40, 40), width=2)
    for i, ln in enumerate(lines):
        f = font(14 if i == 0 else 11)
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            d.text((18 + dx, y + dy), ln, font=f, fill=(0, 0, 0))
        d.text((18, y), ln, font=f, fill=(236, 232, 222) if i == 0 else (200, 196, 186))
        y += 18


# ================================================================== room pieces
def concrete(w, h, seed=3, base=CON):
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w, 3), np.float32) + np.array(base, np.float32)
    a += rng.normal(0, 3.5, (h, w, 1))
    for x in range(0, w, 46):                                            # block seams
        a[:, x:x + 1] *= 0.82
    for y in range(0, h, 30):
        a[y:y + 1] *= 0.85
    return a


def light_pool(w, h, cx, cy, rx, ry, amb=0.42, peak=1.3):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
    return amb + (peak - amb) * g


def quant(a, step=6):
    return (np.floor(a / step) * step).clip(0, 255).astype(np.uint8)


def clock(d, cx, cy, r, s=1):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(220, 220, 214), outline=(24, 26, 30), width=s)
    for k in range(12):
        a = k * np.pi / 6
        d.point((cx + np.cos(a) * (r - 2 * s), cy + np.sin(a) * (r - 2 * s)), fill=(40, 40, 44))
    for frac, ln, wd in [((2 + 47 / 60) / 12, r * 0.5, 2 * s), (47 / 60, r * 0.8, s)]:     # 2:47
        a = frac * 2 * np.pi - np.pi / 2
        d.line([(cx, cy), (cx + np.cos(a) * ln, cy + np.sin(a) * ln)], fill=(20, 20, 24), width=wd)


# ---------------------------------------------------------------- S1b wide room (1x)
TABLE_Y = 332                                    # far edge of the table top
def build_wide():
    a = concrete(CW, CH) * light_pool(CW, CH, 150, 250, 110, 190, amb=0.45, peak=1.18)[..., None]
    img = Image.fromarray(quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 392, CW, CH], fill=(30, 34, 40))                    # floor
    d.line([(0, 392), (CW, 392)], fill=(20, 22, 28))
    # one-way mirror (right of Brody) with faint reflection streaks
    mx0, my0, mx1, my1 = 186, 140, 266, 262
    d.rectangle([mx0 - 3, my0 - 3, mx1 + 3, my1 + 3], fill=METAL_D)
    d.rectangle([mx0, my0, mx1, my1], fill=GLASS)
    for k in range(3):
        d.line([(mx0 + 10 + k * 22, my1 - 4), (mx0 + 40 + k * 22, my0 + 6)], fill=(40, 48, 62))
    # wall clock (left)
    clock(d, 46, 118, 13)
    # lamp: drawn per frame (it sways)
    return img


WIDE = build_wide()


def lamp(img, cx, y0, sway, cone=True):
    if cone:                                                              # translucent cone: composited, never painted in
        ov = Image.new("RGBA", img.size)
        ImageDraw.Draw(ov).polygon([(cx + sway - 14, y0 + 14), (cx + sway + 14, y0 + 14), (cx + sway + 70, TABLE_Y + 10),
                                    (cx + sway - 70, TABLE_Y + 10)], fill=WARM + (16,))
        img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    x = cx + sway
    d.line([(cx, 0), (x, y0)], fill=(16, 16, 18, 255))
    d.polygon([(x - 7, y0), (x + 7, y0), (x + 16, y0 + 12), (x - 16, y0 + 12)], fill=(30, 34, 38, 255))
    d.line([(x - 16, y0 + 12), (x + 16, y0 + 12)], fill=(90, 94, 98, 255))
    d.rectangle([x - 4, y0 + 13, x + 4, y0 + 15], fill=WARM + (255,))


def chair_back(d, cx, y):
    for dx in (-34, 34):
        d.rectangle([cx + dx - 2, y, cx + dx + 2, y + 50], fill=(34, 36, 42), outline=(18, 18, 22))
    d.rectangle([cx - 36, y - 2, cx + 36, y + 6], fill=(38, 40, 46), outline=(18, 18, 22))


def table_front(img, y=TABLE_Y):
    d = ImageDraw.Draw(img)
    d.rectangle([14, y, CW - 14, y + 18], fill=METAL)                     # top surface (seen at a shallow angle)
    d.line([(14, y), (CW - 14, y)], fill=METAL_L)
    d.rectangle([10, y + 18, CW - 10, y + 26], fill=METAL_D)              # thick front edge
    d.line([(10, y + 26), (CW - 10, y + 26)], fill=(30, 34, 40))
    d.rectangle([16, y + 27, CW - 16, 398], fill=(46, 50, 58))            # steel modesty panel (bolted to the floor)
    for x in range(30, CW - 20, 40):
        d.point((x, y + 32), fill=(90, 96, 104)); d.point((x, 392), fill=(90, 96, 104))
    return d


def recorder(img, x, y, T, s=1):
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + 18 * s, y + 8 * s], fill=(22, 22, 26), outline=(60, 62, 70))
    d.rectangle([x + 3 * s, y + 2 * s, x + 11 * s, y + 5 * s], fill=(40, 42, 48))
    on = int(T * 2) % 2 == 0                                              # 1 Hz blink
    d.rectangle([x + 14 * s, y + 2 * s, x + 15 * s + s - 1, y + 3 * s + s - 1], fill=(230, 30, 30) if on else (70, 20, 20))


def folder_closed(img, x, y):
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + 40, y + 9], fill=(206, 170, 108), outline=(130, 100, 60))
    d.rectangle([x + 4, y - 2, x + 16, y], fill=(206, 170, 108))
    d.line([(x + 2, y + 3), (x + 30, y + 3)], fill=(176, 140, 88))


def s1b(t, p):
    T = CUTS[1] + t
    img = WIDE.copy()
    sway = int(round(np.sin(T * 1.3) * 1))
    lamp(img, 150, 46, sway)
    d = ImageDraw.Draw(img)
    chair_back(d, 162, 268)
    pose = "brody_think"                                                  # hand at his chin: uneasy, not grinning
    bs, pad = brody_frame(pose)
    bs = bs.transpose(Image.FLIP_LEFT_RIGHT)                              # facing left, toward Cal
    w0 = sprite(pose).width
    off = bs.width - pad - w0
    y = TABLE_Y - 90 - bob(T, period=2.2, amp=1)                          # seated: the table covers him below the chest
    img.alpha_composite(bs, (int(162 - w0 / 2) - off, y))
    table_front(img)
    folder_closed(img, 84, TABLE_Y + 5)
    recorder(img, 200, TABLE_Y + 6, T)
    a = np.asarray(img).astype(np.float32)                                # the room falls off into shadow
    a[..., :3] *= light_pool(CW, CH, 150, 260, 150, 260, amb=0.55, peak=1.05)[..., None]
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    hook_text(img, T)
    captions(img, T)
    return img


# ---------------------------------------------------------------- S1a the slam (2x grid)
def s1a(t, p):
    w, h = CW // 2, CH // 2
    a = np.zeros((h, w, 3), np.float32) + np.array(METAL, np.float32)
    a += np.random.default_rng(8).normal(0, 3, (h, w, 1))
    for y in range(0, h, 9):                                              # brushed-metal streaks
        a[y] *= 0.94
    a *= light_pool(w, h, 70, 110, 70, 90, amb=0.55, peak=1.15)[..., None]
    img = Image.fromarray(quant(a)).convert("RGBA")
    ov = Image.new("RGBA", img.size)
    o = ImageDraw.Draw(ov)
    hit = 0.30
    x0, y0, fw, fh = 12, 86, 110, 74
    if t < hit:                                                           # folder coming down: its shadow tightens
        k = t / hit
        grow = int(26 * (1 - k))
        o.rectangle([x0 + 6 - grow, y0 + 8 - grow, x0 + fw + 6 + grow, y0 + fh + 8 + grow], fill=(0, 0, 0, int(30 + 90 * k)))
        img.alpha_composite(ov)
        if k > 0.55:                                                      # last frames: the folder fills the top, falling
            d = ImageDraw.Draw(img)
            fy = int(y0 - 70 * (1 - k) / 0.45)
            d.rectangle([x0, fy, x0 + fw, fy + fh], fill=(206, 170, 108), outline=(120, 92, 54))
    else:
        jolt = 1 if hit <= t < hit + 0.1 and int(t * 30) % 2 == 0 else 0  # 1 px jolt on impact, 3 frames
        yy = y0 + jolt
        o.rectangle([x0 + 4, yy + 5, x0 + fw + 4, yy + fh + 5], fill=(0, 0, 0, 120))     # contact shadow
        if t < hit + 0.28:                                                # dust puffing out from under it
            u = (t - hit) / 0.28
            for k in range(14):
                ang = k * np.pi / 7
                r = 6 + u * 18
                o.point((x0 + fw / 2 + np.cos(ang) * (fw / 2 + r), yy + fh / 2 + np.sin(ang) * (fh / 2 + r * 0.6)),
                        fill=(220, 220, 220, int(170 * (1 - u))))
        img.alpha_composite(ov)
        d = ImageDraw.Draw(img)
        d.rectangle([x0, yy, x0 + fw, yy + fh], fill=(206, 170, 108), outline=(120, 92, 54))
        d.rectangle([x0 + 8, yy - 5, x0 + 36, yy], fill=(206, 170, 108), outline=(120, 92, 54))
        d.rectangle([x0 + 2, yy + fh - 2, x0 + fw - 2, yy + fh], fill=(236, 232, 220))  # paper edges
        d.rectangle([x0 + 58, yy + 14, x0 + 102, yy + 24], fill=(232, 228, 218))       # case label
        d.text((x0 + 60, yy + 13), "CASE 0247", font=font(8), fill=(40, 40, 46))
        d.line([(x0 + 10, yy + 40), (x0 + 74, yy + 40)], fill=(176, 140, 88))
        d.rectangle([x0 + fw - 22, yy + fh - 18, x0 + fw - 6, yy + fh - 10], fill=(170, 30, 30))   # red CONFIDENTIAL tab
    return img.resize((CW, CH), Image.NEAREST)


def extend(im, n):
    """The bust crops stop at the shoulders. Continue the body down by n rows using the bust's own
    bottom rows (jacket / hoodie), so a close-up never shows a cut-off edge in mid-air."""
    a = np.array(im)
    rows = np.where(a[..., 3].max(1) > 0)[0]
    last = a[rows[-1]:rows[-1] + 1]                                       # the lowest drawn row, held straight down
    ext = np.concatenate([a[: rows[-1] + 1]] + [last] * n, axis=0)
    return Image.fromarray(ext)


# ---------------------------------------------------------------- S2a MCU Cal (2x grid)
def s2a(t, p):
    T = CUTS[2] + t
    w, h = CW // 2, CH // 2
    a = concrete(w, h, seed=11, base=(54, 62, 72)) * light_pool(w, h, 60, 90, 60, 80, amb=0.5, peak=1.15)[..., None]
    img = Image.fromarray(quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([96, 30, 100, 200], fill=(40, 44, 52))                    # door frame behind him
    d.rectangle([101, 30, 135, 200], fill=(46, 52, 60))
    state = "talk" if mouth_open("tell", T) else "blink" if blink(T, [3.18, 4.42]) else "serious"
    face = extend(bust("cal", state), 20)
    push = int(p * 5)                                                     # leans in: 5 grid px over the shot
    fx, fy = 22 + push // 2, 88 + push
    img.alpha_composite(face, (fx, fy))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 162, w, h], fill=METAL)                               # table edge in the foreground
    d.line([(0, 162), (w, 162)], fill=METAL_L)
    d.line([(0, 163), (w, 163)], fill=METAL_D)
    a = np.asarray(img).astype(np.float32)
    a[..., :3] *= light_pool(w, h, 55, 140, 70, 110, amb=0.6, peak=1.05)[..., None]
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).resize((CW, CH), Image.NEAREST)
    captions(img, T)
    return img


# ---------------------------------------------------------------- S2b OTS onto Brody (2x grid)
def silhouette(im, rim=(120, 100, 80)):
    a = np.array(im)
    m = a[..., 3] > 0
    a[m, :3] = (12, 14, 18)
    edge = m & ~np.roll(m, -1, axis=1)                                    # warm rim on the side facing the lamp
    a[edge, :3] = rim
    return Image.fromarray(a)


CAL_SIL = silhouette(bust("cal", "serious"))


def brody_bust_img(state, facing_cal=True, ext=0):
    im = bust("brody", state)
    if ext:
        im = extend(im, ext)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if facing_cal else im


def s2b(t, p):
    T = CUTS[3] + t
    w, h = CW // 2, CH // 2
    a = concrete(w, h, seed=5) * light_pool(w, h, 80, 100, 60, 80, amb=0.5, peak=1.2)[..., None]
    img = Image.fromarray(quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([92, 50, w, 170], fill=GLASS)                             # the mirror behind him
    d.rectangle([90, 48, 92, 172], fill=METAL_D)
    away = 5.42 <= T < 5.80                                               # avoids eye contact, then back
    state = "talk" if mouth_open("nobody", T) else "blink" if blink(T, [4.66, 5.86]) else "nervous"
    face = brody_bust_img(state, facing_cal=not away)
    fy = 96 - bob(T, period=1.8, amp=1)                                   # shoulders go behind the table edge
    img.alpha_composite(face, (56, fy))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 168, w, h], fill=METAL); d.line([(0, 168), (w, 168)], fill=METAL_L)
    sil = CAL_SIL.resize((CAL_SIL.width * 2 // 2, CAL_SIL.height), Image.NEAREST)
    img.alpha_composite(sil, (-26, 108))                                  # Cal's head + cap, foreground left
    d = ImageDraw.Draw(img)                                               # ...and his shoulder, down out of frame
    d.polygon([(0, 168), (30, 168), (44, 182), (48, h), (0, h)], fill=(12, 14, 18))
    d.line([(30, 168), (44, 182), (48, h)], fill=(120, 100, 80))
    img = img.resize((CW, CH), Image.NEAREST)
    captions(img, T)
    return img


# ---------------------------------------------------------------- S3 overhead evidence (1x)
def build_top():
    a = np.zeros((CH, CW, 3), np.float32) + np.array(METAL, np.float32)
    a += np.random.default_rng(21).normal(0, 3, (CH, CW, 1))
    for y in range(0, CH, 7):
        a[y] *= 0.95
    a *= light_pool(CW, CH, 135, 240, 120, 190, amb=0.45, peak=1.2)[..., None]
    img = Image.fromarray(quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, CW, 6], fill=(20, 22, 28)); d.rectangle([0, CH - 6, CW, CH], fill=(20, 22, 28))
    # the folder, open, near Cal's side (bottom left)
    d.rectangle([20, 300, 120, 372], fill=(206, 170, 108), outline=(120, 92, 54))
    d.rectangle([24, 304, 116, 368], fill=(234, 230, 218))
    for k in range(6):
        d.line([(30, 314 + k * 8), (100 - (k % 2) * 20, 314 + k * 8)], fill=(150, 150, 156))
    d.rectangle([84, 308, 110, 324], fill=(70, 70, 76))                   # a mugshot-style print, too small to read
    return img


TOP = build_top()


def hand_top(d, x, y, flip=False):
    """Cal's right hand from above: grey hoodie sleeve coming in from the bottom of frame, the
    back of the hand, four fingers spread flat on the photo, thumb to the side."""
    d.polygon([(x - 30, CH), (x + 26, CH), (x + 16, y + 20), (x - 14, y + 20)], fill=(100, 102, 112), outline=(30, 30, 36))
    d.line([(x - 14, y + 26), (x + 16, y + 26)], fill=(70, 72, 80))                                # cuff
    d.rounded_rectangle([x - 12, y + 2, x + 14, y + 24], 6, fill=(240, 186, 140), outline=(140, 90, 60))
    for k in range(4):
        d.rounded_rectangle([x - 11 + k * 6, y - 10, x - 7 + k * 6, y + 4], 2, fill=(240, 186, 140), outline=(140, 90, 60))
    d.rounded_rectangle([x + 12, y + 8, x + 20, y + 14], 3, fill=(240, 186, 140), outline=(140, 90, 60))


def s3(t, p):
    T = CUTS[4] + t
    img = TOP.copy()
    d = ImageDraw.Draw(img)
    recorder(img, 210, 60, T, s=2)
    # Brody's hands at the far side (top), restless
    # the photo, face down, sliding from Cal (bottom) toward Brody (top)
    u = np.clip((T - 6.55) / 1.45, 0, 1)
    u = u * u * (3 - 2 * u)
    py = int(400 - u * 150)
    px = int(160 - u * 10)
    d.rectangle([px - 40 + 3, py - 30 + 3, px + 40 + 3, py + 30 + 3], fill=(30, 32, 38))      # shadow
    d.rectangle([px - 40, py - 30, px + 40, py + 30], fill=(238, 236, 230), outline=(170, 168, 160))
    d.text((px - 30, py + 16), "EVIDENCE 03", font=font(7), fill=(150, 150, 156))
    if T < 8.15:                                                          # his hand rides on it, then withdraws
        hand_top(d, px + 6, py + 16)
    else:
        k = min(1, (T - 8.15) / 0.3)
        hand_top(d, px + 6, int(py + 16 + 200 * k))
    captions(img, T)
    return img


# ---------------------------------------------------------------- S4 the photograph (1x)
PHOTO = (18, 64, 252, 408)                                                # print on the table


def mini_angler(jacket, hat, waders=(54, 66, 52)):
    """A ~10x22 angler for the photo: hat, face, jacket, waders, float rod held up and out."""
    img = Image.new("RGBA", (16, 24))
    d = ImageDraw.Draw(img)
    d.rectangle([5, 0, 9, 2], fill=hat)
    d.rectangle([5, 3, 9, 5], fill=(232, 182, 140))
    d.rectangle([4, 6, 10, 13], fill=jacket)
    d.rectangle([4, 14, 10, 22], fill=waders)
    d.line([(6, 22), (6, 23)], fill=(30, 30, 30)); d.line([(9, 22), (9, 23)], fill=(30, 30, 30))
    return img


def build_photo():
    W, H = PHOTO[2] - PHOTO[0], PHOTO[3] - PHOTO[1]
    world = K.WoodlandRiver(W, "day", seed=5, horizon=120, bank_y=300, water="riffle", far="pines")
    scene = world.render(0.0).convert("RGBA").crop((0, 20, W, 20 + H))
    d = ImageDraw.Draw(scene)
    rng = np.random.default_rng(37)
    jackets = [(196, 52, 46), (60, 90, 150), (226, 166, 40), (70, 110, 70), (110, 110, 120), (160, 80, 140),
               (230, 120, 40), (40, 60, 70)]
    hats = [(30, 30, 34), (150, 100, 60), (200, 40, 40), (240, 240, 236), (70, 90, 60)]
    spots = []
    for i in range(14):                                                   # far bank, shoulder to shoulder
        spots.append((8 + i * 15 + int(rng.integers(-2, 3)), 98 + int(rng.integers(-2, 2)), 0.0))
    for i in range(9):                                                    # wading mid-river
        spots.append((14 + i * 24 + int(rng.integers(-3, 4)), 170 + int(rng.integers(-8, 9)), 1.0))
    for i in range(14):                                                   # near bank
        spots.append((4 + i * 16 + int(rng.integers(-2, 3)), 262 + int(rng.integers(-4, 5)), 0.0))
    assert len(spots) == 37
    for k, (x, y, wading) in enumerate(sorted(spots, key=lambda s: s[1])):
        a = mini_angler(jackets[k % len(jackets)], hats[(k * 3) % len(hats)])
        if wading:
            a = a.crop((0, 0, 16, 16))                                    # legs under the water
        far = y < 130
        if far:
            a = a.resize((a.width * 2 // 3 or 1, a.height * 2 // 3 or 1), Image.NEAREST)
        scene.alpha_composite(a, (x, y - a.height))
        hx, hy = x + (6 if not far else 4), y - a.height + (8 if not far else 5)
        tip = (hx + int(rng.integers(10, 26)) * (1 if k % 2 else -1), hy - int(rng.integers(14, 26)))
        d.line([(hx, hy), tip], fill=(30, 30, 32))                          # float rod
        d.line([tip, (tip[0] + 2, hy + 18)], fill=(220, 220, 220))          # line down to the water
        d.point((tip[0] + 2, hy + 18), fill=(236, 80, 50))                  # float
        if wading:
            d.line([(x + 2, y - 8), (x + 12, y - 8)], fill=(200, 220, 236))   # ripple at the waders
    a = np.asarray(scene).astype(np.float32)
    a[..., :3] = a[..., :3] * 0.92 + np.array([18, 12, 0]) * 1.0          # a slightly warm, printed look
    scene = Image.fromarray(quant(a, 5))
    d = ImageDraw.Draw(scene)
    d.text((W - 62, H - 16), "11 29 '26 06:12", font=font(7), fill=(255, 150, 40))   # camera date stamp
    return scene


PHOTO_IMG = build_photo()


def s4(t, p):
    T = CUTS[5] + t
    img = TOP.copy().crop((0, 0, CW, CH))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = PHOTO
    d.rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 6], fill=(244, 242, 236), outline=(170, 168, 160))   # white print border
    img.alpha_composite(PHOTO_IMG, (x0, y0))
    d.rectangle([x0 - 4, y1 - 18, x0 + 58, y1 - 4], fill=(236, 210, 70), outline=(120, 100, 30))  # evidence sticker
    d.text((x0, y1 - 17), "EXHIBIT 03", font=font(8), fill=(40, 34, 20))
    captions(img, T)
    return img


# ---------------------------------------------------------------- S5 XCU Brody (4x grid)
def s5(t, p):
    T = CUTS[6] + t
    w, h = 68, 120                                                        # 4x grid: the frame crops his cap brim and shoulders
    a = concrete(w, h, seed=9) * light_pool(w, h, 36, 30, 30, 40, amb=0.45, peak=1.15)[..., None]
    img = Image.fromarray(quant(a)).convert("RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 10, 18, 90], fill=GLASS)
    if T < 14.25:
        state = "blink" if blink(T, [13.55]) else "down"                   # looks down... silence
        dy = 2
    else:
        state = "talk" if mouth_open("chat", T) else "blink" if blink(T, [14.42, 16.62]) else "nervous"
        dy = 0 if T > 14.45 else 1                                        # slowly looks back up
    face = brody_bust_img(state, facing_cal=True)
    img.alpha_composite(face, (-4, 20 + dy))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 92, w, h], fill=METAL); d.line([(0, 92), (w, 92)], fill=METAL_L)     # the table edge hides his chest
    if 14.35 <= T < 15.6:                                                 # one bead of sweat at the temple
        sy = int(20 + 32 + (T - 14.35) * 6)
        d = ImageDraw.Draw(img)
        d.point((10, sy), fill=(200, 230, 250)); d.point((10, sy + 1), fill=(160, 200, 230))
    a = np.asarray(img).astype(np.float32)
    a[..., :3] *= light_pool(w, h, 34, 70, 36, 60, amb=0.6, peak=1.05)[..., None]
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).resize((w * 4, h * 4), Image.NEAREST).crop((1, 0, 1 + CW, CH))
    captions(img, T)
    return img


# ---------------------------------------------------------------- S6 black + tiny logo
def _logo(width):
    rgb = Image.open(LOGO).convert("RGB")
    a = np.asarray(rgb).astype(np.float32)
    bg = np.array(rgb.getpixel((8, 8)), np.float32)
    al = np.clip((np.sqrt(((a - bg) ** 2).sum(-1)) - 14) / 26, 0, 1)
    lg = Image.fromarray(np.dstack([a, al * 255]).astype(np.uint8))
    lg = lg.crop(lg.getbbox())
    return lg.resize((width, int(lg.height * width / lg.width)), Image.LANCZOS)


SMALL_LOGO = _logo(260)


def s6(t, p):
    full = finish(Image.new("RGBA", (CW, CH), (0, 0, 0, 255)), grain=0)
    if t >= 0.12:                                                         # the last ~half second only
        full.paste(SMALL_LOGO, ((CW * UP - SMALL_LOGO.width) // 2, (CH * UP - SMALL_LOGO.height) // 2), SMALL_LOGO)
    return full


DRAW = [s1a, s1b, s2a, s2b, s3, s4, s5, s6]
SHOTS = [Shot(CUTS[i + 1] - CUTS[i], f, f.__name__) for i, f in enumerate(DRAW)]

# ================================================================== audio
N = int(SR * DUR)
tt = np.arange(N) / SR


def put(buf, x, at):
    i = int(at * SR); j = min(len(buf), i + len(x))
    if 0 <= i < len(buf):
        buf[i:j] += x[: j - i]


def noise(n, seed, smooth=1):
    x = np.random.default_rng(seed).standard_normal(n)
    if smooth > 1:
        x = np.convolve(x, np.ones(smooth) / smooth, "same")
    return x.astype(np.float32)


def env(n, a=0.005, d=0.2):
    x = np.arange(n) / SR
    return (np.minimum(1, x / a) * np.exp(-x / d)).astype(np.float32)


def slam():
    n = int(0.9 * SR); x = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (70 * np.exp(-x * 6) + 38) * x) * np.exp(-x * 7)
    slap = noise(n, 1, 3) * np.exp(-x * 45)
    ring = (np.sin(2 * np.pi * 410 * x) + 0.6 * np.sin(2 * np.pi * 977 * x)) * np.exp(-x * 9) * 0.15
    return ((thump * 0.9 + slap * 0.6 + ring) * 0.8).astype(np.float32)


def tick():
    n = int(0.03 * SR)
    return (noise(n, 4, 2) * env(n, 0.001, 0.006) * 0.05).astype(np.float32)


def creak(d=0.45, seed=6):
    n = int(d * SR); x = np.arange(n) / SR
    f = 180 + 90 * np.sin(np.pi * x / d)
    w = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + noise(n, seed, 4) * 0.3
    return (w * np.sin(np.pi * x / d) * 0.05).astype(np.float32)


def paper_slide(d=1.45):
    n = int(d * SR); x = np.arange(n) / SR
    s = noise(n, 9, 2) - noise(n, 10, 14)
    return (s * np.sin(np.pi * x / d) ** 0.7 * 0.06).astype(np.float32)


def bass_hit(vol=0.5):
    n = int(1.6 * SR); x = np.arange(n) / SR
    return ((np.sin(2 * np.pi * (52 * np.exp(-x * 1.5) + 30) * x) * np.exp(-x * 2.2)
             + noise(n, 12, 40) * np.exp(-x * 5) * 0.4) * vol).astype(np.float32)


def ambience():
    room = noise(N, 2, 200) * 0.05
    hum = (np.sin(2 * np.pi * 120 * tt) * 0.010 + np.sin(2 * np.pi * 240 * tt) * 0.004).astype(np.float32)
    a = room + hum
    for s in np.arange(1.0, CUTS[7], 1.0):                                  # the clock, once a second
        put(a, tick(), s)
    a[tt >= CUTS[7]] = 0
    return a


def sfx():
    s = np.zeros(N, np.float32)
    put(s, slam(), 0.30)
    put(s, creak(), 4.50)                                                  # Brody shifts in his chair
    put(s, paper_slide(), 6.55)
    put(s, bass_hit(0.35), CUTS[5])                                        # the photo lands on screen
    put(s, creak(0.35, 7), 12.62)
    put(s, bass_hit(0.6), CUTS[7])
    return s


def drone():
    """Low suspense bed: two low sines a fifth apart with slow beating, a dark pad swelling from
    the question to the reveal, then pulled out before the confession."""
    base = (np.sin(2 * np.pi * 49 * tt) + 0.6 * np.sin(2 * np.pi * 73.4 * tt + 0.4 * np.sin(2 * np.pi * 0.13 * tt))
            + 0.25 * np.sin(2 * np.pi * 98.3 * tt))
    pad = noise(N, 15, 60) * 0.5
    lvl = np.interp(tt, [0, 0.9, 3.0, 9.0, 11.8, 13.0, DUR], [0.0, 0.25, 0.45, 0.8, 0.85, 0.0, 0.0])
    return ((base * 0.05 + pad * 0.06) * lvl).astype(np.float32)


def dialogue():
    v = np.zeros(N, np.float32)
    for k, at in AT.items():
        put(v, V[k] / np.abs(V[k]).max() * 0.9, at)
    return v


def write_wav(path, x, norm=True):
    x = np.asarray(x, np.float32)
    if norm:
        x = x / max(1e-6, np.abs(x).max()) * 0.85
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def mux(video, wav, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-af", "loudnorm=I=-15:TP=-1.5:LRA=11,alimiter=limit=0.89:level=disabled",
                    "-shortest", "-movflags", "+faststart", out], check=True)


def mix():
    vo, amb, fx, mu = dialogue(), ambience(), sfx(), drone()
    return vo, amb, fx, mu, vo * 1.0 + amb * 0.9 + fx * 1.0 + mu * 1.0


if __name__ == "__main__":
    vo, amb, fx, mu, full = mix()
    name = {"A": "FINAL", "B": "HOOK_B", "C": "HOOK_C"}[HOOK] if not CLEAN else "CLEAN_NO_SUBTITLES"
    base = os.path.join(OUT, f"_video_{name}.mp4")
    render(SHOTS, base, amb)
    wav = os.path.join(OUT, f"_{name}.wav")
    write_wav(wav, full)
    mux(base, wav, os.path.join(OUT, f"FISHWAY_THE_INTERROGATION_{name}.mp4"))
    os.remove(base); os.remove(wav)
    if HOOK == "A" and not CLEAN:
        stems = os.path.join(OUT, "stems"); os.makedirs(stems, exist_ok=True)
        for k, x in [("dialogue", vo), ("ambience", amb), ("sfx", fx), ("music_drone", mu), ("full_mix", full)]:
            write_wav(os.path.join(stems, f"{k}.wav"), x, norm=(k == "full_mix"))
        finish(s1b(1.6, 0.5)).save(os.path.join(OUT, "FISHWAY_THE_INTERROGATION_COVER.jpg"), quality=94)
    print("done", name, DUR)
