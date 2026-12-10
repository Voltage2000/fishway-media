"""Split the owner's reference artwork (ref/reference_v1.png) into independent production layers.

Layers (all RGBA, reference pixel units, same 1536 x 1024 frame plus extensions):
  sky       cloud-free sky gradient with the sun (also fills behind everything)
  clouds    the clouds only, so they can drift
  far       mountains, far forest and the forested islands (sky made transparent)
  cliffs    the Shield cliffs and their spruce on the left
  lake      the water, with everything in front of it removed and filled
  ground    grass, rocks, the bush and flowers in front of the lake
  pine      the big pine on the left
  cal, brody  the two characters (transparent, rods removed beyond the hand)
Hidden areas behind nearer layers are filled from their own surroundings (row-wise for water, nearby patches
for grass), so camera parallax never reveals a hole.
"""
import math
import os

import cv2
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(D, "ref", "reference_v1.png")
OUT = os.path.join(D, "ref", "layers")


def poly_mask(shape, pts):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1)
    return m.astype(bool)


def save(name, rgb, alpha):
    a = np.dstack([rgb[..., ::-1], (alpha * 255).astype(np.uint8) if alpha.dtype == bool else alpha]).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, name + ".png"), a)


def rowfill(img, hole, valid):
    """Fill holes in water by copying, for each row, the nearest valid pixels with a mirrored run
    (keeps the horizontal ripple bands intact)."""
    out = img.copy()
    H, W = hole.shape
    for y in range(H):
        hx = np.nonzero(hole[y])[0]
        if len(hx) == 0:
            continue
        vx = np.nonzero(valid[y])[0]
        if len(vx) == 0:
            continue
        # split holes into runs
        runs = np.split(hx, np.nonzero(np.diff(hx) > 1)[0] + 1)
        for run in runs:
            a, b = run[0], run[-1]
            n = b - a + 1
            left = vx[vx < a]
            right = vx[vx > b]
            for i, x in enumerate(run):
                if len(left) and (i < n / 2 or not len(right)):
                    src = a - 1 - i
                    src = left[np.argmin(np.abs(left - src))]
                elif len(right):
                    src = b + 1 + (n - 1 - i)
                    src = right[np.argmin(np.abs(right - src))]
                else:
                    continue
                out[y, x] = img[y, src]
    return out


def patchfill(img, hole, shifts, valid=None):
    """Fill holes by copying from shifted copies of the image (first shift that is valid wins)."""
    if valid is None:
        valid = ~hole
    out = img.copy()
    left = hole.copy()
    H, W = hole.shape
    for dx, dy in shifts:
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        sh = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT)
        ok = cv2.warpAffine((valid & ~hole).astype(np.uint8), M, (W, H), flags=cv2.INTER_NEAREST).astype(bool)
        take = left & ok
        out[take] = sh[take]
        left &= ~take
        if not left.any():
            break
    return out, left


def grabcut(im, rect, bg=(), fg=()):
    H, W = im.shape[:2]
    mask = np.zeros((H, W), np.uint8)
    b, f = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(im, mask, rect, b, f, 6, cv2.GC_INIT_WITH_RECT)
    for (x0, y0, x1, y1) in bg:
        mask[y0:y1, x0:x1] = 0
    for (x0, y0, x1, y1) in fg:
        mask[y0:y1, x0:x1] = 1
    cv2.grabCut(im, mask, None, b, f, 6, cv2.GC_INIT_WITH_MASK)
    m = ((mask == 1) | (mask == 3)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = (lab == 1 + np.argmax(st[1:, 4]))
    inv = (~m).astype(np.uint8)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv)
    for i in range(1, n2):
        if st2[i, 4] < 40:
            m[lab2 == i] = True
    return m


