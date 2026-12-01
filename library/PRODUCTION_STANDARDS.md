# FISHWAY production standards (persistent - read before every reel)

## Visual rules
- One canvas: 270x480 game pixels, upscaled exactly 4x. Scene, sprites and text share that grid.
- Characters come only from `library/characters/sprites` (cut from Master Sprite Sheet V2) and
  `library/characters/anim` (frames generated from those sprites by `tools/animlib.py`). Never redraw
  them. Never non-integer scale them. New frames must pass `animlib.validate`: no new colours, upper body unchanged.
- Environments come from `tools/envlib.py` (RiverWorld: dawn / day / dusk / night / snow): layered depth,
  broken river reflections, current seam, light rays, mist, rim light and cast shadows, swaying foreground
  framing (wide shots only).
- Props: `envlib.fishing()` rod rig (casts, drift, hooked mode), `Steelhead` leap, `vwake`, `birds`, `ring`.
- Text: large subtitles on dark plates (`pixelstudio.subtitle`). Keep them off faces and the tree line.
  Official logo on the end card, unmodified.

## Story rules
- Frame 1 must give a reason to keep watching: open on the payoff or the chaos, then rewind if needed.
- Every reel needs an opening, a progression and a payoff. Rotate formats: dialogue comedy, time-lapse
  cinematic, educational, visual comedy, environmental storytelling. Never the same format twice in a row.
- Dialogue uses the established ElevenLabs voices (Cal QZ1okeFI43NQd6lXAzQ5, Brody ynYBwkkizwpjJAinb0br),
  with subtitles for muted viewing.
- Fishing must be plausible. Spooked fish bolt (wakes), they don't leap. Hooked steelhead jump.
  Say "river", and show a current.

## QA gate (every reel)
1. Storyboard in the script header. 2. `--preview` render and inspect. 3. Full render.
4. Extract 12+ frames across the whole video and inspect at full size.
5. **Independent critical review** (separate agent, sees only frames plus the EP02/EP03 reference sheet,
   asked to find reasons not to publish, from a first-time viewer's point of view).
6. Fix the must-fix list. 7. Validate the export: 1080x1920, 30 fps, H.264/AAC, no black frames, peak below -0.5 dB.
Publish only at 90+ on the independent review with no major defect. Below that, save as a draft.

## Known gaps (as of Dec 1)
- No cast-loop, turn or crouch frames yet. Expressions are limited to the sheet's five per character
  (there is no annoyed Cal).
- Close-ups: the sheet's expression crops end in hard edges. They need proper bust framing, or new
  bust art built from the portraits.

## Character voices (locked)
- **Brody:** custom-designed ElevenLabs voice "Brody" (voice_id `0wN5Myv5laLNGlDoK3At`), picked by owner 2026-12-01. Brief: big bearded Canadian outdoorsman, 30s, very deep, husky, chesty, a little raspy; warm, loud, goofy. Model eleven_v4 with inline tags. Old-voice takes kept in `library/voices/superseded/`.
