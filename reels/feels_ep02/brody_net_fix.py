"""EP02 scene-level completion of Brody's landing net on front poses whose source canvas clips it.

brody_idle.png and brody_agree.png cut the round net flat at the left canvas edge; brody_think.png shows the same
net whole. For EP02 only, we widen the canvas and slot the think pose's net in BEHIND the clipped pose (it only
fills transparent pixels), aligned by silhouette matching. The canonical sprite files are never modified.
"""
import os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.path.join(ROOT, "library", "characters", "sprites")
PAD = 12                                        # extra columns added on EACH side, so a centred pose keeps its body in place
ALIGN = {"brody_idle": (10, 3), "brody_agree": (7, -2)}  # think(x, y) = pose(x + dx, y + dy), matched on the net pixels
NET_BOX = (0, 28, 27, 92)                       # net region in brody_think (x0, y0, x1, y1)


def completed(name, pose=None):
    """Returns (RGBA image, x shift) with the full net. pose = the already-loaded sprite (defaults to the PNG)."""
    pose = (pose if pose is not None else Image.open(os.path.join(SP, name + ".png"))).convert("RGBA")
    if name not in ALIGN:
        return pose, 0
    th = np.asarray(Image.open(os.path.join(SP, "brody_think.png")).convert("RGBA"))
    dx, dy = ALIGN[name]
    out = Image.new("RGBA", (pose.width + 2 * PAD, pose.height))
    x0, y0, x1, y1 = NET_BOX
    patch = th[y0:y1, x0:x1].copy()
    lay = Image.new("RGBA", out.size)
    lay.paste(Image.fromarray(patch), (x0 - dx + PAD, y0 - dy))
    out.alpha_composite(lay)                    # net first (behind) ...
    out.alpha_composite(pose, (PAD, 0))         # ... then the pose on top: the net only shows where the pose is empty
    return out, PAD
