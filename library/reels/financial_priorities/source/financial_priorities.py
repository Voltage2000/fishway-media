"""FISHWAY - 'Financial Priorities'  (17.7 s, 270x480 game pixels x4 = 1080x1920, 30 fps)

 S2  0.00-2.70  Phone close-up (Cal's hand on it): BANK  "Your account balance is below $100."  (slides in, phone buzzes)
 S3  2.70-5.10  Workshop. Cal: "I really need to stop spending money."
 S4  5.10-7.00  Phone: TACKLE SHOP  "20% OFF ALL CENTREPIN REELS"  (lands on top of the bank alert)
 S5  7.00-8.80  Snap zooms into Cal's eyes (3x -> 4x -> 6x, integer steps, BWAM each), the eyes
                go from shock to a scheming smirk (shing).
 S6  8.80-13.90 HARD CUT: the tackle shop. Cal holds up his new centrepin float rod (price tag
                still on the reel). Brody: "I thought you were broke?"  Cal, deadpan: "I saved 20%."
 S7 13.90-14.20 Black.
 S8 14.20-17.70 FISHWAY credit (3.5 s): official logo + @fishwaygear on black.

Characters: master sheet sprites only (Brody's frames with the consistent net from tools/netfix).
Props drawn on the game grid: phone + notifications, the centrepin (drum, ported spool face,
centre pin, two handles, reel foot on the seat, under a long float rod with cork handle).

python3 reels/financial_priorities.py -> library/reels/financial_priorities/FISHWAY_FINANCIAL_PRIORITIES_FINAL.mp4 / _NO_MUSIC.mp4 / _COVER.jpg
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "lab"))
from pixelstudio import CW, CH, UP, SR, CREAM, GOLD, Shot, sprite, render, finish, font, subtitle, LOGO, note
from actlib import bob, hand
from netfix import brody as brody_frame

LIB = os.path.join(HERE, "..", "library")
OUT = os.path.join(LIB, "reels", "financial_priorities")
SRCD = os.path.join(OUT, "source")
os.makedirs(OUT, exist_ok=True)


# ================================================================== voices (cut by the generations' word timings)
def raw(path, a, b, fade=0.025):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, np.float32)[int(a * SR): int(b * SR)].copy()
    n = int(fade * SR)
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    return x


CALV = os.path.join(LIB, "voices", "cal_financial_priorities.mp3")
V = {"stop": raw(CALV, 0.74, 2.98), "saved": raw(CALV, 3.48, 5.30),
     "broke": raw(os.path.join(LIB, "voices", "brody_financial_priorities.mp3"), 0.28, 1.95)}
AT = {"stop": 2.85, "broke": 10.05, "saved": 12.05}
CUT = [0.0, 2.70, 5.10, 7.00, 8.80, 13.90]
DUR = 17.70
CREDIT = 14.20                                                           # FISHWAY credit card after the black


def speaking(k, T):
    return AT[k] <= T < AT[k] + len(V[k]) / SR


def talk(prefix, k, T, rest):
    if speaking(k, T):
        return f"{prefix}_talk_a" if int((T - AT[k]) * 7) % 2 == 0 else f"{prefix}_talk_b"
    return rest


# ================================================================== the workshop (same plate + bench mask as LAB EP01)
def plate(path, w, h, colours=56):
    im = Image.open(path).convert("RGB").resize((w, h), Image.LANCZOS)
    return im.quantize(colours, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGBA")


SHOP_W = plate(os.path.join(LIB, "lab", "ep01_v3", "plates_source", "02_workshop_dialogue.png"), 360, 480)
EDGE = 352                                                               # back edge of that bench (measured for LAB EP01)
X_W = 46
BENCH = np.array(SHOP_W); BENCH[:EDGE, :, 3] = 0
BENCH = Image.fromarray(BENCH)


def clean_phone_hold():
    """cal_phone_hold is cut from the sheet with the sheet's own label ('Ph...') under it; drop
    everything below his torso (it sits behind the bench anyway)."""
    a = np.array(sprite("cal_phone_hold"))
    a[80:] = 0
    return Image.fromarray(a)


PHONE_HOLD = clean_phone_hold()


def shadow_on_wall(img, s, x, y, alpha=70):
    m = np.array(s)[..., 3] > 0
    sh = np.zeros(m.shape + (4,), np.uint8)
    sh[..., :3] = (16, 8, 6); sh[m, 3] = alpha
    img.alpha_composite(Image.fromarray(sh).filter(ImageFilter.BoxBlur(2)), (x + 5, y + 4))


def contact(img, x, w, edge):
    ov = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(ov)
    d.rectangle([x + 4, edge - 3, x + w - 4, edge - 1], fill=(10, 6, 4, 70))
    d.rectangle([x + 2, edge, x + w - 2, edge + 2], fill=(10, 6, 4, 90))
    img.alpha_composite(ov)


def workshop(cal_img, belt, T, cx=134):
    img = SHOP_W.copy()
    x = int(cx + X_W - cal_img.width / 2)
    y = EDGE - belt - bob(T, period=2.6, amp=1)
    shadow_on_wall(img, cal_img, x, y)
    img.alpha_composite(cal_img, (x, y))
    contact(img, x, cal_img.width, EDGE)
    img.alpha_composite(BENCH)
    return img.crop((X_W, 0, X_W + CW, CH))


def s1(t, p):                                                            # Cal on his phone
    T = t
    img = workshop(PHONE_HOLD, 70, T)
    if 0.35 < T < 0.66 and int(T * 30) % 2 == 0:                         # bzzt marks by the phone
        d = ImageDraw.Draw(img)
        for dx, dy in [(-2, -6), (6, -8), (10, -2)]:
            d.line([(150 + dx, 266 + dy), (153 + dx, 263 + dy)], fill=(250, 240, 200))
    return img


def s3(t, p):                                                            # "I really need to stop spending money."
    T = CUT[1] + t
    name = talk("cal", "stop", T, "cal_idle")
    img = workshop(sprite(name), 104, T)
    if speaking("stop", T) or T < AT["stop"] + len(V["stop"]) / SR + 0.2:
        if T > AT["stop"] - 0.05:
            subtitle(img, "I really need to stop", 64, 15)
            subtitle(img, "spending money.", 86, 15)
    return img


# ================================================================== the phone (close-up)
SKY = [(18, 22, 44), (40, 40, 76), (96, 62, 92), (176, 98, 86)]


def wallpaper(w, h):
    """Lock screen: a pixel dusk over the river (banded, no gradients)."""
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    bands = [0, 0.38, 0.6, 0.72]
    for i, c in enumerate(SKY):
        y0 = int(bands[i] * h)
        y1 = int((bands[i + 1] if i + 1 < len(bands) else 0.78) * h)
        d.rectangle([0, y0, w, y1], fill=c + (255,))
    rng = np.random.default_rng(2)
    hz = int(0.78 * h)
    for x in range(0, w, 3):
        hh = int(rng.integers(6, 20))
        d.polygon([(x - 2, hz), (x + 1, hz - hh), (x + 4, hz)], fill=(16, 18, 30, 255))
    d.rectangle([0, hz, w, h], fill=(28, 34, 60, 255))
    for k in range(5):
        d.line([(w // 2 - 20 + k * 3, hz + 6 + k * 7), (w // 2 + 4 + k * 5, hz + 6 + k * 7)], fill=(196, 132, 110, 255))
    return img


PHONE = (20, 54, 250, 440)                                               # bezel box on the 270x480 grid
SCREEN = (30, 72, 240, 414)
WALL = wallpaper(SCREEN[2] - SCREEN[0], SCREEN[3] - SCREEN[1])


def phone_base(shake=0):
    img = Image.new("RGBA", (CW, CH), (36, 26, 22, 255))
    bg = SHOP_W.crop((X_W, 0, X_W + CW, CH)).filter(ImageFilter.BoxBlur(3))    # the room, out of focus
    a = np.asarray(bg).astype(np.float32); a[..., :3] *= 0.55
    img.alpha_composite(Image.fromarray(a.astype(np.uint8)))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = PHONE
    x0 += shake; x1 += shake
    d.rounded_rectangle([x0, y0, x1, y1], 14, fill=(20, 22, 26, 255), outline=(70, 74, 82, 255))
    d.line([(x0 + 8, y0 + 2), (x1 - 8, y0 + 2)], fill=(110, 114, 122, 255))
    sx0, sy0 = SCREEN[0] + shake, SCREEN[1]
    img.alpha_composite(WALL, (sx0, sy0))
    d.rounded_rectangle([sx0 + 62, y0 + 6, sx0 + 108, y0 + 12], 3, fill=(8, 8, 10, 255))   # speaker / camera
    f = font(30)
    d.text((CW // 2 - 40 + shake, sy0 + 16), "9:41", font=f, fill=(244, 238, 226, 255))
    d.text((CW // 2 - 44 + shake, sy0 + 50), "Thursday, Dec 3", font=font(9), fill=(230, 224, 212, 255))
    # Cal's thumb on the left edge + fingers on the right edge (he's holding it)
    skin, sk_d = (232, 182, 140, 255), (190, 136, 100, 255)
    d.rounded_rectangle([x0 - 14, 300, x0 + 10, 336], 8, fill=skin, outline=sk_d)
    for k in range(3):
        d.rounded_rectangle([x1 - 8, 250 + k * 26, x1 + 14, 272 + k * 26], 7, fill=skin, outline=sk_d)
    return img


def card(img, y, app, colour, lines, big=False, shake=0):
    """An iOS-style notification card: app icon, app name, 'now', then the message in big type."""
    d = ImageDraw.Draw(img)
    x0, x1 = SCREEN[0] + 6 + shake, SCREEN[2] - 6 + shake
    h = 30 + len(lines) * (20 if big else 18)
    d.rounded_rectangle([x0, y, x1, y + h], 7, fill=(238, 236, 240, 245), outline=(200, 198, 206, 255))
    d.rounded_rectangle([x0 + 6, y + 6, x0 + 18, y + 18], 3, fill=colour + (255,))
    d.text((x0 + 23, y + 7), app, font=font(10), fill=(60, 60, 70, 255))
    d.text((x1 - 24, y + 7), "now", font=font(9), fill=(120, 120, 130, 255))
    f = font(16 if big else 14)
    for i, ln in enumerate(lines):
        d.text((x0 + 8, y + 25 + i * (20 if big else 18)), ln, font=f, fill=(20, 20, 26, 255))
    return y + h


def bank_icon(img, x, y):
    d = ImageDraw.Draw(img)
    d.polygon([(x + 6, y + 1), (x + 11, y + 4), (x + 1, y + 4)], fill=(255, 255, 255, 255))
    for k in range(3):
        d.line([(x + 2 + k * 4, y + 6), (x + 2 + k * 4, y + 9)], fill=(255, 255, 255, 255))


def slide(t, at, dur=0.16):
    """Card drop-in: 0 -> 1 over a few frames (ease out), stepped to whole pixels."""
    u = np.clip((t - at) / dur, 0, 1)
    return 1 - (1 - u) ** 3


def buzz(t, at, dur=0.32):
    return (2 if int(t * 30) % 2 else -2) if at <= t < at + dur else 0


BANK_LINES = ["Your account balance", "is below $100."]
SALE_LINES = ["20% OFF ALL", "CENTREPIN REELS"]


def s2(t, p):
    T = CUT[0] + t
    sh = buzz(T, 0.30)
    img = phone_base(sh)
    k = slide(T, 0.30)
    y = int(SCREEN[1] + 74 - (1 - k) * 60)
    if T >= 0.30:
        card(img, y, "BANK", (40, 110, 70), BANK_LINES, shake=sh)
        bank_icon(img, SCREEN[0] + 12 + sh, y + 6)
    return img


def s4(t, p):
    T = CUT[2] + t
    sh = buzz(T, 5.28)
    img = phone_base(sh)
    k = slide(T, 5.28)
    yb = SCREEN[1] + 74
    if T >= 5.28:                                                        # the sale pushes the bank alert down
        yb = int(yb + k * 62)
    card(img, yb, "BANK", (40, 110, 70), BANK_LINES, shake=sh)
    bank_icon(img, SCREEN[0] + 12 + sh, yb + 6)
    if T >= 5.28:
        y = int(SCREEN[1] + 74 - (1 - k) * 60)
        card(img, y, "TACKLE SHOP", (196, 54, 46), SALE_LINES, big=True, shake=sh)
        d = ImageDraw.Draw(img)                                          # hook icon
        x0 = SCREEN[0] + 12 + sh
        d.line([(x0 + 6, y + 8), (x0 + 6, y + 14)], fill=(255, 255, 255, 255))
        d.arc([x0 + 2, y + 11, x0 + 8, y + 17], 0, 180, fill=(255, 255, 255, 255))
    return img


# ================================================================== the eyes (integer snap zooms)
def bust(name):
    """Bust crops carry a sliver of the sheet's frame line down their left edge: drop it."""
    a = np.array(sprite(name))
    a[:, :3] = 0
    return Image.fromarray(a)


