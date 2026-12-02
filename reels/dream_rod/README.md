# FISHWAY — "Finally got my dream rod" (source)

12 s loop, 1080×1920, 30 fps. A dark-mode iMessage thread between Cal and Brody. The punchline is an 8 s voice note: river, centerpin clicks, then the reel taking off.

## Files
- `dream_rod.py`: builds the screen and renders everything. Copy, timings, colours and sizes are in the CONFIG block at the top.
- `audio.py`: all audio, made from scratch (no samples, so nothing to license). It contains these parts:
  - `river()`
  - `centerpin()`, the pawl clicks plus the drum's whirr. Its speed over time is set by `rate_curve()`.
  - `hookset()`
  - `music()`, an original progression: D, A, Bm, G at 84 bpm.
  - `phone_mic()`
  - `reel_mix()`
- `assets/rod_photo.jpg`: Cal's photo. It was AI-generated with the owner's approval. To use a real photo instead, swap the file and re-run.
- `stems/`: river, centerpin, hookset and music as separate tracks, plus the voice note with and without music.
- `out/`: `FISHWAY_DREAM_ROD_FINAL.mp4`, `FISHWAY_DREAM_ROD_NO_MUSIC.mp4`, `FISHWAY_DREAM_ROD_COVER.jpg` and `spec.json`.

## Re-render
```
python3 dream_rod.py            # full render: both MP4s, the cover and the stems
python3 dream_rod.py --preview  # quick half-size check
```
Requires Python 3, numpy, scipy, Pillow, ffmpeg, the Inter font and Noto Color Emoji.

The waveform bars come from the voice note's actual loudness (`bars_from_audio`). If you change the audio, the bars update to match.
