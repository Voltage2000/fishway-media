"""walkrig - articulated rear-view walk cycles for FISHWAY characters (Cal, Brody).

Instead of sliding a still sprite, each frame is rebuilt from body parts cut out of the
rear-view sprite (tools/backview.py, derived from Master Sprite Sheet V2):

  torso+head  shifted by the walk's bob (lowest at heel-strike) and a 1 px weight shift
              toward the standing leg
  legs        each leg is re-stretched row by row between the hip (fixed to the torso) and its
              foot, whose screen position comes from a real 3D foot path: the planted foot
              stays fixed on the ground while the body travels, the swinging foot lifts and
              moves ahead. Seen from behind, the foot that is further away sits higher on
              screen, so the legs visibly scissor
  arms        swing opposite to the legs (hand further away = higher, slightly inward)
  extras      Brody's backpack lags the bob by a frame and bounces; rods sway with it

Every pixel comes from the character art, re-sampled only by dropping or repeating whole rows,
so pixel density is unchanged. Foot placement comes from the same projection as the ground, so
feet don't slide.

    rig = WalkRig("cal")
    img, feet = rig.frame(phase, proj)   # phase 0..1 over one stride (two steps)
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image

from backview import cal_back, brody_back


@dataclass
class Proj:
    """Camera projection used for both the ground and the feet (pinhole, no pitch)."""
    f: float = 313.0          # focal length in canvas px
    h: float = 2.4            # camera height (m)
    z: float = 3.7            # character distance from camera (m)

    def ground_y(self, dz=0.0):
        return self.f * self.h / (self.z + dz)

    def height_y(self, height, dz=0.0):
        return self.f * (self.h - height) / (self.z + dz)


# part layout in the rear-view sprites (sprite pixel coords)
LAYOUT = {
    "cal": dict(hip=110, legs=[(10, 36), (36, 64)], arms=[(0, 19), (55, 72)], shoulder=70, hand_bottom=113,
                hand_rows=(96, 113), pack=None, keep_x=(8, 66)),
    "brody": dict(hip=114, legs=[(18, 57), (57, 96)], arms=[(0, 22), (86, 97)], shoulder=70, hand_bottom=124,
                  hand_rows=(98, 124), pack=(28, 54, 86, 116), keep_x=(14, 96)),
}


@lru_cache(None)
def base(who):
    im = cal_back() if who == "cal" else brody_back()
    a = np.array(im)
    # drop the master sheet's ground line under the boots (a full-width black row)
    for y in range(a.shape[0] - 1, a.shape[0] - 4, -1):
        if (a[y, :, 3] > 0).sum() > a.shape[1] * 0.7 and a[y, :, :3].max() < 40:
            a[y] = 0
    return a


def _remap_rows(block, new_h):
    """Stretch/squash a part to new_h rows by repeating/dropping rows (nearest, no blending)."""
    h = block.shape[0]
    if new_h <= 0:
        return block[:0]
    idx = np.clip((np.arange(new_h) * h / new_h).astype(int), 0, h - 1)
    return block[idx]


class WalkRig:
    def __init__(self, who, step=0.40, lift=3, cadence=1.0, stance_x=(-0.12, 0.12)):
        self.who, self.L = who, LAYOUT[who]
        self.a = base(who)
        self.step, self.lift, self.cadence = step, lift, cadence
        H, W = self.a.shape[:2]
        self.H, self.W = H, W
        L = self.L
        self.foot_bottom = max(np.nonzero(self.a[:, :, 3].max(1))[0])
        kx0, kx1 = self.L["keep_x"]                                   # stray ground-line specks beside the boots
        self.a[self.foot_bottom - 3:, :kx0] = 0
        self.a[self.foot_bottom - 3:, kx1:] = 0
        import cv2                                                       # and any tiny islands left near the feet
        al = (self.a[..., 3] > 0).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(al, connectivity=4)
        for k in range(1, n):
            if st[k, cv2.CC_STAT_AREA] < 12:
                self.a[lab == k] = 0
        self.foot_bottom = max(np.nonzero(self.a[:, :, 3].max(1))[0])
        self.masks = {}
        yy, xx = np.mgrid[0:H, 0:W]
        alpha = self.a[..., 3] > 0
        hand = (yy >= L["hand_rows"][0]) & (yy < L["hand_rows"][1]) & ((xx < L["arms"][0][1]) | (xx >= L["arms"][1][0]))
        for i, (x0, x1) in enumerate(L["legs"]):
            self.masks[f"leg{i}"] = alpha & (yy >= L["hip"]) & (xx >= x0) & (xx < x1) & ~hand
        for i, (x0, x1) in enumerate(L["arms"]):
            self.masks[f"arm{i}"] = alpha & (yy >= L["shoulder"]) & (yy < L["hand_bottom"]) & (xx >= x0) & (xx < x1)
        used = np.zeros_like(alpha)
        for m in self.masks.values():
            used |= m
        self.masks["torso"] = alpha & ~used
        if L["pack"]:
            x0, y0, x1, y1 = L["pack"]
            pk = self.masks["torso"] & (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
            self.masks["pack"] = pk
            self.masks["torso"] = self.masks["torso"] & ~pk

    # ---------------------------------------------------------------- gait
    def foot_dz(self, phase, side):
        """World z offset of a foot from the hip (m): stance moves it back linearly, swing
        brings it forward with ease-in-out. side 0 = left, 1 = right (half a stride apart)."""
        u = (phase + 0.5 * side) % 1.0
        s = self.step / 2
        if u < 0.5:                                  # stance: planted, the body passes over it
            return s - (u / 0.5) * 2 * s, 0.0
        v = (u - 0.5) / 0.5                          # swing
        e = v * v * (3 - 2 * v)
        return -s + e * 2 * s, np.sin(np.pi * v)

    def frame(self, phase, proj, light=None):
        """Returns (RGBA image, anchor) - anchor = (x, y) in the image of the ground point under the hips."""
        L, a = self.L, self.a
        pad_top, pad_bot = 8, 30
        out = np.zeros((self.H + pad_top + pad_bot, self.W + 4, 4), np.uint8)
        g0 = proj.ground_y()
        bob = int(round(1.0 * np.cos(2 * np.pi * 2 * phase)))          # down at heel-strike (twice a stride)
        sway = int(round(1.0 * np.sin(2 * np.pi * phase)))              # weight over the standing leg

        def put(mask, dx, dy, src=a):
            ys, xs = np.nonzero(mask)
            out[ys + pad_top + dy, xs + 2 + dx] = src[ys, xs]

        feet = []
        legs = []
        for i, (x0, x1) in enumerate(L["legs"]):
            dz, lift = self.foot_dz(phase, i)
            fy = proj.ground_y(dz) - g0                                  # screen offset of this foot
            fy -= lift * self.lift
            legs.append((fy, i, dz, lift))
        for fy, i, dz, lift in sorted(legs):                            # the further foot (higher) first
            x0, x1 = L["legs"][i]
            m = self.masks[f"leg{i}"]
            block = np.where(m[..., None], a, 0)[L["hip"]:self.foot_bottom + 1, x0:x1]
            new_h = int(round(block.shape[0] + fy - bob))
            nb = _remap_rows(block, max(6, new_h))
            y0 = L["hip"] + pad_top + bob
            region = out[y0:y0 + nb.shape[0], x0 + 2 + sway // 2:x1 + 2 + sway // 2]
            nbv = nb[: region.shape[0], : region.shape[1]]
            keep = nbv[..., 3] > 0
            region[keep] = nbv[keep]
            feet.append((x0 + (x1 - x0) / 2 + 2, y0 + nb.shape[0], lift))
        if "pack" in self.masks:                                       # the pack lags the bob by a beat
            lag = int(round(1.0 * np.cos(2 * np.pi * 2 * (phase - 0.08))))
            put(self.masks["pack"], sway, lag)
        put(self.masks["torso"], sway, bob)
        if "pack" in self.masks:
            lag = int(round(1.0 * np.cos(2 * np.pi * 2 * (phase - 0.08))))
            ys, xs = np.nonzero(self.masks["pack"])
            keep = a[ys, xs, 3] > 0
            out[ys[keep] + pad_top + lag, xs[keep] + 2 + sway] = a[ys[keep], xs[keep]]
        hands = []
        for i, (x0, x1) in enumerate(L["arms"]):
            other = 1 - i                                                # arm swings with the opposite leg
            dz, _ = self.foot_dz(phase, other)
            hz = dz * 0.45
            hy = proj.height_y(0.85, hz) - proj.height_y(0.85)
            m = self.masks[f"arm{i}"]
            block = np.where(m[..., None], a, 0)[L["shoulder"]:L["hand_bottom"], x0:x1]
            nb = _remap_rows(block, max(6, int(round(block.shape[0] + hy))))
            inward = 0
            y0 = L["shoulder"] + pad_top + bob
            xs0 = x0 + 2 + sway + inward
            region = out[y0:y0 + nb.shape[0], max(0, xs0):xs0 + (x1 - x0)]
            nbv = nb[: region.shape[0], max(0, -xs0): max(0, -xs0) + region.shape[1]]
            keep = nbv[..., 3] > 0
            region[keep] = nbv[keep]
            hands.append((xs0 + (x1 - x0) / 2, y0 + nb.shape[0] - 6))
        anchor = (2 + self.W / 2, L["hip"] + pad_top + (self.foot_bottom - L["hip"]) + 1)
        return Image.fromarray(out), anchor, feet, hands, bob, sway
