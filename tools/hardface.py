"""Harder interrogation faces derived from the expression busts (tools/expressions.py).

cal_hard(state): Cal's bust with the brows pulled down and angled in, a crease between them,
shadowed eye whites under the cap brim, the far side of the face in shadow and (when not
talking) the mouth corners turned down. Only pixels inside the face change: the cap, hair,
outline and hoodie of the master design stay exactly as drawn.
"""
import numpy as np
from PIL import Image
from expressions import bust

BROW = (24, 16, 14)


def _brow(a, x0, x1, y_outer, y_inner, inner_left):
    """Fill the brow from its original top (row 36) down to a line sloping toward the nose."""
    for x in range(x0, x1 + 1):
        k = (x1 - x) / (x1 - x0) if inner_left else (x - x0) / (x1 - x0)   # 1 at the inner end
        yb = int(round(y_outer + (y_inner - y_outer) * k))
        for y in range(36, yb + 1):
            if a[y, x, 3] > 0:
                a[y, x, :3] = BROW


def cal_hard(state="serious"):
    a = np.array(bust("cal", state)).astype(np.float32)
    al = a[..., 3] > 0
    skin = al & (a[..., 0] > 150) & (a[..., 0] - a[..., 2] > 45)
    rows = np.zeros(al.shape, bool); rows[37:48, 34:66] = True          # the eyes only (not the cap badge)
    white = al & rows & (a[..., :3].min(-1) > 196)
    skin_c = a[50, 44, :3].copy()
    mouth_c = a[58, 48, :3].copy()
    a[white, :3] = (184, 176, 168)                                   # eye whites in the brim's shadow
    # brows: lowered and angled down toward the nose (left eye x36-46, right eye x56-64)
    _brow(a, 36, 46, 37, 40, inner_left=False)
    _brow(a, 56, 64, 37, 40, inner_left=True)
    for y in range(38, 42):                                          # the brow knot casts a shadow on the nose
        for x in range(47, 56):
            if skin[y, x]:
                a[y, x, :3] *= 0.8
    if state != "talk":                                              # mouth corners turned down
        for x in (46, 54):
            a[58, x, :3] = skin_c
        for x in (45, 46, 54, 55):
            a[59, x, :3] = mouth_c * 0.85
    # light: cap-brim shadow over the eyes, the far (right) side of the face falling off
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    face = skin | white
    f = np.ones(a.shape[:2], np.float32)
    f *= np.where(yy <= 39, 0.66, np.clip(0.66 + (yy - 39) * 0.045, 0, 1))
    f *= 1 - 0.24 * np.clip((xx - 53) / 12, 0, 1)
    a[face, :3] *= f[face, None]
    for x in list(range(37, 45)) + list(range(57, 64)):               # tired lines under the eyes
        if skin[46, x]:
            a[46, x, :3] *= 0.86
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))
