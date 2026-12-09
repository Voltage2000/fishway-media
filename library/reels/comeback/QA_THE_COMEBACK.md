# FISHWAY | The Comeback - QA

Files: `FISHWAY_THE_COMEBACK_NO_MUSIC.mp4` (1080x1920, 30 fps, 11.5 s), `FISHWAY_THE_COMEBACK_60FPS_NO_MUSIC.mp4` (genuine 60 fps: every frame rendered), cover PNG. Light foley only (receive pop, laces, cap, rod click, footsteps); no music, no dialogue, no logo. Source: `reels/comeback/comeback.py`.

Timing: 0.25 typing dots, 1.0 Cal's message, 2.0 video message slides in, 2.5 plays. A bench 2.5-4.4, B laces 4.4-5.9, C cap 5.9-7.4, D rod 7.4-8.9, E walk to the open door 8.9-11.5.

Checks done: stills of every shot at 1080p, 30-frame contact sheet of the full 30 fps file, frame-diff scan (only the 4 hard cuts jump; holds at 4.47, 7.43 and 8.93-9.03 are intentional beats). Brody is only canonical Master Sprite Sheet V2 pixels (idle sprite, legs, forearm+fist pieces, rear walk rig); hand-drawn additions are sleeves, laces, cap lift, rod and sets.

Known limits:
- No reference reel arrived with the brief, so timing is modelled on the usual "text -> dramatic prep montage" meme format, not copied from the Overwatch reel. Cuts land on fixed times; re-time in Edits to the audio.
- Brody already carries his pack (with rod tips) in shot A because that is the canonical sprite; the rod he grabs in D reads as "the legendary rod".
- Close-ups (B, C, D) use sleeves drawn as flat-shaded quads; they read at phone size but are simpler than the sprite's own shading.
- Shot D is dark and the rod is thin; the glint helps but it is the weakest shot.

Honest score: 84/100 (below the 90 target; see limits above).

## MJ version (owner request, 2026-12-09)
`FISHWAY_THE_COMEBACK_MJ_NO_MUSIC.mp4` (30 fps), `_MJ_60FPS_NO_MUSIC.mp4`, `_MJ_NO_AUDIO.mp4`, `_MJ_COVER.png`; code `reels/comeback/comeback_mj.py`.
Same iMessage screen and timing; the video is the owner-supplied Michael Jordan bench photo with four cuts: wide push-in (2.5-5.0), hands and cup close-up (5.0-6.8), bowed-head close-up (6.8-8.6), wide push-in to the end (8.6-11.5). Sound: message pop + send swoosh only.
Rights: the photo and Jordan's likeness are third-party; owner chose to use them on the brand account and accepted the risk. Close-ups are about 2.5x upscales of a 700x875 photo, so they are slightly soft.