def burst(img, colour):
    d = ImageDraw.Draw(img)
    cx, cy = CW // 2, CH // 2
    for k in range(28):
        a = k * np.pi * 2 / 28
        d.polygon([(cx, cy), (cx + np.cos(a) * 400, cy + np.sin(a) * 400),
                   (cx + np.cos(a + 0.09) * 400, cy + np.sin(a + 0.09) * 400)], fill=colour)


def s5(t, p):
    T = CUT[3] + t
    smirk = T >= 8.0
    face = bust("cal_bust_smirk" if smirk else "cal_bust_surprised")
    img = Image.new("RGBA", (CW, CH), (24, 12, 16, 255))
    zoom = 3 if T < 7.3 else 4 if T < 7.6 else 6
    burst(img, (54, 18, 24, 255) if not smirk else (70, 50, 14, 255))
    ex, ey = 50, 40                                                      # between the eyes on the bust sprite
    big = face.resize((face.width * zoom, face.height * zoom), Image.NEAREST)
    cx, cy = (CW // 2, CH // 2) if zoom == 3 else (CW // 2, CH // 2 + 10)
    img.alpha_composite(big, (int(cx - ex * zoom), int(cy - ey * zoom)))
    if smirk and int(T * 15) % 2 == 0 and T < 8.35:                      # a glint in his eye
        d = ImageDraw.Draw(img)
        gx, gy = cx - 4 * zoom, cy - 3 * zoom
        d.line([(gx - 8, gy), (gx + 8, gy)], fill=(255, 250, 220, 255), width=2)
        d.line([(gx, gy - 8), (gx, gy + 8)], fill=(255, 250, 220, 255), width=2)
    return img


# ================================================================== the tackle shop
SHOP = plate(os.path.join(SRCD, "04_Props", "tackle_shop.png"), 461, 480)
X_S = 110
FLOOR = 468


def centrepin(r=13):
    """Centrepin, face on: a wide, narrow-drum spool on a backplate - big ventilation ports round
    the spool face, a bright rim, line on the arbour, centre pin, two handle knobs on the spool,
    and the reel foot (here on the LEFT, where it clamps to the rod)."""
    s = 2 * r + 4
    img = Image.new("RGBA", (s + 6, s))
    d = ImageDraw.Draw(img)
    c, cy = r + 8, r + 2
    d.rectangle([0, cy - 5, 2, cy + 5], fill=(170, 176, 182, 255))        # reel foot on the rod
    d.rectangle([3, cy - 2, 7, cy + 2], fill=(110, 114, 122, 255))        # stem to the backplate
    d.ellipse([c - r, cy - r, c + r, cy + r], fill=(46, 50, 56, 255), outline=(16, 18, 22, 255))
    d.ellipse([c - r + 1, cy - r + 1, c + r - 1, cy + r - 1], outline=(190, 196, 202, 255))      # rim
    d.ellipse([c - r + 3, cy - r + 3, c + r - 3, cy + r - 3], fill=(124, 130, 138, 255))         # spool face
    for k in range(6):                                                    # big ports
        a = k * np.pi / 3 + 0.3
        px, py = c + np.cos(a) * (r - 7), cy + np.sin(a) * (r - 7)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(18, 18, 22, 255))
    d.ellipse([c - 3, cy - 3, c + 3, cy + 3], fill=(212, 176, 60, 255), outline=(120, 96, 30, 255))   # centre pin
    for a in (-0.9, -0.9 + np.pi):                                        # two handles
        hx, hy = c + np.cos(a) * (r - 3), cy + np.sin(a) * (r - 3)
        d.rectangle([hx - 1, hy - 2, hx + 1, hy + 2], fill=(236, 230, 216, 255), outline=(60, 56, 50, 255))
    return img


