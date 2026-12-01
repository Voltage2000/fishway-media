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

## Animation library v2 (tools/actlib.py) - 2026-12-01
- **Cast cycle** `cast()` / `Angler.cast_and_drift()`: ready (idle) -> load (rod back over the shoulder: brody_cheer / cal_think) -> drive (brody_pump, marks stripped / cal_point) -> follow-through (point), float flies on a looping line and plops; `power` and `dur` express fatigue.
- **Fish on** `Angler.fish_on()`: rod high and bent, tight line; `thrash()` at the fish.
- **Rod**: cork handle, spinning reel, guides, tapered blank, bend; balsa stick float with states air / drift / dip / gone.
- **Lip-sync on any pose** `face_swap(body, talking_pose)`: official face rows copied onto the action pose, aligned on the cap. Use this instead of cutting to talking poses (keeps rods/props in hand).
- **Acting ops** (row removal/offset only, no new colours - `validate_ops()`): slump (fatigue), squash (anticipation), hop (startle), tremble (flinch/cold), bob (breathing).
- **Fish**: `fish_roll` (head-dorsal-tail rise), `fish_shadow`, `envlib.vwake` bolt, `Steelhead.leap`.
- **FX**: sweat, zzz, cold breath, snow on caps, startle lines. **SFX**: whoosh, plop, ratchet, drag, thud.
- **Wading** `RiverWorld.place_wading()`: legs seen through the water + current wrapping the legs.
- Close-ups: use 2x medium shots of the FULL sprite in the scene (never frameless busts - they read as floating heads).

## Environment library v2 (tools/envlib.py RiverWorld options)
horizon / bank_y (composition), water riffle|glassy, bank gravel|grass|snow, far pines|cedars|hills, props (sheet sprites), boulders (half-submerged rocks with foam), weather fog|rain|snow, 5 times of day.
- FW-019 = glassy dawn pool, grass bank, cedars, tree + log. FW-020 = riffle run, gravel bar, boulder seam, wading. Never reuse a composition in consecutive reels.

## Audio
- Master to about -15 LUFS integrated, true peak <= -1.5 dBTP (compressor + loudnorm after render).
