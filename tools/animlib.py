"""FISHWAY animation library - new frames built FROM the master sprites, never redrawn.

What it makes (saved to library/characters/anim/<character>_<action>_<n>.png):
  walk_0..3  4-frame walk cycle. The upper body is pixel-identical to the idle pose;
             only the leg pixels move (left/right leg lift + stride + 1 px body bob),
             the standard way pixel artists animate a front 3/4 walk.
  talk       talk_a / talk_b poses from the sheet, used alternately on voice syllables.

validate() checks every generated frame against its source:
  * no new colours (each pixel's colour already exists in the source sprite),
  * upper body unchanged (0 differing pixels above the hip line),
  * silhouette size within 3 px of the source.
Run:  python3 tools/animlib.py      (writes frames + library/characters/anim/_walk_check.png)
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "library/characters/sprites")
OUT = os.path.join(ROOT, "library/characters/anim")
HIP = {"cal": 0.64, "brody": 0.66}         # fraction of sprite height where the legs start


def load(name):
    return Image.open(os.path.join(SPR, f"{name}.png")).convert("RGBA")


def split_legs(img, hip_frac):
    a = np.array(img)
    h, w = a.shape[:2]
    hip = int(h * hip_frac)
    body = a.copy()
    body[hip:] = 0
    legs = np.zeros_like(a)
    legs[hip:] = a[hip:]
    cols = np.where(legs[..., 3].any(0))[0]
    mid = int((cols.min() + cols.max()) / 2) if len(cols) else w // 2
    left, right = legs.copy(), legs.copy()
    left[:, mid:] = 0
    right[:, :mid] = 0
    return body, left, right, hip


def shifted(layer, dx, dy):
    out = np.zeros_like(layer)
    h, w = layer.shape[:2]
    ys, xs = slice(max(0, dy), h + min(0, dy)), slice(max(0, dx), w + min(0, dx))
    ys2, xs2 = slice(max(0, -dy), h + min(0, -dy)), slice(max(0, -dx), w + min(0, -dx))
    out[ys, xs] = layer[ys2, xs2]
    return out


def over(base, top):
    m = top[..., 3] > 0
    base[m] = top[m]
    return base


def walk_frames(character):
    """4 frames: L-contact, L-pass(lift), R-contact, R-pass(lift). Canvas padded 3 px."""
    src = load(f"{character}_idle")
    pad = 3
    a = np.array(src)
    a = np.pad(a, ((pad, pad), (pad, pad), (0, 0)))
    body, left, right, hip = split_legs(Image.fromarray(a), (HIP[character] * src.height + pad) / a.shape[0])
    #          (left dx, left dy, right dx, right dy, body dy)
    poses = [(-1, 0, 1, 0, 1), (0, -2, 0, 0, 0), (1, 0, -1, 0, 1), (0, 0, 0, -2, 0)]
    frames = []
    legs_orig = over(left.copy(), right)
    for ldx, ldy, rdx, rdy, bdy in poses:
        f = np.zeros_like(a)
        if ldy == 0 and rdy == 0:                 # stride frames: backfill the gap between legs
            f = over(f, legs_orig)
        f = over(f, shifted(right, rdx, rdy))     # back leg first
        f = over(f, shifted(left, ldx, ldy))
        f = over(f, shifted(body, 0, bdy))
        frames.append(Image.fromarray(f))
    return frames, src, hip


def validate(frame, src, hip, pad=3):
    f = np.array(frame)
    s = np.pad(np.array(src), ((pad, pad), (pad, pad), (0, 0)))
    src_cols = {tuple(c) for c in s[s[..., 3] > 0][:, :3]}
    new = [tuple(c) for c in f[f[..., 3] > 0][:, :3] if tuple(c) not in src_cols]
    # upper body may sit 0 or 1 px lower (bob); accept the best match
    diffs = []
    for bob in (0, 1):
        up = shifted(s, 0, bob)[: hip - 2]
        diffs.append(int((np.abs(up.astype(int) - f[: hip - 2].astype(int)).sum(-1) > 0).sum()))
    bb_f, bb_s = Image.fromarray(f).getbbox(), Image.fromarray(s).getbbox()
    size_ok = all(abs((bb_f[i + 2] - bb_f[i]) - (bb_s[i + 2] - bb_s[i])) <= 3 for i in (0, 1))
    return {"new_colours": len(new), "upper_body_diff_px": min(diffs), "size_ok": size_ok}


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = []
    for ch in ("cal", "brody"):
        frames, src, hip = walk_frames(ch)
        for i, fr in enumerate(frames):
            fr.save(os.path.join(OUT, f"{ch}_walk_{i}.png"))
            print(ch, "walk", i, validate(fr, src, hip))
        sheet.append(frames)
    w = max(f.width for row in sheet for f in row)
    h = max(f.height for row in sheet for f in row)
    cs = Image.new("RGBA", (w * 4 * 3, h * 2 * 3), (235, 200, 140, 255))
    for r, row in enumerate(sheet):
        for c, f in enumerate(row):
            cs.alpha_composite(f.resize((f.width * 3, f.height * 3), Image.NEAREST), (c * w * 3, r * h * 3))
    cs.save(os.path.join(OUT, "_walk_check.png"))


if __name__ == "__main__":
    main()
