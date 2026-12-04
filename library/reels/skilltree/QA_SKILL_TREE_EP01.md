# Production & QA — The Fishing Skill Tree, Episode 01

## Delivery

| File | Notes |
|---|---|
| FISHWAY_SKILL_TREE_EP01.mp4 | 14.0 s, 1080×1920, 30 fps, H.264/AAC, -15.2 LUFS. Original chiptune bed + effects. No licensed music. |
| FISHWAY_SKILL_TREE_EP01_NO_MUSIC.mp4 | Same picture. Effects and ambience only (-16.0 LUFS), so music can be added in Instagram. |
| FISHWAY_SKILL_TREE_EP01_COVER.png | Recommended cover (1.25 s). The LV 1 badge, "Every angler starts at Level 1." and Cal's fist-pump with a tiny fish. |
| SKILL_TREE_EP01_CONTACT_SHEET.png | One frame from each of the 7 scenes. |
| skilltree.py | Editable source (reels/skilltree/). |
| fwui.py + ui/ | Reusable HUD kit (tools/fwui.py) with exported icons and a kit preview. |

## Build

- **Inspected first and reused:**
  - fwworld (ground projection, trees, bushes) and the poc02 and episode helpers
  - expanded.py (rain system, close-up hands, net shot, tree styles)
  - fwcycles (steelhead swim cycle, net, rain rings)
  - actlib (hand points, sprite cleanup)
  - the feels.py audio helpers
- **New:**
  - A front-facing riverbank world (water nearer the camera, bank behind) used for scenes 01, 04, 05, 06 and 07. The reel needed this new angle because the brief asks for camera angles that don't repeat.
  - A front-view rod with load and bend.
  - The tackle-shop set.
  - The RPG HUD kit: level badge with rolling XP bar, notification toasts with shine, inventory grid with a money counter, chapter-lock card, 16 pixel icons, and matching synth sound effects.
  - Two scene-specific variants of existing master sprites, with no new characters drawn:
    - Young Cal: same sprite, without the hip pack.
    - The new angler: Cal's build, with his own cap and hoodie colours and no pack.
- **Cost:** no paid credits or services. Nothing published.

## Scenes

| # | Time | Level | Shot | What moves |
|---|---|---|---|---|
| 01 | 0–2 s | LV 1 | Front, slow push-in | Young Cal lifts a tiny fish from the water, then bounces with it held high; sparkles, splash, +1 XP. Text and HUD visible from frame 1, with no fade in. |
| 02 | 2–4 s | LV 5 | Close-up | Hands pull a bird's nest of line off the reel; the loops jiggle and one strand is pulled tight. Brody laughs beside him. |
| 03 | 4–6 s | LV 15 | Front, dolly with parallax | 12 items pop into the inventory. Money ticks from $927 to $3, the price of each item floating off in red. Cal bounces, then reacts. |
| 04 | 6–8 s | LV 30 | Side-tracking (camera trucks about 2.6 m) | Heavy rain, ripple rings, drips off the cap, wet sheen on Cal. The float drifts across with the current and the rod follows it. Foreground reeds race past. |
| 05 | 8–10 s | LV 50 | Low, hookset shake and push; then close-up | Rod loaded toward the fish, spray off the line, thrashing back and tail, a jump, then the steelhead slides into Cal's net in the water. |
| 06 | 10–12.5 s | LV 100 | Front (mirrors 01) | The new angler lifts their first small fish and celebrates; Cal nods, then laughs. |
| 07 | 12.5–14 s | — | Pull back and up | "Your fishing journey is just beginning." → "Follow to unlock the next chapter." The CHAPTER 02 LOCKED card carries the small official logo. The HUD drops to LV 1, so the last frame matches the first and the reel loops. |

## Verified

Checked by inspecting stills of every scene, contact sheets of the render at 5–6 fps, and the first and last frames:
- 14.0 s, 1080×1920, 30 fps, H.264/AAC. Exact 2× nearest-neighbour scaling from 540×960.
- Text sits between 64 and 800 px of the native 960 (128–1600 on the master), clear of Instagram's top bar and caption area. The badge stays top-left, inside the safe area on the left side.
- Rod connected to the hand and line connected to the tip in every rod shot. Feet have contact shadows. The steelhead stays in the water while being netted.

**Not verified:** I can't watch continuous real-time playback here. I checked motion using sampled frames, so a one-frame glitch between samples is possible but unlikely.

## Score

| Area | Max | Score | Notes |
|---|---|---|---|
| Brand consistency | 20 | 18 | Master likenesses, restrained FISHWAY palette, official logo unchanged and small in the interface. Young Cal's repaint where the hip pack was is slightly patchy up close. |
| Visual quality | 20 | 16 | Five settings: bank, close-up, shop, rain, golden hour. Scenes 01, 05 and 06 share the same summer bank (01 and 06 on purpose, as a mirror). The forest is the same tree library as What Fishing Feels Like. |
| Animation quality | 15 | 11 | **Main gap:** the front-facing characters are single master poses moved by bounce, lean, flip and pose swaps. There are no articulated front walk or arm cycles yet. Hands, line, rod, rain, water, fish, parallax and the interface are animated. |
| Storytelling & retention | 15 | 14 | A level jump every 2 s, an emotional mirror at LV 100, a series hook and a seamless loop. |
| Fishing accuracy | 10 | 8 | Tangle, drift following the current, rod loading, netting in the water. The 2D front-view rod bend is simplified. |
| Sound design | 10 | 8 | Level-up arpeggio, toast chime, inventory pops and coins, a falling "stat down" tone, line squeaks, rain, splashes, drag, net, ambience. |
| Text & captions | 5 | 5 | Six short lines, large and outlined, readable on a phone. |
| Technical delivery | 5 | 4 | Up to spec. Close-ups use 3× pixels against about 1.5× for characters in the world, which is not perfectly uniform density. |
| **Total** | 100 | **84** | **Below the 90 minimum.** |

## What would take it past 90

- Front-facing articulated cycles for Cal (arm raise and reel, a planted-foot hop) built from the master sprite, the way WalkRig does for the rear view.
- A second bank layout for scene 05.
- Close-ups re-drawn at 2× so pixel density matches.