REEL = centrepin()


def float_rod(img, hx, hy, ang, reel_below=True):
    """A long float rod (runs out of frame), cork handle through the hand, centrepin hanging off
    the seat just above the hand, a price tag still on the reel."""
    d = ImageDraw.Draw(img)
    a = np.radians(ang)
    ux, uy = np.sin(a), -np.cos(a)
    butt = (hx - ux * 26, hy - uy * 26)
    tip = (hx + ux * 520, hy + uy * 520)
    d.line([butt, (hx + ux * 18, hy + uy * 18)], fill=(204, 160, 104, 255), width=4)   # cork
    d.line([(hx + ux * 18, hy + uy * 18), (hx + ux * 230, hy + uy * 230)], fill=(30, 32, 40, 255), width=3)
    d.line([(hx + ux * 18 + 1, hy + uy * 18), (hx + ux * 230 + 1, hy + uy * 230)], fill=(120, 128, 150, 255), width=1)
    d.line([(hx + ux * 230, hy + uy * 230), tip], fill=(30, 32, 40, 255), width=2)
    for k in range(1, 10):                                                # guides
        q = 30 + k * 34
        d.point((hx + ux * q + 1, hy + uy * q), fill=(206, 210, 214, 255))
    seat = (hx + ux * 22, hy + uy * 22)                                    # reel seat, just above the hand
    img.alpha_composite(REEL, (int(seat[0]), int(seat[1] - REEL.height / 2)))      # foot clamped on the rod
    tx, ty = int(seat[0] + 4), int(seat[1] + REEL.height / 2 + 6)          # price tag hanging off the reel
    d.line([(seat[0] + 10, seat[1] + REEL.height / 2 - 2), (tx + 6, ty)], fill=(230, 226, 214, 255))
    d.rectangle([tx, ty, tx + 17, ty + 8], fill=(244, 240, 226, 255), outline=(150, 140, 120, 255))
    d.text((tx + 2, ty), "-20%", font=font(7), fill=(196, 40, 40, 255))


