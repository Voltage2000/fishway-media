# FISHWAY | The Empty Fishing Spot V2: QA (8 Dec 2026)

**Files** (library/reels/empty_spot/)
- `FISHWAY_EMPTY_FISHING_SPOT_V2_NO_MUSIC.mp4`: 1080x1920, 30 fps, 14.5 s, H.264, river ambience + footsteps/stomps, no music.
- `FISHWAY_EMPTY_FISHING_SPOT_V2_60FPS_NO_MUSIC.mp4`: genuine 60 fps (870 separately rendered frames; the 30 fps file is every other one of these).
- `FISHWAY_EMPTY_FISHING_SPOT_V2_ANIMATION_ASSETS.zip`: transparent 1x PNG sequences at 60 fps: Brody's 16-step dance (365 frames), Cal idle-alive / unimpressed / head shake / front walk (486 frames).
- `FISHWAY_EMPTY_FISHING_SPOT_V2_BRODY_DANCE_SHEET.png`, `..._V2_COVER.png`.
- Source: `reels/empty_spot/empty_spot_v2.py` (shots), `brody_dance.py` (dance rig + choreography), `cal_rig.py` (Cal rig + expressions), `empty_spot_v2_env.py` (autumn palette).

**Dance timestamps (for slowing down in the edit)**
| Brody dancing | From | To |
|---|---|---|
| First step (whole routine runs continuously from here) | 5.50 s | 14.50 s (end) |
| On screen: medium shot (push-in) | 5.50 s | 8.50 s |
| Background of Cal's close-up | 8.50 s | 10.00 s |
| Hero low-angle shot (push-in) | 10.00 s | 12.50 s |
| Wide ending, Cal walks off | 12.50 s | 14.50 s |
Steps fall on an even 0.38 s grid (158 BPM); this is not synced to any particular excerpt of the song.

**Shots**: 0-2.5 rear 3/4 tracking walk to the river; 2.5-4.0 wide over the empty river, each looks around; 4.0-5.0 Brody close-up push-in (neutral -> eyes wide + grin -> turns to Cal); 5.0-5.5 Cal close-up, small smile + nod; 5.5-8.5 dance, medium push-in (Cal watching, smile fades); 8.5-10.0 Cal close-up: flat mouth, brows down, half-lidded, eyes shut + head shake, breathing and blinks throughout, Brody dancing behind him; 10.0-12.5 low-angle hero push-in with foreground grass; 12.5-14.5 wide: Cal walks toward the water, stops, looks back, shakes his head, keeps going; Brody keeps dancing.

**Method**: no paid calls, no PixelLab, no video generation, no new engine. World = existing Humber River environment (autumn palette swapped at runtime). Rear shots = the existing WalkRig walk/idle cycles (EP02 rigid-pack fix, so Brody's net and rods stay attached). Front shots and close-ups = canonical Master Sprite Sheet V2 sprites through the new rigs, rendered closer (scale set by real camera distance; push-ins are real camera dollies with background parallax), never an enlargement of the finished video. Fractional push-in scales use nearest upscaling then a box filter, so pixels stay square and do not crawl.

**Checks run**: contact sheet of the full film every 15 frames; 1080p crops of every shot; frame-to-frame difference over all 870 frames: 0 duplicate frames; the largest jumps are the planned cuts and the expression swaps in the close-ups. Rod in Cal's hand in every front shot (fingers over the grip), Brody's pack/net/rods are part of his canonical art in every frame (no overlay, no duplicates). 30 fps file verified to be the even 60 fps frames.

**Self-assessed quality: 87/100** (below the 90 target). Strongest: the close-ups, the dance and the hero shot. Weakest:
1. Cal's front walk at the end is simple (leg lifts + body bob, no arm swing) and his look-back is a small head turn.
2. In the discovery wide the two stand quite close to the camera, so it reads as medium-wide.
3. The hero shot's foreground grass uses the large flat env_grass/env_bush sprites.
4. The camera stays the same height during the push-ins: no pitch or tilt, because the engine has none.
