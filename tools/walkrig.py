"""walkrig - articulated rear-view walk / wade cycles for FISHWAY characters (Cal, Brody). v2

Each frame is rebuilt from body parts cut out of the rear-view sprite (tools/backview.py,
derived from Master Sprite Sheet V2). Only whole pixel rows or columns are moved, repeated or
dropped, so the art and its pixel density stay intact.

  feet       follow a real 3D path from the shared camera projection: the planted foot stays
             fixed on the ground while the body passes over it, and the swinging foot lifts and
             moves ahead, so there is no foot sliding. Seen from behind, the foot that is further
             away sits higher on screen, so the legs scissor.
  knees      each leg has a thigh and a shin. The knee bend on the swing goes into the shin (it
             shortens and kicks in a pixel), and the thigh follows the hip.
  hips       the pelvis tilts: the standing-leg hip rises and the swing hip drops a pixel
  shoulders  counter-rotate against the hips (opposite tilt), arms swing opposite the legs
  elbows     upper arm and forearm move separately; the forearm carries most of the swing
  weight     the body bobs (lowest at heel-strike) and shifts over the standing leg
  clothing   the hem trails the body's sideways shift by a beat
  pack       Brody's backpack rides on a lagging spring (it lands after him) and the rods and
             net above it sway further

Styles: Cal is light and loose (quicker cadence, springy, more arm swing). Brody is heavy (longer,
slower stride, harder heel-strike, wider side-to-side weight shift, stiffer shoulders, pack bounce).

    rig = WalkRig("cal", **CAL_WALK)
    img, anchor, feet, hands, info = rig.frame(phase, proj)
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


# part layout in the rear-view sprites (sprite pixel coords at scale 1)
LAYOUT = {
    "cal": dict(hip=110, legs=[(10, 36), (36, 64)], arms=[(0, 19), (55, 72)], shoulder=70, elbow=90, hand_bottom=113,
                hand_rows=(96, 113), pack=None, gear=None, hem=(88, 100), keep_x=(8, 66)),
    "brody": dict(hip=114, legs=[(18, 57), (57, 96)], arms=[(0, 22), (86, 97)], shoulder=70, elbow=96, hand_bottom=124,
                  hand_rows=(98, 124), pack=(28, 54, 86, 116), gear=[(16, 0, 30, 64), (30, 0, 40, 22)], hem=(104, 114),
                  keep_x=(14, 96)),
}

CAL_WALK = dict(step=0.40, stride_t=0.85, lift=3, bob=1.0, sway=1.0, hip_tilt=1, shoulder_tilt=1, arm=0.55, heavy=0.0)
BRODY_WALK = dict(step=0.47, stride_t=1.00, lift=2, bob=1.6, sway=2.0, hip_tilt=1, shoulder_tilt=0, arm=0.32, heavy=1.0)
CAL_WADE = dict(step=0.30, stride_t=1.20, lift=6, bob=1.0, sway=1.0, hip_tilt=1, shoulder_tilt=1, arm=0.25, heavy=0.4)


@lru_cache(None)
def base(who, scale=1.0):
    im = cal_back() if who == "cal" else brody_back()
    if scale != 1.0:
        im = im.resize((int(round(im.width * scale)), int(round(im.height * scale))), Image.NEAREST)
    a = np.array(im)
    for y in range(a.shape[0] - 1, a.shape[0] - 6, -1):          # the master sheet's ground line under the boots
        if (a[y, :, 3] > 0).sum() > a.shape[1] * 0.7 and a[y, :, :3].max() < 40:
            a[y] = 0
    return a


def _remap_rows(block, new_h):
    h = block.shape[0]
    if new_h <= 0 or h == 0:
        return block[:0]
    idx = np.clip((np.arange(new_h) * h / new_h).astype(int), 0, h - 1)
    return block[idx]


def _paste(out, block, y0, x0):
    """Composite a part (rows/cols may run off the canvas)."""
    H, W = out.shape[:2]
    h, w = block.shape[:2]
    ys, ye = max(0, y0), min(H, y0 + h)
    xs, xe = max(0, x0), min(W, x0 + w)
    if ys >= ye or xs >= xe:
        return
    b = block[ys - y0:ye - y0, xs - x0:xe - x0]
    k = b[..., 3] > 0
    out[ys:ye, xs:xe][k] = b[k]


class WalkRig:
    def __init__(self, who, scale=1.0, step=0.40, stride_t=0.9, lift=3, bob=1.0, sway=1.0, hip_tilt=1,
                 shoulder_tilt=1, arm=0.45, heavy=0.0):
        self.who, self.s = who, scale
        L0 = LAYOUT[who]
        sc = lambda v: int(round(v * scale))
        self.L = dict(hip=sc(L0["hip"]), legs=[(sc(a), sc(b)) for a, b in L0["legs"]],
                      arms=[(sc(a), sc(b)) for a, b in L0["arms"]], shoulder=sc(L0["shoulder"]), elbow=sc(L0["elbow"]),
                      hand_bottom=sc(L0["hand_bottom"]), hand_rows=(sc(L0["hand_rows"][0]), sc(L0["hand_rows"][1])),
                      pack=tuple(sc(v) for v in L0["pack"]) if L0["pack"] else None,
                      gear=[tuple(sc(v) for v in g) for g in L0["gear"]] if L0["gear"] else None,
                      hem=(sc(L0["hem"][0]), sc(L0["hem"][1])), keep_x=(sc(L0["keep_x"][0]), sc(L0["keep_x"][1])))
        self.a = base(who, scale).copy()
        self.step, self.stride_t, self.lift = step, stride_t, lift
        self.bob_a, self.sway_a, self.hip_tilt, self.sh_tilt, self.arm_a, self.heavy = bob, sway, hip_tilt, shoulder_tilt, arm, heavy
        L = self.L
        H, W = self.a.shape[:2]
        self.H, self.W = H, W
        kx0, kx1 = L["keep_x"]
        fb = max(np.nonzero(self.a[:, :, 3].max(1))[0])
        self.a[fb - 4:, :kx0] = 0
        self.a[fb - 4:, kx1:] = 0
        import cv2
        al = (self.a[..., 3] > 0).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(al, connectivity=4)
        for k in range(1, n):
            if st[k, cv2.CC_STAT_AREA] < 12 * scale * scale:
                self.a[lab == k] = 0
        self.foot_bottom = max(np.nonzero(self.a[:, :, 3].max(1))[0])
        self.knee = L["hip"] + int(0.46 * (self.foot_bottom - L["hip"]))
        yy, xx = np.mgrid[0:H, 0:W]
        alpha = self.a[..., 3] > 0
        hand = (yy >= L["hand_rows"][0]) & (yy < L["hand_rows"][1]) & ((xx < L["arms"][0][1]) | (xx >= L["arms"][1][0]))
        m = {}
        for i, (x0, x1) in enumerate(L["legs"]):
            m[f"leg{i}"] = alpha & (yy >= L["hip"]) & (xx >= x0) & (xx < x1) & ~hand
        for i, (x0, x1) in enumerate(L["arms"]):
            m[f"arm{i}"] = alpha & (yy >= L["shoulder"]) & (yy < L["hand_bottom"]) & (xx >= x0) & (xx < x1)
        used = np.zeros_like(alpha)
        for v in m.values():
            used |= v
        m["torso"] = alpha & ~used
        if L["gear"]:
            g = np.zeros_like(alpha)
            for x0, y0, x1, y1 in L["gear"]:
                g |= (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
            m["gear"] = m["torso"] & g
            m["torso"] &= ~g
        if L["pack"]:
            x0, y0, x1, y1 = L["pack"]
            m["pack"] = m["torso"] & (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
            m["torso"] &= ~m["pack"]
        self.m = m

    # ---------------------------------------------------------------- gait
    def foot_dz(self, phase, side):
        u = (phase + 0.5 * side) % 1.0
        s = self.step / 2
        if u < 0.5:
            return s - (u / 0.5) * 2 * s, 0.0, True
        v = (u - 0.5) / 0.5
        e = v * v * (3 - 2 * v)
        return -s + e * 2 * s, np.sin(np.pi * v) ** 0.8, False

    def _bob(self, phase):
        c = np.cos(2 * np.pi * 2 * phase)                  # +1 at heel-strike
        if self.heavy:                                     # heavy: quick hard drop, slow rise
            c = np.sign(c) * abs(c) ** (1 - 0.5 * self.heavy)
        return self.bob_a * c

    def contacts(self, t, phase0=0.0):
        """Heel-strike times (for footstep sounds / splashes) up to time t."""
        out = []
        for side in (0, 1):
            k = 0
            while True:
                tc = (k + (-(phase0 + 0.5 * side)) % 1.0) * self.stride_t
                if tc > t:
                    break
                out.append((tc, side))
                k += 1
        return sorted(out)

    def frame(self, phase, proj, arm_angle=None, lean=0):
        L, a, m = self.L, self.a, self.m
        pad_t, pad_b, pad_x = 10, 40, 6
        out = np.zeros((self.H + pad_t + pad_b, self.W + 2 * pad_x, 4), np.uint8)
        g0 = proj.ground_y()
        bob = int(round(self._bob(phase)))
        sway = int(round(self.sway_a * np.sin(2 * np.pi * phase)))
        sway_lag = int(round(self.sway_a * np.sin(2 * np.pi * (phase - 0.12))))
        stance_left = self.foot_dz(phase, 0)[2]
        tilt = self.hip_tilt * (1 if stance_left else -1)          # +: left hip up
        sh_tilt = -self.sh_tilt * (1 if stance_left else -1)

        def part(mask, rows=None):
            b = np.where(mask[..., None], a, 0)
            return b if rows is None else b[rows[0]:rows[1]]

        # ---- legs (thigh + shin), further foot first
        legs = []
        for i, (x0, x1) in enumerate(L["legs"]):
            dz, lift, stance = self.foot_dz(phase, i)
            fy = proj.ground_y(dz) - g0 - lift * self.lift
            legs.append((fy, i, lift, stance))
        feet = []
        for fy, i, lift, stance in sorted(legs):
            x0, x1 = L["legs"][i]
            hip_up = 0 if stance else 1                                   # the swing-side hip drops a pixel
            thigh = part(m[f"leg{i}"], (L["hip"], self.knee))[:, x0:x1]
            shin = part(m[f"leg{i}"], (self.knee, self.foot_bottom + 1))[:, x0:x1]
            total = (fy - bob) - hip_up
            bend = lift * self.lift * 0.6                               # knee bend: the shin takes it
            th = _remap_rows(thigh, max(3, int(round(thigh.shape[0] + 0.4 * (total + bend)))))
            sh = _remap_rows(shin, max(3, int(round(shin.shape[0] + 0.6 * (total + bend) - bend))))
            y0 = L["hip"] + pad_t + bob + hip_up - 1                          # 1-row overlap under the torso
            xs = x0 + pad_x + sway // 2
            kick = (1 if i == 0 else -1) if lift > 0.35 else 0             # shin tucks in under the knee
            _paste(out, th, y0, xs)
            _paste(out, sh, y0 + th.shape[0], xs + kick)
            feet.append((xs + (x1 - x0) / 2, y0 + th.shape[0] + sh.shape[0], lift, stance, i))
        # ---- torso: hips and shoulders tilt in opposite directions at the outer quarters
        tor = part(m["torso"])
        if "pack" in m:                                                  # jacket behind the pack (seen when it lifts)
            jk = np.array([150, 100, 6, 255], np.uint8)
            tor[m["pack"]] = jk
        y0h, y1h = L["hem"]                                              # hem trails the weight shift
        if sway_lag != sway:
            band = tor[y0h:y1h].copy()
            tor[y0h:y1h] = np.roll(band, int(np.sign(sway_lag - sway)), axis=1)
        cw = tor.shape[1]
        q0, q1 = cw // 4, cw - cw // 4
        lower = slice(L["hip"] - int(18 * self.s), L["hip"] + 2)
        upper = slice(L["shoulder"] - int(16 * self.s), L["shoulder"] + int(8 * self.s))
        t2 = tor.copy()
        for rows, tl in ((lower, tilt), (upper, sh_tilt)):
            if tl:
                for cols, d in ((slice(0, q0), -tl), (slice(q1, cw), tl)):
                    t2[rows, cols] = np.roll(tor[rows, cols], d, axis=0)
        _paste(out, t2, pad_t + bob, pad_x + sway)
        if "pack" in m:                                                  # pack + gear on a lagging spring
            pk = int(round(1.6 * self.bob_a * np.cos(2 * np.pi * 2 * (phase - 0.11))))
            _paste(out, part(m["pack"]), pad_t + pk, pad_x + sway_lag)
            gl = int(round(2 * self.sway_a * np.sin(2 * np.pi * (phase - 0.2))))
            _paste(out, part(m["gear"]), pad_t + pk, pad_x + sway_lag + gl)
        # ---- arms: upper arm + forearm, opposite to the legs
        hands = []
        for i, (x0, x1) in enumerate(L["arms"]):
            if i == 1 and arm_angle is not None:                          # casting arm drawn by the caller
                y0 = L["shoulder"] + pad_t + bob - lean
                xs = x0 + pad_x + sway
                for yy_ in range(y0, min(out.shape[0], L["hand_bottom"] + pad_t + bob + 2)):   # hoodie side fills the gap
                    src_x = xs - 1
                    while src_x > xs - 8 and out[yy_, src_x, 3] == 0:
                        src_x -= 1
                    if out[yy_, src_x, 3]:
                        edge = min(out.shape[1], xs + 2 + int(3 * self.s))
                        out[yy_, xs - 1:edge] = out[yy_, src_x]
                        out[yy_, edge - 1, :3] = (16, 14, 18)
                hands.append(("pivot", xs + 2, y0 + int(4 * self.s)))
                continue
            dz, _, _ = self.foot_dz(phase, 1 - i)
            hz = dz * self.arm_a * 2
            hy = proj.height_y(0.85, hz) - proj.height_y(0.85)
            upper_a = part(m[f"arm{i}"], (L["shoulder"], L["elbow"]))[:, x0:x1]
            fore = part(m[f"arm{i}"], (L["elbow"], L["hand_bottom"]))[:, x0:x1]
            sh_off = (sh_tilt if i == 0 else -sh_tilt)
            ua = _remap_rows(upper_a, max(3, int(round(upper_a.shape[0] + 0.3 * hy))))
            fa = _remap_rows(fore, max(3, int(round(fore.shape[0] + 0.7 * hy))))
            inward = int(np.sign(hz)) * (1 if i == 0 else -1) if abs(hz) > 0.05 else 0
            y0 = L["shoulder"] + pad_t + bob - sh_off
            xs = x0 + pad_x + sway
            _paste(out, ua, y0, xs)
            _paste(out, fa, y0 + ua.shape[0], xs + inward)
            hands.append((xs + inward + (x1 - x0) / 2, y0 + ua.shape[0] + fa.shape[0] - int(6 * self.s)))
        import cv2                                                       # drop any stray 1-3 px islands
        al = (out[..., 3] > 0).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(al, connectivity=8)
        for k in range(1, n):
            if st[k, cv2.CC_STAT_AREA] < 10:
                out[lab == k] = 0
        anchor = (pad_x + self.W / 2, pad_t + self.foot_bottom + 1)
        return Image.fromarray(out), anchor, feet, hands, dict(bob=bob, sway=sway)
