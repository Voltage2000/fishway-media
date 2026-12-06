"""EP02 V3 drone-out test: sunset, rising up and back from Cal and Brody's seats over the Humber, turning to
reveal the river downstream to the Old Mill Bridge. Same world, look and grade as ep02_v3; local render only.

python3 reels/feels_ep02/drone_v3.py [--still t1,t2] [--worker i n] [--encode]
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ep02_v3 as V3
from ep02_v3 import O3, Hm, EV, P2, W, H, R, pace

LEN, FPS = 5.0, 30
FR = "/tmp/e2/dronefr"
OUT = os.path.join(V3.OUT, "drone_test")


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def drone_cam(t):
    """Starts where the sunset shot ends (behind the seats, looking west), climbs over the water and turns south."""
    u = ease(t / LEN)
    up = ease((t - 0.2) / (LEN - 0.2)) ** 1.15
    x = (V3.SX + 4.3) + (3.0 - (V3.SX + 4.3)) * u                     # out over the river
    z = 45.05 + 38.0 * u                                              # back upstream so the bridge stays in frame
    h = 2.25 + 31.0 * up                                              # ~33 m at the end
    yaw = R(-90) + (R(-168) - R(-90)) * ease((t - 0.4) / (LEN - 0.6))  # west -> looking downstream (south)
    hor = int(516 - 250 * up)                                         # horizon climbs: the view tips toward the water
    return O3.Cam(x, z, h, yaw, f=340, hor=hor)


def frame(t):
    cam = drone_cam(t)
    s07 = V3.s07
    # reuse the sunset seats (props + seated characters) from the sunset shot at its final pose
    acts = []
    def seats(im):
        V3._seats_at(im, cam, 5.8 + t)
    img = V3.WORLD.render(cam, 95.8 + t, "sunset", actors=[((V3.SX, (V3.SCZ + V3.SBZ) / 2), seats)])
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    img = Hm.V.to_img(a * np.array([1.0, 0.9, 0.82]) + np.array([18, 4, 0])).convert("RGBA")
    img = V3.grade(img, sat=0.9, shadow=(30, 24, 22), light=(255, 196, 140), amt=0.14, levels=40)
    return img.convert("RGB")


if __name__ == "__main__":
    os.makedirs(FR, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    if "--still" in sys.argv:
        for T in [float(v) for v in sys.argv[sys.argv.index("--still") + 1].split(",")]:
            P2.finish(frame(T)).save(f"/tmp/e2/drone_{T:04.2f}.png")
        sys.exit()
    if "--worker" in sys.argv:
        i, n = int(sys.argv[sys.argv.index("--worker") + 1]), int(sys.argv[sys.argv.index("--worker") + 2])
        for k in range(i, int(LEN * FPS), n):
            fn = os.path.join(FR, f"f{k:04d}.png")
            if not os.path.exists(fn):
                P2.finish(frame(k / FPS)).save(fn + ".tmp.png"); os.replace(fn + ".tmp.png", fn)
        sys.exit()
    if "--encode" in sys.argv:
        out = os.path.join(OUT, "FISHWAY_EP02_V3_DRONE_OUT_TEST.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FR, "f%04d.png"),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], check=True)
        print(out)