def span_fill(img, hole, valid, reach=40):
    """Fill small holes in a smooth area: per row, blend between the nearest valid pixels within `reach` px on the
    left and right; rows with no valid neighbour nearby are filled from the rows above/below afterwards."""
    out = img.copy()
    left_over = np.zeros_like(hole)
    for y in np.nonzero(hole.any(1))[0]:
        hx = np.nonzero(hole[y])[0]
        for run in np.split(hx, np.nonzero(np.diff(hx) > 1)[0] + 1):
            a, b = run[0], run[-1]
            lv = [x for x in range(a - 1, max(-1, a - 1 - reach), -1) if valid[y, x]]
            rv = [x for x in range(b + 1, min(img.shape[1], b + 1 + reach)) if valid[y, x]]
            if lv and rv:
                xl, xr = lv[0], rv[0]
                k = ((run - xl) / (xr - xl))[:, None]
                out[y, run] = img[y, xl] * (1 - k) + img[y, xr] * k
            elif lv or rv:
                out[y, run] = img[y, (lv or rv)[0]]
            else:
                left_over[y, run] = True
    for x in np.nonzero(left_over.any(0))[0]:
        ys = np.nonzero(left_over[:, x])[0]
        for run in np.split(ys, np.nonzero(np.diff(ys) > 1)[0] + 1):
            a, b = max(run[0] - 1, 0), min(run[-1] + 1, img.shape[0] - 1)
            k = ((run - a) / max(b - a, 1))[:, None]
            out[run, x] = out[a, x] * (1 - k) + out[b, x] * k
    return out


def refine_char(m, rgb, no_add, keep_band, band, hand, T=70, reach=10, erase=(), fill_small=0, rod_tip=None, stub=11):
    """Restore character pixels GrabCut missed (skin, golden rim light, hand) and fill interior holes,
    by comparing each pixel near the silhouette with an estimate of the background behind it.
      m        GrabCut mask (bool)
      no_add   where nothing may be added (grass: its texture is too close to the rim light)
      band     the rod band (the redrawn rod replaces those pixels) - except within keep_band px of the hand
    Genuine gaps (water seen through the net, between the legs) stay transparent because they match the water."""
    H, W = m.shape
    big = cv2.dilate(m.astype(np.uint8), np.ones((51, 51), np.uint8)).astype(bool)
    bg_est = rowfill(rgb, big, ~big)                    # per row: the water / shore next to the character
    dev = np.abs(rgb - bg_est).sum(-1)
    fg = dev > T
    yy, xx = np.mgrid[0:H, 0:W]
    near_hand = (xx - hand[0]) ** 2 + (yy - hand[1]) ** 2 < keep_band ** 2
    ring = cv2.dilate(m.astype(np.uint8), np.ones((2 * reach + 1, 2 * reach + 1), np.uint8)).astype(bool) & ~m
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin_rim = (r > 150) & (r - b > 60) & (g > 60)            # skin, golden rim light
    outline = rgb.mean(-1) < 70                                 # dark outline, hair, beard
    bg_warm = (bg_est[..., 0] > 200) & (bg_est[..., 1] > 140) & (bg_est[..., 2] < 150)  # bright sun glitter behind
    skin_rim &= ~bg_warm
    orange_rim = skin_rim & (r - g > 70)                        # over the grass: only the orange rim, not yellow grass
    add = ring & fg & ~((b > 110) & (r > 190) & (r - g > 70)) & ((skin_rim | outline) & ~no_add | orange_rim & no_add) & ~(band & ~near_hand)
    # no loose specks or spikes: an added pixel must sit where a 5x5 disc fits inside the new silhouette
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    solid = cv2.morphologyEx((m | add).astype(np.uint8), cv2.MORPH_OPEN, disc).astype(bool)
    add &= solid
    # grass GrabCut kept between the boots / at the soles is environment, not character
    grass = no_add & m & (((g > 90) & (r - g < 55) & (b < 90)) | ((g >= r - 12) & (g > b + 15) & (g > 45)) | ((g >= r) & (g > b) & (rgb.mean(-1) > 22)))
    m = m & ~cv2.morphologyEx(grass.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    # water GrabCut kept along the edge (matches the water beside it, not the outline / skin / rim)
    edge_zone = m & ~cv2.erode(m.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool)
    pink_water = (b > 110) & (r > 190) & (r - g > 70)          # sunset-pink lake: bluer than any skin or rim pixel
    glitter = (r > 230) & (b > 75) & cv2.dilate(bg_warm.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    water_like = edge_zone & ((dev < 45) | pink_water | glitter) & ~outline & ~no_add
    water_like = cv2.morphologyEx(water_like.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    # only water reachable from outside the silhouette is removed (never interior pixels like a mauve hoodie)
    n3, lab3 = cv2.connectedComponents((water_like | ~m).astype(np.uint8), connectivity=4)
    outside = np.unique(lab3[~m])
    m = m & ~(water_like & np.isin(lab3, outside))
    # spikes GrabCut kept outside the outline (scenery colours, too thin for a 5x5 disc) go too
    solid_m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, disc).astype(bool)
    m = m & ~(~solid_m & ~outline & ~skin_rim)
    out = m | add
    # keep only what connects to the body
    n, lab, st, _ = cv2.connectedComponentsWithStats(out.astype(np.uint8), connectivity=8)
    out = lab == 1 + np.argmax(st[1:, 4])
    # interior holes: fill those that are character pixels, keep those that look like the background
    inv = (~out).astype(np.uint8)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    border = set(np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]])))
    for i in range(1, n2):
        if i in border:
            continue
        hole = lab2 == i
        if fg[hole].mean() > 0.5 or st2[i, 4] < max(6, fill_small):
            out |= hole
        else:
            out |= hole & fg
    for pts in erase:                                           # hand-checked scenery pixels outside the outline
        out &= ~poly_mask((H, W), pts)
    if rod_tip is not None:
        # the painted rod is redrawn every frame from the hand: keep only the short stub held in the fist
        dx, dy = rod_tip[0] - hand[0], rod_tip[1] - hand[1]
        L = math.hypot(dx, dy)
        proj = ((xx - hand[0]) * dx + (yy - hand[1]) * dy) / L
        out &= ~(band & (proj > stub))
    return out


