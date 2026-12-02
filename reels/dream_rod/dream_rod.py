"""FISHWAY - 'I finally got my dream rod bro' (12 s loop, 1080x1920, 30 fps).

A dark-mode iMessage thread between Cal and Brody, seen on Cal's phone:
  0.0  Cal's photo of his new centerpin setup + "I finally got my dream rod bro 🙏"
  1.5  Brody: "Brooo how does it feel?"
  2.5  Cal sends an 8 s voice message
  3.0-11.0  it plays (waveform drawn from the real audio, timer counting up)
  11.0-12.0  the thread eases back to its first state, so the reel loops cleanly

Run:  python3 dream_rod.py            -> renders FINAL (with music) and NO_MUSIC + cover + stems
      python3 dream_rod.py --preview  -> fast half-res check
Everything you might want to change (copy, timings, colours, sizes) is in the CONFIG block.
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import audio as AU

HERE = os.path.dirname(os.path.abspath(__file__))

# ================================================================== CONFIG
W, H, FPS, DUR = 1080, 1920, 30, 12.0
PHOTO = os.path.join(HERE, "assets", "rod_photo.jpg")
CAL_TEXT = "I finally got my dream rod bro \U0001F64F"
BRODY_TEXT = "Brooo how does it feel?"
CONTACT = "Brody"
T_BRODY, T_VOICE, T_PLAY, NOTE_LEN = 1.5, 2.5, 3.0, 8.0
T_RESET = 11.0
BLUE = (10, 132, 255)
GREY = (38, 38, 41)
BG = (0, 0, 0)
FONT = "/usr/share/fonts/opentype/inter/Inter-Regular.otf"
FONT_M = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
FONT_SB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
S = 2                                   # supersampling for smooth bubble edges

# layout (px)
MARGIN_R, MARGIN_L = 40, 40
MAX_BUBBLE = 760
TEXT_PX = 46
INPUT_TOP, KB_TOP = 868, 1000
STACK_BOTTOM = INPUT_TOP - 18
HEADER_H = 300


def f(path, size):
    return ImageFont.truetype(path, size)


F_TEXT, F_SMALL, F_NAME = f(FONT, TEXT_PX), f(FONT_M, 30), f(FONT, 34)
F_TIME, F_KEY, F_KEYS = f(FONT_SB, 46), f(FONT, 62), f(FONT, 40)
F_AV = f(FONT_M, 58)
F_EMOJI = ImageFont.truetype(EMOJI, 109)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ================================================================== drawing helpers
def _bez(p0, p1, p2, n=24):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in np.linspace(0, 1, n)]


def bubble_mask(w, h, side, tail=True, r=46):
    """iMessage bubble: a rounded rectangle with the small curled tail at the bottom outer corner."""
    im = Image.new("L", ((w + 30) * S, (h + 4) * S), 0)
    d = ImageDraw.Draw(im)
    ox = 0 if side == "right" else 30
    d.rounded_rectangle([ox * S, 0, (ox + w) * S, h * S], r * S, fill=255)
    if tail:
        if side == "right":
            x0 = ox + w
            pts = _bez((x0 - 34, h - 30), (x0 - 18, h + 1), (x0 + 13, h + 1)) + \
                _bez((x0 + 13, h + 1), (x0 - 4, h - 6), (x0 - 2, h - 44))
        else:
            x0 = ox
            pts = _bez((x0 + 34, h - 30), (x0 + 18, h + 1), (x0 - 13, h + 1)) + \
                _bez((x0 - 13, h + 1), (x0 + 4, h - 6), (x0 + 2, h - 44))
        d.polygon([(x * S, y * S) for x, y in pts], fill=255)
    return im.resize((w + 30, h + 4), Image.LANCZOS)


def emoji(ch, px):
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), ch, font=F_EMOJI, embedded_color=True)
    im = im.crop(im.getbbox())
    k = px / im.height
    return im.resize((max(1, int(im.width * k)), px), Image.LANCZOS)


def text_bubble(text, side):
    """Render a text bubble as an RGBA tile (bubble + text)."""
    em = [c for c in text if ord(c) > 0x2000]
    plain = "".join(c for c in text if ord(c) <= 0x2000).rstrip()
    tw = F_TEXT.getlength(plain + (" " if em else ""))
    e_img = emoji(em[0], 48) if em else None
    tw += e_img.width if e_img else 0
    pad_x, pad_y = 34, 22
    w, h = int(tw + 2 * pad_x), TEXT_PX + 2 * pad_y + 6
    col = BLUE if side == "right" else GREY
    m = bubble_mask(w, h, side)
    tile = Image.new("RGBA", m.size, col + (0,))
    tile.putalpha(m)
    d = ImageDraw.Draw(tile)
    ox = 0 if side == "right" else 30
    d.text((ox + pad_x, pad_y - 4), plain, font=F_TEXT, fill=(255, 255, 255))
    if e_img:
        x = ox + pad_x + int(F_TEXT.getlength(plain + " "))
        tile.alpha_composite(e_img, (x, pad_y + 2))
    return tile


def photo_bubble(path, w=700):
    im = Image.open(path).convert("RGB")
    h = int(w * 9 / 16)
    # centre-crop to 16:9
    sw, sh = im.size
    if sw / sh > 16 / 9:
        nw = int(sh * 16 / 9)
        im = im.crop(((sw - nw) // 2, 0, (sw - nw) // 2 + nw, sh))
    else:
        nh = int(sw * 9 / 16)
        im = im.crop((0, (sh - nh) // 2, sw, (sh - nh) // 2 + nh))
    im = im.resize((w, h), Image.LANCZOS)
    m = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * S, h * S], 44 * S, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    tile = im.convert("RGBA")
    tile.putalpha(m)
    return tile


def bars_from_audio(note, n=27):
    """Waveform bars from the actual voice-note audio (RMS per slice, iOS-style range)."""
    seg = np.array_split(note, n)
    rms = np.array([np.sqrt(np.mean(s ** 2)) for s in seg])
    rms = rms / (rms.max() + 1e-9)
    return 0.18 + 0.82 * rms ** 0.8


def voice_bubble(bars, progress, playing, elapsed):
    w, h = 600, 128
    m = bubble_mask(w, h, "right")
    tile = Image.new("RGBA", m.size, BLUE + (0,))
    tile.putalpha(m)
    d = ImageDraw.Draw(tile, "RGBA")
    cx, cy = 62, h // 2
    if playing:                                   # pause icon
        d.rounded_rectangle([cx - 15, cy - 22, cx - 4, cy + 22], 3, fill=(255, 255, 255))
        d.rounded_rectangle([cx + 4, cy - 22, cx + 15, cy + 22], 3, fill=(255, 255, 255))
    else:                                         # play icon
        d.polygon([(cx - 13, cy - 24), (cx - 13, cy + 24), (cx + 23, cy)], fill=(255, 255, 255))
    x0, bw, gap = 112, 7, 5
    for i, b in enumerate(bars):
        bh = int(10 + b * 62)
        x = x0 + i * (bw + gap)
        on = (i + 0.5) / len(bars) <= progress
        col = (255, 255, 255) if on else (128, 188, 255)          # unplayed: pale blue, as on iOS
        d.rounded_rectangle([x, cy - bh // 2, x + bw, cy + bh // 2], 3, fill=col)
    s = int(elapsed + 1e-6)
    label = f"0:{s:02d}"
    d.text((w - 34 - F_SMALL.getlength("0:08") - 6, cy - 20), label, font=f(FONT_M, 36), fill=(255, 255, 255))
    return tile


# ================================================================== static layers
def keyboard():
    im = Image.new("RGB", (W, H - KB_TOP), (28, 28, 30))
    d = ImageDraw.Draw(im)
    # predictive bar
    for i, wd in enumerate(["I", "The", "I’m"]):
        cx = 180 + i * 360
        d.text((cx - F_KEYS.getlength(wd) / 2, 38), wd, font=f(FONT, 44), fill=(235, 235, 240))
    for x in (360, 720):
        d.line([(x, 34), (x, 92)], fill=(70, 70, 74), width=2)
    key, key2, txt = (88, 88, 92), (58, 58, 62), (255, 255, 255)

    def k(x, y, w, h, c, label="", font=F_KEY):
        d.rounded_rectangle([x, y + 3, x + w, y + h + 3], 14, fill=(12, 12, 13))
        d.rounded_rectangle([x, y, x + w, y + h], 14, fill=c)
        if label:
            tw = font.getlength(label)
            d.text((x + (w - tw) / 2, y + h / 2 - font.size * 0.62), label, font=font, fill=txt)

    kw, kh, g = 94, 118, 13
    y = 128
    for i, c in enumerate("QWERTYUIOP"):
        k(7 + i * (kw + g), y, kw, kh, key, c)
    y += kh + 30
    for i, c in enumerate("ASDFGHJKL"):
        k(60 + i * (kw + g), y, kw, kh, key, c)
    y += kh + 30
    k(7, y, 130, kh, key2)                                     # shift
    d.polygon([(72, y + 32), (42, y + 66), (60, y + 66), (60, y + 88), (84, y + 88), (84, y + 66), (102, y + 66)],
              outline=txt, width=4)
    for i, c in enumerate("ZXCVBNM"):
        k(167 + i * (kw + g), y, kw, kh, key, c)
    k(943, y, 130, kh, key2)                                   # backspace
    d.polygon([(978, y + 59), (1000, y + 36), (1046, y + 36), (1046, y + 82), (1000, y + 82)], outline=txt, width=4)
    d.line([(1012, y + 48), (1032, y + 70)], fill=txt, width=4)
    d.line([(1032, y + 48), (1012, y + 70)], fill=txt, width=4)
    y += kh + 30
    k(7, y, 140, kh, key2, "123", F_KEYS)
    k(160, y, 120, kh, key2)
    # emoji key: an outline smiley, as on the iOS keyboard
    d.ellipse([194, y + 31, 246, y + 83], outline=txt, width=4)
    d.arc([206, y + 45, 234, y + 73], 20, 160, fill=txt, width=4)
    d.ellipse([209, y + 47, 215, y + 53], fill=txt)
    d.ellipse([225, y + 47, 231, y + 53], fill=txt)
    k(293, y, 530, kh, key, "space", F_KEYS)
    k(836, y, 237, kh, key2, "return", F_KEYS)
    y += kh + 50
    d.ellipse([70, y, 128, y + 58], outline=(200, 200, 205), width=4)        # globe
    d.ellipse([88, y, 110, y + 58], outline=(200, 200, 205), width=3)
    d.line([(70, y + 29), (128, y + 29)], fill=(200, 200, 205), width=3)
    d.rounded_rectangle([970, y - 2, 994, y + 38], 12, outline=(200, 200, 205), width=4)   # mic
    d.arc([958, y + 14, 1006, y + 52], 0, 180, fill=(200, 200, 205), width=4)
    d.line([(982, y + 52), (982, y + 64)], fill=(200, 200, 205), width=4)
    d.rounded_rectangle([W / 2 - 140, H - KB_TOP - 30, W / 2 + 140, H - KB_TOP - 20], 5, fill=(230, 230, 235))
    return im


def input_bar():
    im = Image.new("RGBA", (W, KB_TOP - INPUT_TOP), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    d.ellipse([34, 26, 120, 112], fill=(44, 44, 47))
    d.line([(77, 48), (77, 90)], fill=(170, 170, 176), width=5)
    d.line([(56, 69), (98, 69)], fill=(170, 170, 176), width=5)
    d.rounded_rectangle([140, 22, 1046, 116], 47, outline=(60, 60, 64), width=3)
    d.text((176, 46), "iMessage", font=F_TEXT, fill=(110, 110, 116))
    d.rounded_rectangle([996, 46, 1012, 78], 8, outline=(130, 130, 136), width=3)
    d.arc([986, 58, 1022, 90], 0, 180, fill=(130, 130, 136), width=3)
    d.line([(1004, 90), (1004, 98)], fill=(130, 130, 136), width=3)
    return im


def avatar():
    im = Image.new("RGBA", (124, 124), (0, 0, 0, 0))
    g = Image.new("RGB", (124, 124))
    gd = ImageDraw.Draw(g)
    for y in range(124):
        c = int(160 - y * 0.55)
        gd.line([(0, y), (124, y)], fill=(c, c, c + 4))
    m = Image.new("L", (124 * S, 124 * S), 0)
    ImageDraw.Draw(m).ellipse([0, 0, 124 * S, 124 * S], fill=255)
    g.putalpha(m.resize((124, 124), Image.LANCZOS))
    d = ImageDraw.Draw(g)
    d.text((62 - F_AV.getlength("B") / 2, 26), "B", font=F_AV, fill=(255, 255, 255))
    return g


KB = keyboard()
INPUT = input_bar()
AVATAR = avatar()


def header(frame):
    """Translucent iOS nav bar over the scrolled thread: blur what's behind, darken it."""
    region = frame.crop((0, 0, W, HEADER_H)).filter(ImageFilter.GaussianBlur(28))
    dark = Image.blend(region, Image.new("RGB", region.size, (22, 22, 24)), 0.78)
    frame.paste(dark, (0, 0))
    d = ImageDraw.Draw(frame)
    d.line([(0, HEADER_H), (W, HEADER_H)], fill=(44, 44, 48), width=2)
    d.text((96, 50), "8:52", font=F_TIME, fill=(255, 255, 255))
    # signal, wifi, battery
    for i in range(4):
        d.rounded_rectangle([830 + i * 16, 82 - i * 9, 840 + i * 16, 96], 2, fill=(255, 255, 255))
    for r, w in ((30, 5), (19, 5), (8, 0)):
        if w:
            d.arc([918 - r, 92 - r, 918 + r, 92 + r], 225, 315, fill=(255, 255, 255), width=w)
        else:
            d.pieslice([918 - 8, 92 - 8, 918 + 8, 92 + 8], 225, 315, fill=(255, 255, 255))
    d.rounded_rectangle([962, 72, 1018, 98], 8, outline=(160, 160, 165), width=3)
    d.rounded_rectangle([966, 76, 1004, 94], 5, fill=(255, 255, 255))
    d.rounded_rectangle([1021, 80, 1025, 90], 2, fill=(160, 160, 165))
    # back chevron + avatar + name
    d.line([(64, 196), (40, 220), (64, 244)], fill=BLUE, width=7, joint="curve")
    frame.paste(AVATAR, (W // 2 - 62, 130), AVATAR)
    name = CONTACT + " ›"
    d.text((W // 2 - F_NAME.getlength(name) / 2, 258), name, font=F_NAME, fill=(255, 255, 255))
    return frame


# ================================================================== the thread
class Item:
    def __init__(self, tile, side, t_in, gap_before, kind="text"):
        self.tile, self.side, self.t_in, self.gap, self.kind = tile, side, t_in, gap_before, kind


def build_items(bars):
    return [
        Item(photo_bubble(PHOTO), "right", 0.0, 0, "photo"),
        Item(text_bubble(CAL_TEXT, "right"), "right", 0.0, 8),
        Item(text_bubble(BRODY_TEXT, "left"), "left", T_BRODY, 26),
        Item(None, "right", T_VOICE, 26, "voice"),
    ]


def frame_at(t, items, bars):
    # loop: from T_RESET the two replies leave and the thread settles back to its opening state
    back = ease((t - T_RESET) / 0.6)
    vis = []
    for it in items:
        k = ease((t - it.t_in) / 0.28) if it.t_in > 0 else 1.0
        if it.t_in > 0 and back > 0:
            k = min(k, 1 - back)
        if k <= 0:
            continue
        vis.append((it, k))
    # status label sits under the newest outgoing message
    last_out = [it for it, k in vis if it.side == "right" and k > 0.5]
    status_under = last_out[-1] if last_out else None
    # stack from the bottom up (newest at the bottom), scaled by how far each has appeared
    y = STACK_BOTTOM
    placed = []
    for it, k in reversed(vis):
        if it.kind == "voice":
            playing = T_PLAY <= t < T_PLAY + NOTE_LEN
            el = np.clip(t - T_PLAY, 0, NOTE_LEN) if t >= T_PLAY else 0.0
            prog = el / NOTE_LEN if playing else (1.0 if t >= T_PLAY + NOTE_LEN else 0.0)
            label = el if (playing or t >= T_PLAY + NOTE_LEN) else NOTE_LEN
            if t >= T_PLAY + NOTE_LEN:
                prog, label = 0.0, NOTE_LEN            # iOS resets to the start once it finishes
            tile = voice_bubble(bars, prog, playing, label)
        else:
            tile = it.tile
        h = tile.height
        if it is status_under:
            y -= 40
            placed.append(("status", it, y + 4, k))
        y -= h * k
        placed.append(("tile", (it, tile), y, k))
        y -= it.gap * k
    img = Image.new("RGB", (W, H), BG)
    for kind, obj, yy, k in placed:
        if kind == "status":
            lab = "Delivered"
            img_d = ImageDraw.Draw(img)
            img_d.text((W - MARGIN_R - F_SMALL.getlength(lab) - 4, yy), lab, font=F_SMALL, fill=(142, 142, 147))
            continue
        it, tile = obj
        if it.kind == "photo":
            x = W - MARGIN_R - tile.width
        elif it.side == "right":
            x = W - MARGIN_R - (tile.width - 30)
        else:
            x = MARGIN_L - 30
        yo = int(yy + (1 - k) * 30)
        if k < 1:
            t2 = tile.copy()
            a = t2.getchannel("A").point(lambda v: int(v * k))
            t2.putalpha(a)
            img.paste(t2, (int(x), yo), t2)
        else:
            img.paste(tile, (int(x), yo), tile)
    img = header(img)
    img.paste(INPUT, (0, INPUT_TOP), INPUT)
    img.paste(KB, (0, KB_TOP))
    return img


# ================================================================== render
def write_wav(path, x):
    st = np.stack([x, x], 1) if x.ndim == 1 else x
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(AU.SR)
        w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())


def master(x, peak=0.6):
    x = x / (np.abs(x).max() + 1e-9) * peak
    return x


def render(out, track, items, bars, preview=False):
    wav = out + ".wav"
    write_wav(wav, track)
    sc = 0.5 if preview else 1.0
    size = f"{int(W * sc)}x{int(H * sc)}"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", size,
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                          out], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        t = i / FPS
        im = frame_at(t, items, bars)
        if preview:
            im = im.resize((int(W * sc), int(H * sc)))
        p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    os.remove(wav)


def main():
    preview = "--preview" in sys.argv
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "stems"), exist_ok=True)
    note_m, stems = AU.voice_note(True)
    note_c, _ = AU.voice_note(False)
    bars = bars_from_audio(note_c)                        # waveform = the real recording's level
    items = build_items(bars)
    for name, s in stems.items():
        write_wav(os.path.join(HERE, "stems", f"{name}.wav"), master(s, 0.7))
    write_wav(os.path.join(HERE, "stems", "voice_note_with_music.wav"), master(note_m))
    write_wav(os.path.join(HERE, "stems", "voice_note_no_music.wav"), master(note_c))
    full_m = master(AU.reel_mix(note_m))
    full_c = master(AU.reel_mix(note_c))
    sfx = "_preview" if preview else ""
    render(os.path.join(HERE, "out", f"FISHWAY_DREAM_ROD_FINAL{sfx}.mp4"), full_m, items, bars, preview)
    if not preview:
        render(os.path.join(HERE, "out", "FISHWAY_DREAM_ROD_NO_MUSIC.mp4"), full_c, items, bars)
        frame_at(6.2, items, bars).save(os.path.join(HERE, "out", "FISHWAY_DREAM_ROD_COVER.jpg"), quality=93)
    json.dump({"timings": {"brody": T_BRODY, "voice": T_VOICE, "play": T_PLAY, "len": NOTE_LEN, "reset": T_RESET},
               "copy": {"cal": CAL_TEXT, "brody": BRODY_TEXT}}, open(os.path.join(HERE, "out", "spec.json"), "w"),
              indent=2, ensure_ascii=False)
    print("done")


if __name__ == "__main__":
    main()
