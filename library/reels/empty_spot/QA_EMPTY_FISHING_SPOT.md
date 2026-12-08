# FISHWAY | The Empty Fishing Spot: QA (7 Dec 2026)

11.4 s, 1080x1920, 30 fps. Hook on screen from frame 1: "When you get to your fishing spot / and nobody's there".

Files
- `FISHWAY_EMPTY_FISHING_SPOT_NO_MUSIC.mp4`: river ambience + soft stomps on Brody's steps. Add "I Must Apologise" (PinkPantheress) in Instagram; the licensed track is not baked in.
- `FISHWAY_EMPTY_FISHING_SPOT_NO_AUDIO.mp4`: silent, for using the song at full volume.
- `FISHWAY_EMPTY_FISHING_SPOT_COVER.png`: frame at 4.2 s.
- Code: `reels/empty_spot/empty_spot.py` (rig test: `rigtest.py`).

Timeline: 0-2 s Brody looks left, then right; Cal holds his rod. 2-3 s react face + exclamation, anticipation crouch.
3-10.75 s dance, one step per beat at 158 BPM (the song's 79 BPM in double time): 8 dance-sheet poses x 2, feet swapped the second time round. 9-10.1 s Cal's head slides away; 9.75 s eyes shut, flat mouth, sweat drop. 10.75-11.4 s both settle back to the opening frame (last-to-first frame difference 0.37/255, seamless loop).

Character integrity: only canonical Master Sprite Sheet V2 sprites are drawn. The dance sheet was used for choreography only; its off-model details (dark cap on Brody, olive hoodie and backpack on Cal) are not used. Brody's legs are cut from brody_idle and bent per frame (squat, knees out, steps, lifts, hop; boots never squashed); his upper body is the matching canonical pose (laugh/cheer/pump/point), rotated at the hip, head tilted at the neck; all at 1x then 2x nearest, so one pixel density throughout. Cal holds the rod in front of his body, fingers over the grip.

Checks: frame-to-frame diff over all 342 frames (median 0.75; peaks are the planned beat snaps); contact sheet of the dance every 6 frames; 1080p crops of Brody on several beats (no seams or stray pixels after removing leftover trouser outline bits and filling the cloth behind the idle hands) and Cal before/during/after the head turn. Environment: existing Humber River world, autumn palette swapped in at runtime, golden hour, no other people. Local render, no paid credits.