def build():
    os.makedirs(OUT, exist_ok=True)
    bgr = cv2.imread(REF)
    rgb = bgr[..., ::-1].astype(np.float32)
    H, W = rgb.shape[:2]
    lum = rgb.mean(-1)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    # ---------------------------------------------------------------- characters
    cal = grabcut(bgr, (345, 385, 240, 530))
    bro = grabcut(bgr, (830, 380, 300, 535), bg=[(830, 400, 918, 500), (830, 790, 885, 845), (830, 380, 1130, 392)],
                  fg=[(992, 445, 1034, 512)])
    # ---------------------------------------------------------------- the rods and lines (removed everywhere; redrawn)
    band = np.zeros((H, W), np.uint8)
    for pts, wdt in [([(548, 600), (600, 540), (660, 476), (724, 426)], 30), ([(722, 428), (722, 775)], 12),
                     ([(1098, 582), (1150, 518), (1205, 460), (1254, 412)], 30), ([(1250, 415), (1250, 795)], 12)]:
        cv2.polylines(band, [np.array(pts, np.int32)], False, 1, wdt)
    band = band.astype(bool)
    rowmed = cv2.medianBlur(bgr, 21)[..., ::-1].astype(np.float32)     # what the water looks like around each pixel
    dev = np.abs(rgb - rowmed).sum(-1)
    rods = band & (dev > 55)
    band = band.astype(bool)
    # restore skin, rim light and hands GrabCut missed (grass below the shore is left to GrabCut)
    xs0 = np.arange(W)
    grass_y = np.interp(xs0, [0, 560, 584, 830, 1150], [700, 700, 715, 730, 730])
    no_add = np.arange(H)[:, None] >= grass_y[None, :]
    cal = refine_char(cal, rgb, no_add, 26, band, (553, 594), rod_tip=(724, 427),
                     fill_small=150,          # Cal carries nothing see-through: small interior gaps are fabric
                     erase=[[(345 + x, 385 + y) for x, y in pts] for pts in
                            [[(118, 0), (152, 0), (152, 15), (140, 13), (128, 8), (118, 6)],      # cliff tree tips above the cap
                             [(45, 15), (66, 15), (65, 22), (62, 27), (59, 32), (58, 40), (45, 40)]]])
    bro = refine_char(bro, rgb, no_add, 26, band, (1100, 580), rod_tip=(1253, 413))
    chars = cal | bro
    chars_d = cv2.dilate(chars.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)   # covers the rim glow too
    rods = cv2.dilate(rods.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & band & ~chars

    # ---------------------------------------------------------------- pine
    yellow = (r > 150) & (g > 90) & (b < 90) & (r - b > 110)
    darkwarm = (r + g + b < 190) & (b <= r + 12)
    brown = (r > 70) & (r < 200) & (g < 120) & (b < 90) & (r - b > 35)
    cand = (yellow | darkwarm | brown)
    cand[:, 440:] = False
    cand[820:] = False
    cm = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(cm, connectivity=8)
    cnt = np.bincount(lab[100:700, 20:45].ravel(), minlength=n)
    cnt[0] = 0
    pine = lab == np.argmax(cnt)
    keep = np.zeros((H, W), bool)
    keep[:, :70] = True                                    # trunk
    keep[0:160, 0:415] = True                               # top branch
    keep[158:200, 250:350] = True
    keep[215:315, 0:185] = True                             # middle branch
    keep[315:470, 0:180] = True                             # lower branch
    pine &= keep
    pine = cv2.morphologyEx(pine.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)

    # ---------------------------------------------------------------- sky + clouds
    # sky base: per row, a smooth curve through the darker (cloud-free) sky pixels
    land_guess = np.zeros((H, W), bool)
    land_guess[300:] = True
    land_guess[:, :500] |= np.arange(H)[:, None] > 150
    land_guess |= pine
    sky_base = np.zeros_like(rgb)
    xs = np.arange(W)
    for y in range(0, 251):
        ok = ~land_guess[y]
        L = lum[y, ok]
        thr = np.percentile(L, 45)
        sel = np.nonzero(ok)[0][L <= thr]
        deg = 2 if (sel.max() - sel.min()) > 700 else 1
        for c in range(3):
            coef = np.polyfit(sel, rgb[y, sel, c], deg)
            sky_base[y, :, c] = np.clip(np.polyval(coef, xs), 0, 255)
    ref_band = slice(780, 960)
    base250 = sky_base[250].copy()
    for y in range(251, H):
        yy_ = min(y, 340)
        off = np.median(rgb[yy_, ref_band], 0) - np.median(base250[ref_band], 0)
        sky_base[y] = np.clip(base250 + off, 0, 255)
    sky_base = cv2.GaussianBlur(sky_base, (0, 0), sigmaX=2, sigmaY=3)
    # the sun: keep the original disc and glow
    yy, xx = np.mgrid[0:H, 0:W]
    sun = ((xx - 870) ** 2 + ((yy - 312) * 1.0) ** 2) < 70 ** 2
    sky = sky_base.copy()
    sky[sun & (yy < 330)] = rgb[sun & (yy < 330)]
    diff = lum - sky_base.mean(-1)
    cloud = (diff > 14) & (yy < 268) & ~pine & ~sun
    cloud = cv2.morphologyEx(cloud.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    cloud = cv2.dilate(cloud.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (yy < 268) & ~pine
    birds = (diff < -22) & (xx > 560) & (xx < 700) & (yy > 190) & (yy < 240)
    birds = cv2.dilate(birds.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    cloud &= ~birds
    save("clouds", rgb, cloud)

    # ---------------------------------------------------------------- waterlines
    water_y = np.where(xs < 498, 453, 411)

    # ---------------------------------------------------------------- cliffs (left)
    cliffs = np.zeros((H, W), bool)
    for x in range(40, 500):
        col = (lum[120:460, x] < 80) & ~pine[120:460, x]
        run = np.convolve(col.astype(int), np.ones(3, int), "valid") >= 3
        idx = np.nonzero(run)[0]
        top = 120 + idx[0] if len(idx) else 460
        cliffs[top:water_y[x], x] = True
    for x in range(0, 40):                                  # behind the trunk: continue the treeline of column 40
        top40 = np.argmax(cliffs[:, 40]) if cliffs[:, 40].any() else 170
        cliffs[top40:453, x] = True
    right_edge = poly_mask((H, W), [(462, 0), (470, 300), (480, 330), (490, 362), (496, 405), (500, 455), (1536, 455), (1536, 0)])
    cliffs &= ~right_edge
    cliffs_rgb = rgb.copy()
    behind = pine & cliffs
    cl_hole = behind | (pine & (np.arange(H)[:, None] >= 170) & (xs[None, :] < 470)) | (chars_d & cliffs)
    # behind Cal: the rock faces are vertical, so copy from close sideways neighbours first
    ch_hole = chars_d & cliffs
    cliffs_rgb, _ = patchfill(cliffs_rgb, ch_hole, [(-22, 0), (22, 0), (-40, 0), (40, 0), (-60, 0), (60, 0), (-90, 0)],
                              valid=cliffs & ~cl_hole)
    cl_hole2 = cl_hole & ~ch_hole
    cliffs_rgb, _ = patchfill(cliffs_rgb, cl_hole2, [(0, 40), (60, 0), (0, -40), (90, 20), (120, 0), (0, 80), (-120, 0)],
                              valid=cliffs & ~cl_hole2)
    cl_alpha = cliffs | (pine & (np.arange(H)[:, None] >= 170) & (np.arange(H)[:, None] < 453) & (xs[None, :] < 470))
    save("cliffs", cliffs_rgb, cl_alpha)
    # clouds over the cliffs side: whole clouds drift (no static/moving split), never the cliff tops themselves
    cloud &= ~cv2.dilate(cl_alpha.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    cloud &= ~cv2.dilate(birds.astype(np.uint8), np.ones((11, 11), np.uint8)).astype(bool)   # no bird edges drifting
    # only clearly visible clouds drift; faint haze streaks stay in the sky as the real pixels (no reveal of the fit)
    nc, clab, cst, _ = cv2.connectedComponentsWithStats(cloud.astype(np.uint8), connectivity=8)
    peak = np.zeros(nc)
    np.maximum.at(peak, clab[cloud], diff[cloud])
    keep_c = (peak >= 35) & (cst[:, 4] >= 30)
    keep_c[0] = False
    cloud = keep_c[clab]
    save("clouds", rgb, cloud)

    # ---------------------------------------------------------------- far (mountains, far forest, islands)
    far = np.zeros((H, W), bool)
    far_top = np.full(W, 420)
    for x in range(440, W):
        # first row below the sky where the colour leaves the sky gradient for good
        d = np.abs(rgb[200:420, x] - sky_base[200:420, x]).sum(-1)
        bad = d > 45
        run = np.convolve(bad.astype(int), np.ones(4, int), "valid") >= 4
        idx = np.nonzero(run)[0]
        far_top[x] = 200 + idx[0] if len(idx) else 411
        far[far_top[x]:411, x] = True
    far &= ~(sun & (yy < 345))
    far &= ~cl_alpha
    far_rgb = rgb.copy()
    hole = far & (chars_d | rods)
    far_rgb, _ = patchfill(far_rgb, hole, [(-90, 0), (90, 0), (-180, 0), (180, 0)])
    save("far", far_rgb, far)
    # sky: the real reference sky wherever it is visible, the smooth fit only behind clouds and land
    # (the mountains, far forest and islands stay in the sky layer: at that distance they do not shift against it)
    vis = ~(pine | cl_alpha | chars_d | rods | cloud | birds) & (yy <= 412)    # incl. the waterline rows
    sky_out = np.where(vis[..., None], rgb, sky)
    near_h = (chars_d | rods) & (yy < 411) & (yy > 240)
    filled = rowfill(rgb, near_h, vis)                  # same-row haze/water, never trees from elsewhere
    sky_out[near_h] = filled[near_h]
    # where the painted birds were (they are replaced by animated ones): the real sky beside them, same row
    birds_w = cv2.dilate(birds.astype(np.uint8), np.ones((11, 11), np.uint8)).astype(bool)   # incl. their soft edges (same area the clouds layer leaves out)
    # same-row real sky (the faint haze streak runs straight through where the birds were)
    src_ok = vis & ~birds_w & ~cv2.dilate(cloud.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    bird_fill = span_fill(rgb, birds_w, src_ok)
    sky_out[birds_w] = bird_fill[birds_w]
    save("sky", sky_out, np.ones((H, W), bool))

    # ---------------------------------------------------------------- ground (in front of the lake)
    below = yy > water_y[None, :]
    grassy = (b < 78) & (r > 40)
    line_pts = [(0, 700), (108, 700), (150, 668), (200, 655), (262, 658), (322, 690), (352, 742), (380, 748), (560, 766),
                (584, 776), (620, 757), (670, 752), (706, 765), (720, 792), (760, 792), (830, 786), (1150, 792),
                (1176, 800), (1226, 768), (1300, 736), (1382, 740), (1452, 765), (1520, 798), (1536, 806)]
    lx, ly = np.array(line_pts, float).T
    gline = np.interp(xs, lx, ly)
    under = yy >= gline[None, :]
    tufts = grassy & (yy >= gline[None, :] - 90) & below & ~rods & ~chars_d
    bush = poly_mask((H, W), [(45, 702), (48, 560), (80, 478), (120, 466), (160, 488), (192, 540), (198, 640), (192, 702)])
    rocks = np.zeros((H, W), bool)
    for pts in [[(108, 765), (113, 702), (150, 668), (200, 655), (262, 658), (322, 690), (352, 742), (346, 768)],
                [(574, 815), (584, 776), (620, 757), (670, 752), (706, 765), (720, 800), (716, 818)],
                [(1176, 1024), (1182, 822), (1226, 768), (1300, 736), (1382, 740), (1452, 765), (1520, 798), (1536, 806), (1536, 1024)]]:
        rocks |= poly_mask((H, W), pts)
    bush &= grassy | (lum < 60)
    ground = under | tufts | bush | rocks
    ground &= ~pine
    gr_rgb = rgb.copy()
    hole = (ground & (chars_d | rods))
    valid = ground & ~chars_d & ~rods
    gr_rgb, left = patchfill(gr_rgb, hole, [(-250, 0), (250, 0), (-170, 6), (170, 6), (-330, 0), (330, 0), (0, 40)],
                             valid=valid)
    g_alpha = ground & ~(chars_d & ~under)
    # between and around the legs (which barely move) the original artwork shows through, not a reconstruction
    leg_keep = chars_d & (yy > 700) & ~rods          # incl. under the legs: soft edges reveal matching colour
    gr_rgb[leg_keep] = rgb[leg_keep]
    g_alpha = g_alpha | leg_keep
    save("ground", gr_rgb, g_alpha)

    # ---------------------------------------------------------------- lake
    lake = below & ~ground & ~bush
    lk_rgb = rgb.copy()
    stick = poly_mask((H, W), [(866, 466), (940, 466), (940, 525), (866, 525)]) & (lum < 120)
    stick = cv2.dilate(stick.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    hole = (chars_d | rods | ground | pine | stick) & below
    valid = lake & ~chars_d & ~rods & ~pine & ~stick
    lk_rgb = rowfill(lk_rgb, hole, valid)
    left = lk_rgb[:, 200:400][:, ::-1].copy()
    rows_ = slice(453, 720)
    lk_rgb[rows_, 0:200] = left[rows_]
    save("lake", lk_rgb, below)

    # ---------------------------------------------------------------- pine, characters
    save("pine", rgb, pine)
    for name, m, box in (("cal", cal, (345, 385, 585, 915)), ("brody", bro, (830, 380, 1130, 915))):
        x0, y0, x1, y1 = box
        a = np.dstack([rgb[..., ::-1], m * 255]).astype(np.uint8)[y0:y1, x0:x1]
        cv2.imwrite(os.path.join(OUT, name + ".png"), a)
    np.save(os.path.join(OUT, "meta.npy"), dict(water_y=water_y, far_top=far_top))
    print("layers ok")


if __name__ == "__main__":
    build()
