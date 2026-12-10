"""
A small cut-out rig for the Cal / Brody sprites taken from the reference artwork.

The sprite is split, without changing a single pixel's colour, into three layers:
  * head  (cap, hair, face, beard)  - pivots at the neck
  * arm   (rod forearm + hand)      - pivots at the elbow; the rod is drawn from the hand
  * body  (everything else: torso, legs, backpack, hip pack, net) - the feet never move

Where a moving part used to cover the body, the body is filled from the neighbouring body pixels
(only a thin seam: the parts move 1-2 px, so the fill is only ever seen as a sliver at the joint).

Motion, all small and on separate slow cycles so it never looks like a loop:
  breathing      chest lifts ~1 px; head and arm ride on it
  weight shift   upper body sways ~1 px sideways, tapering to 0 at the feet
  head           slow look-around (rotation + 1 px turn), independent of the breathing
  arm            small elbow adjustments plus an occasional rod lift
"""
import math

import cv2
import numpy as np


def poly(shape, pts):
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    return m.astype(bool)


def rot_about(px, py, ang_deg, dx=0.0, dy=0.0):
    """2x3 affine: rotate by ang (degrees, + = counter-clockwise on screen) about (px, py), then shift."""
    a = math.radians(ang_deg)
    c, s = math.cos(a), math.sin(a)
    # screen y points down, so a counter-clockwise turn is (x, y) -> (c x + s y, -s x + c y)
    return np.float32([[c, s, px - c * px - s * py + dx],
                       [-s, c, py + s * px - c * py + dy]])


class Rig:
    def __init__(self, rgba, feet, hand, head_poly, arm_poly, neck, elbow, phase=0.0,
                 breath_period=3.7, look_period=6.3, arm_period=4.4, lift_at=2.0, lift_period=9.0):
        """rgba: float32 straight-alpha sprite (0..255); all points in sprite px."""
        h, w = rgba.shape[:2]
        self.h, self.w = h, w
        alpha = rgba[..., 3] > 0
        self.feet, self.hand, self.neck, self.elbow = feet, hand, neck, elbow
        self.ph = phase
        self.breath_period, self.look_period, self.arm_period = breath_period, look_period, arm_period
        self.lift_at, self.lift_period = lift_at, lift_period

        head = poly((h, w), head_poly) & alpha
        arm = poly((h, w), arm_poly) & alpha & ~head
        moving = head | arm
        # seam: moving-part pixels that touch the body; the body keeps those, filled from the body side
        touch = cv2.dilate((alpha & ~moving).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
        seam = moving & touch
        rgb8 = np.clip(rgba[..., :3], 0, 255).astype(np.uint8)
        fill_mask = moving.astype(np.uint8)
        filled = cv2.inpaint(rgb8, fill_mask, 4, cv2.INPAINT_TELEA).astype(np.float32)
        body = rgba.copy()
        body[..., :3] = np.where(moving[..., None], filled, rgba[..., :3])
        body[..., 3] = np.where(moving & ~seam, 0, rgba[..., 3])

        def premul(a, m=None):
            out = a.copy()
            if m is not None:
                out[..., 3] = np.where(m, out[..., 3], 0)
            out[..., :3] *= out[..., 3:4] / 255.0
            return out

        self.body = premul(body)
        self.head = premul(rgba, head)
        self.arm = premul(rgba, arm)
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(np.float32)
        fy = feet[1]
        self.waist = fy * 0.58
        self.up = np.clip((self.waist - self.yy) / (self.waist * 0.6), 0, 1)       # 0 at waist, 1 at chest
        self.legs = np.clip((fy - self.yy) / (fy * 0.9), 0, 1)                      # 0 at the feet

    # ------------------------------------------------------------------ motion curves
    def motion(self, t):
        ph = self.ph
        br = 0.9 * (0.5 + 0.5 * math.sin(2 * math.pi * t / self.breath_period + ph))          # px, chest lift
        ws = 0.9 * math.sin(2 * math.pi * t / 7.3 + ph)                                       # px, weight shift
        # head: a slow look toward the water and back, plus a smaller faster settle
        look = math.sin(2 * math.pi * t / self.look_period + ph * 1.7)
        head_ang = 1.4 * look + 0.35 * math.sin(2 * math.pi * t / 2.3 + ph)
        head_dx = 0.8 * look
        # arm: small elbow adjustments and an occasional rod lift (a raised wrist that eases back)
        lift = max(0.0, math.sin(2 * math.pi * (t - self.lift_at) / self.lift_period)) ** 6
        arm_ang = 1.1 * math.sin(2 * math.pi * t / self.arm_period + ph) + 2.2 * lift
        rod_ang = arm_ang + 0.6 * math.sin(2 * math.pi * t / 1.9 + ph) + 1.5 * lift            # wrist adds a little
        return br, ws, head_ang, head_dx, arm_ang, rod_ang

    def ride(self, y):
        """How much breathing / weight shift a point at sprite row y carries."""
        up = float(np.clip((self.waist - y) / (self.waist * 0.6), 0, 1))
        legs = float(np.clip((self.feet[1] - y) / (self.feet[1] * 0.9), 0, 1))
        return up, legs

    def pose(self, t):
        """Premultiplied RGBA of the posed character, the hand point and the rod angle (degrees)."""
        br, ws, head_ang, head_dx, arm_ang, rod_ang = self.motion(t)
        size = (self.w, self.h)
        out = cv2.remap(self.body, self.xx - ws * self.legs, self.yy + br * self.up, cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        # arm: rotate about the elbow, then ride the torso
        eu, el = self.ride(self.elbow[1])
        Ma = rot_about(self.elbow[0], self.elbow[1], arm_ang, ws * el, -br * eu)
        arm = cv2.warpAffine(self.arm, Ma, size, flags=cv2.INTER_LINEAR, borderValue=0)
        # head: rotate about the neck, turn slightly, ride the torso
        nu, nl = self.ride(self.neck[1])
        Mh = rot_about(self.neck[0], self.neck[1], head_ang, ws * nl + head_dx, -br * nu)
        head = cv2.warpAffine(self.head, Mh, size, flags=cv2.INTER_LINEAR, borderValue=0)
        for layer in (arm, head):
            a = layer[..., 3:4] / 255.0
            out = out * (1 - a) + layer
        hx, hy = self.hand
        hand = (Ma[0, 0] * hx + Ma[0, 1] * hy + Ma[0, 2], Ma[1, 0] * hx + Ma[1, 1] * hy + Ma[1, 2])
        return out, hand, rod_ang, ws, br