def floor_shadow(img, x, w):
    ov = Image.new("RGBA", img.size)
    ImageDraw.Draw(ov).ellipse([x + 6, FLOOR - 4, x + w - 6, FLOOR + 4], fill=(10, 6, 4, 110))
    img.alpha_composite(ov)


def s6(t, p):
    T = CUT[4] + t
    img = SHOP.copy()
    # Cal: proud (fist up holding the rod) -> deadpan (rod at his side)
    proud = T < AT["saved"] - 0.35
    if proud:
        name = "cal_excited"
    else:
        name = talk("cal", "saved", T, "cal_idle")
        if name != "cal_idle":
            name = "cal_idle" if int((T - AT["saved"]) * 7) % 2 else name   # mostly still: deadpan
    cs = sprite(name)
    cx = 92 + X_S
    x, y = int(cx - cs.width / 2), FLOOR - cs.height - bob(T, period=2.4, amp=1)
    floor_shadow(img, x, cs.width)
    img.alpha_composite(cs, (x, y))
    hx, hy = hand(name if name in ("cal_excited", "cal_idle") else "cal_idle")
    float_rod(img, x + hx, y + hy, 12 if proud else 8)
    # Brody: faces Cal, talks on his line
    bname = talk("brody", "broke", T, "brody_react" if T < AT["broke"] else "brody_idle")
    bs, pad = brody_frame(bname)
    bs = bs.transpose(Image.FLIP_LEFT_RIGHT)
    w0 = sprite(bname).width
    off = bs.width - pad - w0
    bx = int(196 + X_S - w0 / 2) - off
    by = FLOOR - bs.height - bob(T + 1.1, period=2.6, amp=1)
    floor_shadow(img, bx + off, w0)
    img.alpha_composite(bs, (bx, by))
    img = img.crop((X_S, 0, X_S + CW, CH))
    if speaking("broke", T) or (AT["broke"] < T < AT["broke"] + 2.0):
        subtitle(img, "I thought you", 64, 15)
        subtitle(img, "were broke?", 86, 15)
    elif T >= AT["saved"] - 0.05:
        subtitle(img, "I saved 20%.", 74, 17)
    return img


