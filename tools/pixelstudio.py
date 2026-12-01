"""FISHWAY pixel studio - shared pipeline for every animated reel.

Rules this module enforces (matching After Dark EP02/EP03):
  * ONE canvas: 270x480 'game pixels', upscaled exactly 4x (nearest) to 1080x1920.
    Scenes, sprites and text all live on that grid, so pixel density never mixes.
  * Characters are transparent sprites from library/characters/sprites (cut from the
    master sheet by tools/extract_sprites.py) - never redrawn, never non-integer scaled.
  * Punch-ins are integer camera zooms (2x) of the same canvas, like the releases.
  * Text is a pixel font (rendered without anti-aliasing) in RPG dialogue boxes that
    type on, with the speaker's portrait. Keep lines short.
  * A finishing pass adds a subtle ordered-dither texture and vignette.

Typical use (see reels/fw019_*.py):
    from pixelstudio import *
    shots = [Shot(3.0, draw_fn, cam=Cam(...)), ...]
    render(shots, "out.mp4", audio_fn)
"""
import os
import shutil
import subprocess
import wave
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "library")
SPRITES = os.path.join(LIB, "characters/sprites")
SHEET = os.path.join(LIB, "characters/MASTER_SPRITE_SHEET_V2_FINAL_poster.png")
LOGO = os.path.join(LIB, "brand/FISHWAY_logo_official.jpg")

CW, CH, UP = 270, 480, 4          # canvas size and upscale factor -> 1080x1920
FPS, SR = 30, 44100
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# palette (from the logo + After Dark grading)
CREAM = (243, 233, 210)
SALMON = (232, 144, 126)
INK = (8, 12, 18)
BOX = (12, 20, 28)
BORDER = (180, 190, 200)
GOLD = (251, 163, 37)


# ---------------------------------------------------------------- assets
@lru_cache(None)
def sprite(name):
    """Transparent sprite at native size (1 poster pixel = 1 canvas pixel)."""
    return Image.open(os.path.join(SPRITES, f"{name}.png")).convert("RGBA")


@lru_cache(None)
def portrait(name):
    """Framed face close-up for dialogue boxes, taken straight from the sheet (frame kept)."""
    boxes = {f"cal_{n}": (97 + i * 92, 610, 175 + i * 92, 688)
             for i, n in enumerate(["neutral", "talk", "surprised", "smirk", "laugh"])}
    boxes.update({f"brody_{n}": (97 + i * 92, 732, 175 + i * 92, 810)
                  for i, n in enumerate(["neutral", "talk", "excited", "surprised", "laugh"])})
    sheet = Image.open(SHEET).convert("RGB")
    return sheet.crop(boxes[name]).resize((52, 52), Image.NEAREST).convert("RGBA")


@lru_cache(None)
def font(size=8):
    return ImageFont.truetype(FONT_PATH, size)


def tint(img, rgb, amount):
    """Grade a sprite toward a light colour (e.g. dawn) without touching alpha."""
    a = np.asarray(img).astype(np.float32)
    a[..., :3] = a[..., :3] * (1 - amount) + np.array(rgb) * amount
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def shade(img, k):
    a = np.asarray(img).astype(np.float32)
    a[..., :3] *= k
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


# ---------------------------------------------------------------- drawing helpers
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def dithered_gradient(w, h, stops):
    """Vertical gradient with 4x4 ordered dithering between bands (classic 16-bit sky)."""
    ys = np.linspace(0, 1, h)[:, None]
    pos = np.array([p for p, _ in stops])
    cols = np.array([c for _, c in stops], dtype=np.float32)
    out = np.zeros((h, w, 3), np.float32)
    for ch in range(3):
        out[..., ch] = np.interp(ys, pos, cols[:, ch]).repeat(w, 1)
    levels = 10.0                                  # posterise, then dither the steps
    thr = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w][..., None]
    out = np.floor(out / levels + thr) * levels
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))


def put(canvas, img, x, y, anchor="bottom"):
    """Paste a sprite with its feet (bottom-centre) at x,y - so characters stand on ground."""
    if anchor == "bottom":
        x, y = int(x - img.width / 2), int(y - img.height)
    canvas.alpha_composite(img, (int(x), int(y)))


