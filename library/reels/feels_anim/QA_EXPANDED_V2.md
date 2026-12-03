# QA — WHAT FISHING FEELS LIKE, Expanded Game Cinematic Edition (V2)

| File | Length | Format | Loudness |
|---|---|---|---|
| FISHWAY_WHAT_FISHING_FEELS_LIKE_EXPANDED_V2.mp4 | 24.0 s | 1080×1920, 30 fps, H.264/AAC | -14.5 LUFS (original piano cue + effects) |
| FISHWAY_WHAT_FISHING_FEELS_LIKE_EXPANDED_V2_NO_MUSIC.mp4 | 24.0 s | same | -17.9 LUFS (clean: effects only) |

- **Source:** reels/feels_anim/expanded.py.
- **New reusable cycles:** tools/fwcycles.py.
- **Engine:** reuses the approved engine (fwworld, WalkRig, poc02, episode).
- **Cost:** no paid generation; every image is drawn from code or taken from the master sprites.
- **GAME_FINAL** is untouched.

## Shot list (all 15 delivered)

| # | Time (s) | Shot | Camera | Environment |
|---|---|---|---|---|
| 01 | 0–1.5 | Hands pack a float into the hip pack (official logo on the front panel) | Close-up | Garage before sunrise, work lamp, dust |
| 02 | 1.5–3 | Truck on a winding two-lane road; wheels, bounce, curve perspective, Cal and Brody visible through the rear glass | Chase cam | Dawn forest road |
| 03 | 3–4.5 | Cal sips coffee; steam | Over-the-shoulder (4× sprite) | Misty river at sunrise |
| 04 | 4.5–6 | Approved forest walk (reused) | Rear tracking | Forest trail |
| 05 | 6–7.5 | Trunk and boughs clear to reveal the river | Lateral reveal | Wide river |
| 06 | 7.5–9 | The wade, tighter and lower | Low tracking | River |
| 07 | 9–10.5 | Cast with body load and drive, line loop, float landing | Low rear three-quarter, Cal frame-right | River |
| 08 | 10.5–12 | Float drift, ending on the hesitation dip | Water level | Mid-river |
| 09 | 12–13.5 | Hookset; the steelhead jumps | Low push-in with shake | River |
| 10 | 13.5–15 | Steelhead led into Brody's net, kept in the water | Top-down close-up | Shallows |
| 11 | 15–16.5 | Release | Underwater | Light shafts, particles, weed, bubbles |
| 12 | 16.5–18 | Cal on a wet gravel bank | Downstream | Narrow spruce river in rain (streaks, ring ripples, fog) |
| 13 | 18–19.5 | Cal walks the bank | Rear tracking | Maples and gold birches, falling leaves |
| 14 | 19.5–21.5 | Cal, Brody and three other anglers spread down a riffle | Wide | Golden afternoon |
| 15 | 21.5–24 | Cal and Brody seated on a driftwood log | Slow pullback | Sunset, backlit bank grass |

**Text:** "what fishing feels like…" fades in at 0.0–0.35 s and out at 2.6–3.0 s. There is no other text, no dialogue and no logo outro.

## Checks (frame inspection at 5 fps across the whole video, plus stills of every shot)

- **Clipping and floating:** feet are planted in world space (walk), and figures have contact shadows. Wading legs are submerged under the waterline, and the seated pair sits on the log's top edge.
- **Equipment:** the reel sits under the hand and the rod connects to the hand in every rod shot. The line runs from the tip to the float or fish, and the rod bends only with a fish on. The rods in shot 15 rest in a forked stick.
- **Fish:** steelhead anatomy includes adipose, dorsal, pectoral, pelvic, anal and caudal fins, plus a rosy band and cheek and spots on the back and tail. The tail-beat cycle drives swimming. The fish is netted and released without leaving the water (good handling).
- **Continuity:** Cal and Brody are the master likenesses throughout. The strangers use Cal's build with their own colours so they don't read as clones.
- **Cuts:** clean hard cuts on shot boundaries, with no blank or corrupted frames found.

## Score

| Area | Max | Score | Notes |
|---|---|---|---|
| Brand & character | 15 | 14 | Master sprites; logo unchanged on the pack. |
| Visual quality / variety | 25 | 22 | Seven distinct environments, up from one river. Shots 06–09 share one river by design (one fishing day). |
| Animation | 20 | 16 | Hands and arms in the close-ups are simple drawn shapes. The strangers in 14 only sway. Sprites resized during the shot 15 pullback show slight pixel crawl. |
| Story & pacing | 15 | 14 | A real montage, garage to sunset, about 1.5 s per memory with a longer final shot. |
| Audio & pacing | 10 | 8 | Per-shot synthesised effects (garage hum, zipper, engine, wading, swish, drag, net, underwater, rain, leaves, crickets) plus the original cue. |
| Fishing accuracy | 10 | 9 | Float rig and handling correct. The cast is still the stylised overhead stroke. |
| Export | 5 | 5 | Exact 2× of the native 540×960 canvas. |
| **Total** | 100 | **88** | **Just under the 90 target.** |

## What would lift it past 90

These are not done, to avoid open-ended revision:
- A dedicated side-view casting sprite.
- Hand and forearm sprites drawn in the master style for the close-ups.
- A walk-in or cast cycle for the background anglers.
- A pullback in integer zoom steps for shot 15.