def s7(t, p):
    return Image.new("RGBA", (CW, CH), (0, 0, 0, 255))


def official_logo(width):
    rgb = Image.open(LOGO).convert("RGB")
    a = np.asarray(rgb).astype(np.float32)
    bg = np.array(rgb.getpixel((8, 8)), np.float32)
    al = np.clip((np.sqrt(((a - bg) ** 2).sum(-1)) - 14) / 26, 0, 1)    # official artwork, background keyed only
    lg = Image.fromarray(np.dstack([a, al * 255]).astype(np.uint8))
    lg = lg.crop(lg.getbbox())
    return lg.resize((width, int(lg.height * width / lg.width)), Image.LANCZOS)


CREDIT_LOGO = official_logo(560)


def s8(t, p):
    img = Image.new("RGBA", (CW, CH), (0, 0, 0, 255))
    full = finish(img)
    y = (CH * UP - CREDIT_LOGO.height) // 2 - 60
    full.paste(CREDIT_LOGO, ((CW * UP - CREDIT_LOGO.width) // 2, y), CREDIT_LOGO)
    d = ImageDraw.Draw(full)
    f = font(15 * UP)
    w = d.textlength("@fishwaygear", font=f)
    d.text(((CW * UP - w) / 2, y + CREDIT_LOGO.height + 40), "@fishwaygear", font=f, fill=GOLD)
    return full


SHOTS = [Shot(CUT[1] - CUT[0], s2, "s2"), Shot(CUT[2] - CUT[1], s3, "s3"),
         Shot(CUT[3] - CUT[2], s4, "s4"), Shot(CUT[4] - CUT[3], s5, "s5"), Shot(CUT[5] - CUT[4], s6, "s6"),
         Shot(CREDIT - CUT[5], s7, "s7"), Shot(DUR - CREDIT, s8, "s8")]

# ================================================================== audio
N = int(SR * DUR)
tt = np.arange(N) / SR


def put(buf, x, at):
    i = int(at * SR); j = min(len(buf), i + len(x))
    if 0 <= i < len(buf):
        buf[i:j] += x[: j - i]


def tone(f, d, vol, decay=8.0, kind="sine"):
    x = np.arange(int(d * SR)) / SR
    w = np.sin(2 * np.pi * f * x) if kind == "sine" else np.sign(np.sin(2 * np.pi * f * x)) * 0.6
    return (w * np.exp(-x * decay) * np.minimum(1, x / 0.003) * vol).astype(np.float32)


def phone_buzz(d=0.32):
    x = np.arange(int(d * SR)) / SR
    w = (np.sign(np.sin(2 * np.pi * 150 * x)) * 0.5 + np.sin(2 * np.pi * 300 * x) * 0.3) * (0.6 + 0.4 * np.sin(2 * np.pi * 22 * x))
    return (w * 0.10 * np.minimum(1, x / 0.01) * np.minimum(1, (d - x) / 0.02)).astype(np.float32)


def ding(notes, gap=0.11, vol=0.16):
    out = np.zeros(int(SR * (gap * len(notes) + 0.9)), np.float32)
    for i, m in enumerate(notes):
        put(out, tone(note(m), 0.9, vol, 5), i * gap)
        put(out, tone(note(m) * 2, 0.5, vol * 0.25, 9), i * gap)
    return out


def bwam(vol=0.5, root=38):
    """Dramatic hit: low boom + a brassy stab (detuned saws) + noise crack."""
    d = 0.9
    x = np.arange(int(d * SR)) / SR
    boom = np.sin(2 * np.pi * (55 * np.exp(-x * 3) + 30) * x) * np.exp(-x * 4)
    stab = sum(((2 * ((note(m) * (1 + det) * x) % 1) - 1) for m in (root, root + 7, root + 12, root + 15) for det in (-0.004, 0.004)))
    stab = stab / 8 * np.exp(-x * 3.2)
    crack = np.random.default_rng(1).standard_normal(len(x)) * np.exp(-x * 40) * 0.5
    return ((boom * 0.9 + stab * 0.6 + crack) * vol * np.minimum(1, x / 0.004)).astype(np.float32)


def whoosh(d=0.3, vol=0.12):
    x = np.arange(int(d * SR)) / SR
    n = np.random.default_rng(3).standard_normal(len(x))
    n = np.convolve(n, np.ones(12) / 12, "same")
    return (n * np.sin(np.pi * x / d) ** 2 * vol).astype(np.float32)


def shing():
    out = np.zeros(int(SR * 0.7), np.float32)
    for m, d, v, k in [(88, 0.7, 0.10, 4), (95, 0.6, 0.07, 5), (100, 0.5, 0.05, 6)]:
        put(out, tone(note(m), d, v, k), 0)
    return out


def fanfare():
    """Tiny 'triumphant purchase' jingle: square-wave major arpeggio + held chord, 16-bit style."""
    out = np.zeros(int(SR * 1.3), np.float32)
    for i, m in enumerate([72, 76, 79, 84]):
        put(out, tone(note(m), 0.16, 0.09, 6, "square"), i * 0.085)
    for m in (72, 76, 79, 84):
        put(out, tone(note(m), 0.9, 0.05, 2.6, "square"), 0.36)
    return out


def ambience():
    rng = np.random.default_rng(5)
    room = np.convolve(rng.standard_normal(N), np.ones(160) / 160, "same").astype(np.float32) * 0.05
    shop = np.convolve(rng.standard_normal(N), np.ones(90) / 90, "same").astype(np.float32) * 0.035
    a = np.where(tt < CUT[4], room, shop).astype(np.float32)
    a[tt >= CUT[5]] = 0                                                  # the cut to black is silent
    return a


def sfx():
    s = np.zeros(N, np.float32)
    put(s, phone_buzz(), 0.30); put(s, ding([76, 72]), 0.32)             # bank: a flat, sinking two-note
    put(s, phone_buzz(), 5.28); put(s, ding([79, 84, 88], 0.09, 0.18), 5.30)   # sale: bright, rising
    put(s, whoosh(), 6.95); put(s, bwam(0.45, 38), 7.00)
    put(s, bwam(0.5, 39), 7.30); put(s, bwam(0.6, 41), 7.60)
    put(s, shing(), 8.00)
    put(s, fanfare(), CUT[4] + 0.02)
    s[tt >= CUT[5]] = 0
    put(s, ding([72, 79], 0.08, 0.08), CREDIT + 0.02)                    # soft chime under the credit
    return s


def dialogue():
    v = np.zeros(N, np.float32)
    for k, at in AT.items():
        put(v, V[k] / np.abs(V[k]).max() * 0.85, at)
    return v


def music():
    """Light comic bed under the workshop half (pizzicato-ish plucks, low); stops dead at the
    zoom, so the stings land."""
    m = np.zeros(N, np.float32)
    seq = [60, 64, 67, 64, 62, 65, 69, 65]
    for i in range(int(CUT[3] / 0.25)):
        put(m, tone(note(seq[i % 8] - 12), 0.2, 0.05, 14), i * 0.25)
        put(m, tone(note(seq[i % 8]), 0.18, 0.025, 16), i * 0.25)
    m[tt >= CUT[3]] = 0
    return m


def write_wav(path, x):
    x = np.asarray(x, np.float32)
    x = x / max(1e-6, np.abs(x).max()) * 0.85
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def mux(video, wav, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.89:level=disabled",
                    "-shortest", "-movflags", "+faststart", out], check=True)


if __name__ == "__main__":
    vo, amb, fx, mus = dialogue(), ambience(), sfx(), music()
    base = os.path.join(OUT, "_video.mp4")
    render(SHOTS, base, amb)
    full = vo + amb + fx + mus
    nomusic = vo + amb + fx
    for name, track in [("FINAL", full), ("NO_MUSIC", nomusic)]:
        wav = os.path.join(OUT, name + ".wav")
        write_wav(wav, track)
        mux(base, wav, os.path.join(OUT, f"FISHWAY_FINANCIAL_PRIORITIES_{name}.mp4"))
        os.remove(wav)
    os.remove(base)
    finish(s4(1.0, 0)).save(os.path.join(OUT, "FISHWAY_FINANCIAL_PRIORITIES_COVER.jpg"), quality=94)
    print("done", DUR)