def shadow(canvas, x, y, w):
    d = ImageDraw.Draw(canvas, "RGBA")
    d.ellipse([x - w / 2, y - 2, x + w / 2, y + 2], fill=(0, 0, 0, 90))


def dialogue(canvas, who, text, t, cps=22, top=True, shake=0, portrait_name=None):
    """RPG dialogue box with portrait; text types on at cps characters/second."""
    shown = text[: max(0, int(t * cps))]
    d = ImageDraw.Draw(canvas, "RGBA")
    y0 = 14 if top else CH - 92
    dx = int(np.random.randint(-shake, shake + 1)) if shake else 0
    d.rectangle([8 + dx, y0, CW - 9 + dx, y0 + 70], fill=BOX + (230,), outline=BORDER)
    d.rectangle([10 + dx, y0 + 2, CW - 11 + dx, y0 + 68], outline=(70, 80, 90))
    if portrait_name:
        canvas.alpha_composite(portrait(portrait_name), (14 + dx, y0 + 9))
    tx = 74 + dx if portrait_name else 16 + dx
    d.text((tx, y0 + 8), who, font=font(8), fill=GOLD)
    # simple word wrap for ~22 chars per line
    lines, line = [], ""
    for word in shown.split(" "):
        if len(line) + len(word) + 1 > 22:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    lines.append(line)
    for i, ln in enumerate(lines[:3]):
        d.text((tx, y0 + 22 + i * 13), ln, font=font(10), fill=CREAM)
    return len(shown)


# ---------------------------------------------------------------- camera + finishing
@dataclass
class Cam:
    """Window into a world image. x,y = centre in world pixels; zoom = 1 or 2 (integer)."""
    x0: float
    y0: float
    x1: float = None
    y1: float = None
    zoom: int = 1

    def at(self, p):
        e = p * p * (3 - 2 * p)                    # smoothstep easing
        x1 = self.x0 if self.x1 is None else self.x1
        y1 = self.y0 if self.y1 is None else self.y1
        return self.x0 + (x1 - self.x0) * e, self.y0 + (y1 - self.y0) * e


def frame_from_world(world, cam, p, shake=0):
    cx, cy = cam.at(p)
    w, h = CW // cam.zoom, CH // cam.zoom
    if shake:
        cx += np.random.randint(-shake, shake + 1)
        cy += np.random.randint(-shake, shake + 1)
    left = int(np.clip(cx - w / 2, 0, world.width - w))
    top = int(np.clip(cy - h / 2, 0, world.height - h))
    view = world.crop((left, top, left + w, top + h))
    return view.resize((CW, CH), Image.NEAREST) if cam.zoom != 1 else view


@lru_cache(None)
def _vignette():
    yy, xx = np.mgrid[0:CH, 0:CW]
    r = np.sqrt(((xx - CW / 2) / (CW / 1.6)) ** 2 + ((yy - CH / 2) / (CH / 1.6)) ** 2)
    return (1 - np.clip(r - 0.55, 0, 1) * 0.9)[..., None]


