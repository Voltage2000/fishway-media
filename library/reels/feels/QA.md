# QA report — WHAT FISHING FEELS LIKE

Checked: the storyboard, a contact sheet every 0.25 s, single frames of every scene, and EBU R128 loudness on both masters.
Files: FINAL (with an original synthesised music cue) at -15.0 LUFS / -1.3 dBTP; NO_MUSIC (nature sound only, for picking a track in Instagram) at -18.0 LUFS.
Both are 13.0 s, 1080×1920, 30 fps, H.264/AAC.

| Area | Max | Score | Notes |
|---|---|---|---|
| Brand & character consistency | 20 | 16 | Master Sprite Sheet V2 has no back view, so the back views are derived from cal_idle / brody_idle: same silhouette, palette, legs, boots and hands, with only the hidden side repainted. Cal's hip pack is worn rotated to the back, as anglers do while wading, so it stays visible. Cal's hoodie back reads as a slightly flat panel. Characters are 15% of frame height, all at 1:1 native pixels. |
| Visual quality | 20 | 16 | S1 sunrise, S5 sunset and S6 Milky Way are the strongest. S2's broadleaf crowns are rounder and more uniform than hand-painted foliage. S3's near bank is still a large textured plane. S4's snow on the spruce bands in regular stripes. |
| Animation | 15 | 12 | Rippling reflections, drifting mist, light shafts, sun glints, wind in grass and reeds, falling and floating leaves, three depths of snow, birds, a loon and its wake, twinkling stars, a shooting star, fireflies, breath, breathing, the hoodie hem moving, the float drifting with the current, restrained per-layer parallax. The characters themselves move very little: breathing only, no arm or rod motion. |
| Storytelling & pacing | 15 | 13 | Clean 2-second cuts with Cal in the same screen spot, so every cut is a match cut, and each scene has a different palette. S6 ends with first light at the horizon, which loops into S1. Two seconds is short to settle into each place. |
| Fishing accuracy | 10 | 8 | Float rigs; the float rides the surface current and the rod tip follows the drift; the wading is shin-deep; rods rest in a forked holder at the lake. The rods are drawn as tapered lines with no reel or guides. |
| Audio | 10 | 7 | All synthesised, nothing purchased: river, wind, lapping waves, crickets, birdsong and an original felt-piano cue. Birdsong is the least natural element; recorded field sound would be better. |
| Text & readability | 5 | 4 | Lowercase white text with a soft shadow, on screen from frame 1 until 2.6 s, then dissolving out by 3.1 s. It is fully readable on the sunrise and weaker over the pale summer sky while it dissolves. |
| Technical | 5 | 5 | 540×960 native canvas, exact 2× nearest-neighbour scaling, consistent pixel density, no watermark. |
| **Total** | 100 | **81** | **Below the 90 minimum.** |

Fixes made during QA:
- The first sunrise had a flat horizon and an empty lake; it was rebuilt as a winding river through receding forest.
- Rims on the spruce were too strong.
- The canopy showed trunks hanging from the sky and white speckles.
- The surface streaks were painted over land.
- The setting sun was hidden behind the ridge.
- Foliage now uses painter-ordered clumps.
- Brody's back view: a shaded backpack.
- Cal's drawstrings were removed from the back view.

What it would take to reach 90+ (each step needs a decision or new assets):
- Proper back-view and seated poses drawn by the character artist.
- Recorded nature sound effects. None are in the library, and the brief rules out buying any.
- More character acting, such as a cast or a mend in S2–S4.
- Hand-painted foliage for S2, S3 and S4.
