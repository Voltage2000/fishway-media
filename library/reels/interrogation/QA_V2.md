# QA report — THE INTERROGATION V2

File: FISHWAY_THE_INTERROGATION_V2.mp4 (also V2_CLEAN_NO_SUBTITLES). Original FINAL / HOOK_B / HOOK_C kept untouched for comparison.
Source: reels/interrogation/interrogation_v2.py (imports interrogation.py and overrides only the revised shots), tools/hardface.py.
Checked: contact sheet every 0.5 s (V2_STORYBOARD.png), single frames per shot, caption timing, EBU R128 loudness.

| Area | Max | V1 | V2 | Notes |
|---|---|---|---|---|
| Brand & character consistency | 20 | 15 | 16 | Cal's design untouched outside the face: brows lowered and angled, brim shadow, mouth corners down. Brody's S5 close-up kept as-is (beard patch still a bit flat up close). Shots still mix 1x/2x/3x/4x grids by design. |
| Visual quality | 20 | 13 | 17 | One overhead source, dark corners, Brody's wall shadow, dust in the cone. Overhead filled (coffee, open folder, recorder, both characters' hands). Photo rebuilt. Brody is still small in the wide. |
| Animation | 15 | 11 | 13 | Slam: hand drives the folder down, corner-first tilt, contact squash, 4-frame jolt, page + print shift out, pen bounce x2, dust. Photo turns while it slides; hand withdraws; Brody's hands fidget. |
| Storytelling & pacing | 15 | 13 | 14 | 17.9 s to 15.53 s; every line and beat kept; the silence before the confession trimmed from 2.25 s to 1.85 s. |
| Fishing accuracy | 10 | 7 | 8 | 37 anglers at three depths: far-bank clumps, 9 waders along the seam, a crowded near bank. Float rods at 30–85°, lines down to floats, gear on the bank. Still small figures at this pixel scale. |
| Audio & voice | 10 | 8 | 8 | Same approved takes; serious bed only (low drone, room tone, clock); heavier table slam, pen taps, page shift. Two-pass loudnorm: -15.9 LUFS, -1.3 dBTP (held by the true-peak limit). |
| Captions | 5 | 5 | 4 | Never early, never across a cut. Exception: on the photo the caption sits above the print so it doesn't cover the crowd. |
| Technical | 5 | 5 | 5 | 1080×1920, 30 fps, H.264/AAC, nearest-neighbour only. |
| **Total** | 100 | **77** | **85** | **Below the 90 target.** |

Fixes made during QA: the first hand looked like a wave, so the fingers are now one closed shape. Brody's clasped hands were boxy, so they are two real hands. Floats used long bright vertical lines, so the lines are now short and faint. The near bank sat in a straight row and is now staggered. S2b showed a hard sprite edge on the look-away, so Brody now looks down instead of flipping, and Cal's silhouette was made readable. S5 was regraded to match the new room light.

What still stands between this and 90 (each needs a design call, so none was done here):
- Brody is small in the S1b wide. Fixing it needs a new medium-wide framing.
- Brody's close-up beard patch. S5 was kept as requested.
- The mixed pixel scales between shots.