def finish(canvas, grain=6):
    """Texture pass: vignette + light ordered-dither grain, then exact 4x upscale.
    A canvas that is already full size (e.g. the logo end card) is passed through untouched."""
    if canvas.size == (CW * UP, CH * UP):
        return canvas.convert("RGB")
    a = np.asarray(canvas.convert("RGB")).astype(np.float32) * _vignette()
    if grain:
        thr = np.tile(BAYER, (CH // 4 + 1, CW // 4 + 1))[:CH, :CW][..., None]
        a += (thr - 0.5) * grain
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return img.resize((CW * UP, CH * UP), Image.NEAREST)


# ---------------------------------------------------------------- rendering
@dataclass
class Shot:
    seconds: float
    draw: callable                                  # draw(t, p) -> RGBA canvas (CWxCH)
    name: str = ""


def render(shots, out_mp4, audio_samples, preview=False):
    """Render shots to MP4 (1080x1920, 30fps, H.264 + AAC).
    preview=True renders at canvas size, every 2nd frame, for a fast composition check."""
    tmp = out_mp4 + "_frames"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    n = 0
    step = 2 if preview else 1
    for shot in shots:
        total = int(round(shot.seconds * FPS))
        for k in range(0, total, step):
            canvas = shot.draw(k / FPS, k / max(1, total - 1))
            img = canvas.convert("RGB") if preview else finish(canvas)
            img.save(os.path.join(tmp, f"f{n:05d}.png"))
            n += 1
    fps = FPS // step
    wav = out_mp4 + ".wav"
    a = np.asarray(audio_samples, dtype=np.float32)
    a = a / max(1e-6, np.max(np.abs(a))) * 0.9
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/f%05d.png",
                    "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-r", str(fps),
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", out_mp4], check=True)
    shutil.rmtree(tmp)
    os.remove(wav)
    return n / fps


# ---------------------------------------------------------------- audio helpers
def silence(seconds):
    return np.zeros(int(SR * seconds), np.float32)


def place(track, clip, at):
    i = int(at * SR)
    j = min(len(track), i + len(clip))
    if i < len(track):
        track[i:j] += clip[: j - i]


def blip(freq, dur=0.035, vol=0.12, wave_="square"):
    t = np.arange(int(SR * dur)) / SR
    w = np.sign(np.sin(2 * np.pi * freq * t)) if wave_ == "square" else np.sin(2 * np.pi * freq * t)
    return (w * np.exp(-t * 40) * vol).astype(np.float32)


def typing(track, start, text, cps, freq, vol=0.12):
    """Dialogue blips, one per non-space character (each speaker gets a pitch)."""
    for i, ch in enumerate(text):
        if ch != " ":
            place(track, blip(freq * (1 + 0.04 * ((i * 7) % 3)), vol=vol), start + i / cps)


def river_bed(seconds, vol=0.25, seed=1):
    n = int(SR * seconds)
    x = np.random.default_rng(seed).standard_normal(n)
    x = np.convolve(x, np.ones(25) / 25, "same")
    return (x * vol * (0.8 + 0.2 * np.sin(np.arange(n) / SR * 0.6))).astype(np.float32)


def bird(at_freq=3400, dur=0.18, vol=0.12):
    t = np.arange(int(SR * dur)) / SR
    return (np.sin(2 * np.pi * (at_freq + 700 * np.sin(t * 70)) * t) * np.exp(-t * 14) * vol).astype(np.float32)


def splash(vol=0.5, seed=3):
    t = np.arange(int(SR * 0.35)) / SR
    n = np.random.default_rng(seed).standard_normal(len(t))
    n = np.convolve(n, np.ones(4) / 4, "same")
    return (n * np.exp(-t * 12) * vol).astype(np.float32)


def pluck(freq, dur=0.6, vol=0.12):
    t = np.arange(int(SR * dur)) / SR
    return ((np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)) * np.exp(-t * 4) * vol).astype(np.float32)


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


# ---------------------------------------------------------------- voices + lip/pose sync
def load_voice(path):
    """Decode an mp3/wav to float32 mono at SR using ffmpeg."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "f32le", "-ac", "1",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).copy()
    nz = np.where(np.abs(a) > 0.01)[0]                    # trim leading/trailing silence
    return a[max(0, nz[0] - 800): nz[-1] + 1600] if len(nz) else a


def speaking(voice, t, win=0.06, thresh=0.04):
    """True while the voice clip is audibly speaking at time t (seconds into the clip)."""
    i = int(t * SR)
    if t < 0 or i >= len(voice):
        return False
    seg = voice[i: i + int(win * SR)]
    return bool(len(seg)) and float(np.sqrt(np.mean(seg ** 2))) > thresh


def talk_pose(prefix, voice, t, rest):
    """Alternate the sheet's two talk poses on syllables; fall back to `rest` in pauses."""
    if speaking(voice, t):
        return f"{prefix}_talk_a" if int(t * 7) % 2 == 0 else f"{prefix}_talk_b"
    return rest


def subtitle(canvas, text, y=150, size=17):
    """Large pixel-font subtitle on a dark plate - readable on a phone with the sound off."""
    d = ImageDraw.Draw(canvas, "RGBA")
    f = font(size)
    while d.textlength(text, font=f) > CW - 24 and size > 11:
        size -= 1
        f = font(size)
    w = d.textlength(text, font=f)
    x = (CW - w) / 2
    d.rectangle([x - 6, y - 4, x + w + 6, y + size + 5], fill=(8, 12, 18, 190))
    d.text((x, y), text, font=f, fill=CREAM)
