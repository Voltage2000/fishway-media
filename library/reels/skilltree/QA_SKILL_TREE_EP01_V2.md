# Production & QA — The Fishing Skill Tree EP01, V2 (25 s)

## Delivery

| File | Notes |
|---|---|
| FISHWAY_SKILL_TREE_EP01_V2.mp4 | 25.0 s, 1080×1920, 30 fps, H.264/AAC, -15.0 LUFS. Original chiptune, slowed to 100 bpm, plus effects. |
| FISHWAY_SKILL_TREE_EP01_V2_NO_MUSIC.mp4 | Same picture. Effects and ambience only, -16.8 LUFS. |
| FISHWAY_SKILL_TREE_EP01_V2_COVER.png | Cover frame at 2.2 s: the celebration, with the level-1 caption on screen. |
| SKILL_TREE_EP01_V2_CONTACT_SHEET.png | One frame per scene. |
| reels/skilltree/skilltree_v2.py | Source. Imports V1 (skilltree.py), which is unchanged. V1 files are kept. |

**How V2 was made longer:** no footage was slowed and no frames were duplicated. Every scene is re-animated with new action beats, and each notification appears after its action.

## Timeline

| Scene | Time (s) | Beginning | Action | Payoff, then reading time |
|---|---|---|---|---|
| LV 1 | 0–3.5 | Hook from frame 1 (badge + caption); young Cal waits; the float twitches twice | It goes under at 1.05; he lifts a tiny fish | 1.6–3.5: big bouncing celebration, +1 XP |
| LV 5 | 3.5–7.0 | Hands start working the bird's nest | Loops are picked out one by one (26 → 2); Brody starts laughing; one hard pull | 2.0: the line snaps straight, a glint runs along it, Brody grins. Toast 2.15–3.5 |
| LV 15 | 7.0–11.0 | Cal arrives at the wall of gear | 12 items pop in, one every 0.165 s; Cal bounces harder with each; money ticks down | 2.4: $3. Panel shakes, Cal freezes. A moth flies out of the wallet. "Financial stability decreased." on screen for 1.6 s |
| LV 30 | 11.0–14.5 | Slow side-track through heavy rain; float drifting | Lightning at 1.35, with thunder | Cal just smiles and nods. Toast 1.85–3.5 |
| LV 50 | 14.5–18.5 | Quiet: music hushed, float twitches at 0.55 and 0.95 while Cal leans in | 1.3: it goes under; hookset shake, loaded rod, the jump | 2.6: netting close-up in the water. Achievement toast 2.95–4.0 |
| LV 100 | 18.5–22.5 | Cal points out the new angler's float | First fish at 1.2–1.75 | Celebration while Cal nods, then laughs. Toast 2.2–4.0 |
| Teaser | 22.5–25.0 | Slow pull back and up | "Your fishing journey is just beginning." (0–1.2) | "Follow to unlock the next chapter." plus the CHAPTER 02 lock card (1.1–2.5). The badge resets to LV 1 at 2.05, so the end loops back to frame 1 |

**Reading time:** each toast stays on screen for 1.0–1.8 s, and the captions for 1.1–3.2 s.

## Checks

Inspected stills of every beat, a contact sheet of the render at 4 fps, the loudness and the duration.

**Not verified:** I can't watch real-time playback here. I checked motion from sampled frames.

## Score

| Area | Max | Score | Notes |
|---|---|---|---|
| Brand | 20 | 18 | Unchanged from V1. |
| Visual | 20 | 16 | Unchanged: the summer bank appears in 01, 05 and 06. |
| Animation | 15 | 12 | More acting beats (pointing, nodding, leaning in, freezing, the moth, lightning). The front-facing poses are still single sprites with no limb articulation. |
| Story & retention | 15 | 15 | Every scene now has a beginning, an action and a payoff, and the humour has room. |
| Fishing accuracy | 10 | 9 | Bite build-up, hookset, rod load, netting in the water. |
| Sound | 10 | 9 | Twitch ticks, thunder, moth wings, the "broke" beat and a music hush before the bite. |
| Text | 5 | 5 | |
| Technical | 5 | 4 | The close-ups use 3× pixels against about 1.5× in the world shots. |
| **Total** | 100 | **88** | **Still under 90.** |

The remaining gap is front-facing articulated limbs: an arm and reel cycle, and planted-foot hops.
