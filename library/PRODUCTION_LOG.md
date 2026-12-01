# FISHWAY production log

## 2026-12-01 - Pipeline audit (publishing paused)

**Benchmark:** After Dark EP02 V6 and EP03 "Don't React" (library/episodes/after_dark).
What makes them look professional:
- Characters are transparent sprites composited into the scene, standing on the ground with shadows.
- One consistent, coarse pixel grid for everything (scene, characters, text), plus a subtle dither texture.
- Lighting and atmosphere: limited palette, headlamp glow, light beams, fog, vignette.
- Shot language: wide establishing shots, punch-ins to faces, cuts on story beats.
- Minimal text: small pixel-font dialogue that types on, with the speaker's name above.
- Logo end card with the series title.

**Root causes of the low quality in today's auto-made reels (FW-012 to FW-018):**
1. Programmer art: scenes drawn from raw rectangles and lines, not the approved art style.
2. Sprites pasted as rectangles cut from the poster, with the poster's grid background visible around them.
3. Mixed pixel densities: sprites at 3x next to scenes at 6x, next to smooth vector fonts.
4. No animation beyond a 1-2 px bob; no camera language (no establishing shot, no punch-ins).
5. Text-heavy layouts that read as slides or UI mock-ups, not scenes.
6. QC was technical (it renders, it has audio) plus a few frame samples, with no scorecard.

**Actions:** pause publishing; rebuild a shared pipeline (alpha-keyed sprites, one low-res canvas with
integer upscaling, layered lit environments, pixel-font typed dialogue, eased camera moves, texture pass);
storyboard and low-res preview before the full render; weighted QC scorecard with frame evidence;
minimum 90/100 to publish.

**Status of today's reels:** FW-012 (Drift 46), FW-013, FW-015 to FW-018 and the Part 4 teaser are held as
drafts and will not be published in their current form. FW-011 and After Dark EP03 were published.

## 2026-12-01 - Benchmark: FW-019 "Shhh." (new pipeline)

**Implemented improvements**
- `tools/extract_sprites.py`: 46 transparent sprites cut from Master Sprite Sheet V2 (background keyed out, fringe and specks removed, art untouched) -> `library/characters/sprites/`.
- `tools/pixelstudio.py`: one 270x480 canvas upscaled exactly 4x; eased camera with integer 2x punch-ins; dithered skies; RPG dialogue boxes with sheet portraits and typed pixel text; vignette + dither finishing pass; low-res `--preview` mode; audio helpers (per-speaker dialogue blips, river, birds, splashes).
- Workflow: storyboard in script header -> low-res preview -> inspect -> full render -> full-res frame inspection -> fix -> validate.

**Defects found and fixed during QC:** hard-edged mist and shimmer bars; smeared rock sprite; sun glow showing through trees like a lamp; regular reflection stripes; Cal and Brody clipped by frame edges; rock remnants at the tree-line base; specks on Cal's react pose (swapped for idle).

**Scorecard (from full-res frames at 0.5, 2.6, 4.3, 5.7, 7.0, 9.0, 10.9, 13.3, 15.6 s)**

| Category | Weight | Score | Evidence |
|---|---|---|---|
| Visual quality | 25 | 20 | Consistent grid, dawn grading, soft mist, clean UI. Weaker: flat dark foreground, simple sun disc. |
| Animation & movement | 20 | 13 | Camera pan/push-ins, breathing, ripples, splashes, birds, reeds. **Gap:** characters change pose by cuts; no walk/turn in-betweens exist in the sheet. |
| Storytelling & engagement | 15 | 12 | Clear setup -> interruption -> deadpan -> whispered payoff. Quiet opening risks early skips. |
| Brand & character consistency | 15 | 14 | Exact sheet sprites and portraits, official logo unmodified, brand tagline. |
| Audio & pacing | 10 | 8 | Original river/birds, distinct speaker blips, silence beat; peak -1.1 dB. |
| Fishing accuracy | 10 | 9 | Fish rising at first light and spooking from noise on the bank is realistic. |
| Technical export | 5 | 5 | 1080x1920, 30 fps, H.264/AAC, no black frames, no clipping. |
| **Total** | 100 | **81** | Below the 90 publishing bar: held for owner review, not published. |

**What closes the gap to 90+:** real in-between animation frames (walk, turn, cast, reel-in). The handoff notes say the editable EP01 character layers and EP02 monster animation live in an older workspace that this one cannot reach.

## 2026-12-01 (afternoon) - Pipeline v2 + benchmarks FW-019 v2 / FW-020

**Built:** animation library (`tools/animlib.py`: validated 4-frame walk cycles for Cal and Brody); sprite
extraction v3 (blue-tint keying, full-width cells so wide poses aren't sliced, border-line filter, frameless
busts); environment library (`tools/envlib.py`: 5 times of day, painted depth, river reflections, current
seam, rays, mist, rim light, shadows, foreground sway, steelhead leap, wakes, flock, rod rig with hooked mode);
voice workflow (ElevenLabs generation -> GitHub download -> `library/voices/`, syllable-synced talk poses and
lip-sync); large plated subtitles.

**Independent review scores:** round 1 - FW-019 58, FW-020 52; round 2 - FW-019 61, FW-020 62. Both FIX FIRST.
Neither is published.
- Fixed between rounds: Brody clipping (crop bug at source), missing rod at the hook-up, tiny subtitles,
  invisible wakes and birds, flat hook (FW-020 now opens on the payoff).
- Still open: close-up framing regression (floating heads, crop edges); Cal's rod line not reaching the water
  when he faces left; Cal's smirk hidden because the voice runs to the end of the shot; Cal smiling during the
  shout (no annoyed expression exists); no visible casting loop; snow section still flat.
