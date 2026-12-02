# FISHWAY: "Exactly what you needed" (source)

- `graphic.py` builds `FISHWAY_EXACTLY_WHAT_YOU_NEEDED_GRAPHIC.png`, the 1720×2480 cream print. Its corners are transparent, so you can reuse it anywhere.
  - The wording sits in `COPY_TOP` and `COPY_BOTTOM` at the top of the file. It's the approved text, so don't change it.
  - The colours are also at the top of the file.
  - The FISHWAY wordmark is cropped, untouched, from `library/brand/FISHWAY_logo_official.jpg`.
- `exactly.py` builds the reel (8.0 s seamless loop):
  - the pixel background at 270×480, scaled up 4× exactly
  - Brody, using the official `brody_idle` sprite unaltered, sitting in the bank grass with his rod resting beside him
  - the card laid on top
  - the audio: original piano and pad music plus river sound, both looping cleanly.

  It outputs FINAL, NO_MUSIC and COVER into `out/`, and the music and river tracks into `stems/`.
- Requirements: the fishway-media repo's `tools/` folder (pixelstudio, envlib, actlib), plus `reels/dream_rod/audio.py` for the synth helpers (a copy is included here), plus ffmpeg.
- To match the delivered loudness, master after rendering with: `loudnorm=I=-16:TP=-2.5`.

## V2 (final revision)
- `graphic_v2.py` -> transparent foreground PNG (cream type + line steelhead + line river, official wordmark keyed from the logo). Edit `LAYOUT` to move elements, `LINE` for stroke weight.
- `exactly_v2.py` -> FINAL_V2 (music + river), NO_MUSIC_V2 (river only), NO_AUDIO_V2 (no audio track), COVER_V2. Scene, characters, music and river come unchanged from `exactly.py`; `DARKEN` sets the soft background dimming behind the graphic.

## V3 (simplified, no characters)
- `graphic_v3.py` -> transparent foreground: Inter Bold 48 px, tight tracking, LINE 7 px for every drawing; steelhead from a smooth body profile; round river emblem. Edit `LAYOUT`, `LINE`, `TEXT_PX`, `TRACK`.
- `exactly_v3.py` -> FINAL_V3 / NO_MUSIC_V3 / NO_AUDIO_V3 / COVER_V3. Muted dusk palette (`dusk_muted`), hardwood canopy + pines (no mountains), mist, grass sway, fireflies; `DARKEN` = uniform dimming. Music and river ambience are the same as v1/v2.

## V4
- `graphic_v4.py`: V3 type + steelhead, open line landscape (mountains, sun, trees, river, two birds).
- `exactly_v4.py`: V3 scene with a warmer sunset aura (`GLOW_X`, glow strength), soft distant mountains, two gliding birds; `DARKEN` 0.88.

## V5
- `graphic_v5.py`: V4 graphic with colour fills (palette in `PAL`) under the same cream lines.
- `exactly_v5.py`: V4 reel with the V5 graphic.

## V6
- `exactly_v6.py`: V5 at 20 s (DUR). Video is streamed (not held in memory), audio muxed on after.
