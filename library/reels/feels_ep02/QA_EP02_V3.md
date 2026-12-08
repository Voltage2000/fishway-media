# EP02 V3 QA: "What fishing feels like... when you get skunked."

- **File:** `FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V3.mp4`
- **Format:** 37.0 s, 1080×1920, 30 fps, 47.4 MB (end card extended; see the last section)
- **Loudness:** −16.5 LUFS integrated, LRA 4.9 LU
- **Code:** `reels/feels_ep02/ep02_v3.py`, on the approved final look (`tools/humber.py`) and the shared map (`tools/ontario3.py`)
- **Approval:** owner approved the four final-look previews on 5 Dec 2026, 22:09 (Toronto time)
- **Previous versions kept untouched:** V1, V2 (28 s) and V2.1 (32 s) renders and source files

## Shots

| Time (s) | Shot | Notes |
| --- | --- | --- |
| 0.0–4.0 | Tight arrival | Cal slides his rod out, then talks and nods. Brody opens the tackle box, then fist-pumps. His net is strapped to his pack. No lot layout in frame. Title on screen. |
| 4.0–7.6 | Trail walk | Paved trail through mature woodland. Cal and Brody walk about 1.6 m apart (centre to centre) with animated walk cycles. |
| 7.6–10.0 | The cast | V2.1 cast animation, upstream view. |
| 10.0–11.6 | The drift | Water-level float drift. |
| 11.6–14.6 | Bead change | First-person close-up (V2.1). |
| 14.6–15.9 | Old Mill Bridge | Seen from the natural east bank, midday time-lapse on the water. |
| 15.9–17.2 | Brody wading | Afternoon. |
| 17.2–18.6 | Cal recasts | Golden hour. |
| 18.6–22.6 | Defeat | Face to camera. Brody holds his rod. The net stays on his pack, hoop over the shoulder, never in hand. |
| 22.6–28.6 | Sunset | Cal on a log and Brody on a rock, about 1.7 m apart. A glance and a laugh, slow pull back and rise. Text: "Still a good day." |
| 28.6–32.0 | EP03 teaser | Then the NEXT card: "THE ONE THAT GOT AWAY" and "Follow for the next cast." |

## Checks

- **Frame-difference scan (all 960 frames, cuts excluded):** median change 1.05.
  - Frame 933 (31.1 s): flagged, but it is the designed hard cut from the teaser to the dimmed end card.
  - Frame 368 (12.3 s): flagged, but it is hand motion in the bead close-up.
  - No pops or flicker found elsewhere.
- **Fishing positions:** every angler stands 30–51 m north of the bridge. The weir is estimated at about 95 m, so no one is inside the 23 m no-fishing zone below it. The weir position is an estimate, not a survey. Posted signs on site have not been checked.
- **Landing net:** never used in any shot.
- **Parking:** the lot's geometry is unverified, so the lot never shows in frame.
- **Costs:** no paid generation, no photographic backgrounds.

## Known limits

- Brody's seat rock at sunset is simple and a little boxy.
- The trail walk uses rear views only, since no side-view walk sprites exist.
- Rendering needs about 3.5 GB of memory per process. Two parallel workers ran out of memory twice on this 8 GB machine. Frames resumed safely, so the output is unaffected.

## Hands fix (5 Dec 2026, 23:30)

- **Bead close-up (11.6–14.6 s):** Brody's first-person hands are redrawn with `reels/feels_ep02/fphands.py`.
  - Both yellow jacket sleeves and wrists are visible, so neither hand floats.
  - The back of each hand shows knuckles and nails, and the fingers curl naturally.
  - Each pinch is a bent index finger meeting the thumb. The right hand's thumb is now on its inner side.
  - `fparm.py`, used for Cal's hands in the EP03 teaser, is unchanged.
- **Defeat (18.6–22.6 s):** removed the rod that floated beside Brody. His net stays strapped to his pack.
- **Re-render:** only these 210 frames, then a full re-encode (32.0 s, 45.1 MB).

## Longer end card (5 Dec 2026, 23:40)

- **Runtime:** now 37.0 s (was 32.0 s), 47.4 MB, −16.5 LUFS.
- **28.6–31.1 s:** EP03 footage, unchanged.
- **31.1–37.0 s:** about 5.9 s of end card over the dimmed last teaser frame:
  - "NEXT: THE ONE THAT GOT AWAY" and "Follow for the next cast."
  - The official logo (`library/brand/FISHWAY_logo_official.jpg`, unchanged, scaled only) fades in at 32.4 s.
  - The slogan "LESS SEARCHING. MORE FISHING." and the handle @fishwaygear follow below it, using the same layout and type as the approved EP01 end card.
  - A rolled D-major piano chord plays when the logo lands; room tone holds under the card, and the picture dips softly to dark at the end.
- **Re-render:** only frames 933–1109.

## V3.2 (6 Dec 2026, 00:50; drone end card lengthened to 8 s at 01:00, total 43.8 s): `FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V3_2.mp4`

- **Runtime:** 40.8 s (1,223 frames), 41.9 MB, −16.5 LUFS.
- **Shot length:** shots 00–07 run 25% longer. Each keeps all of its V3 action, then plays on in real time; nothing is slowed down. Each extension carries matching room tone.
- **Removed:** the EP03 teaser and the old logo end card.
- **New end card:** the drone-out over the Humber, 5 s (35.8–40.8 s).
  - The logo fades in at +1.4 s, then "NEXT: THE ONE THAT GOT AWAY" and "Follow for the next cast."
  - "LESS SEARCHING. MORE FISHING." and @fishwaygear follow.
  - A rolled piano chord plays when the logo lands, then a soft fade.
- **Re-render:** only 365 new frames (the shot extensions plus the branded drone shot). Every other frame is reused from V3.
- **Previous versions:** V3 (37 s) and V3.1 (42 s) are kept unchanged.

## Brody's gear fix (6 Dec 2026, 01:20)

- **Problem:** Brody's standing art already includes his net on the pack. The extra scene-drawn net doubled it in the arrival fist-pump and in the defeat shot, with a hoop floating over his head and a handle across his face.
- **Fix:** the extra net is removed from every front-facing Brody pose, including the crouch at the truck. Those shots now use his original art only.
- **Unchanged:** the extra net stays only where his art shows no net: the rear walk and the seated sunset.
- **Re-render:** only the arrival and defeat frames.

## V3.2 fix pass (7 Dec 2026): gear, hands, float rig, rods

Bug-fix only. Same pacing, audio, environments, branding, camera angles and drone end card. Only these scenes were re-rendered:
arrival (0-5 s), trail (5-9.5 s), bead change (14.5-18.25 s), defeat (23.25-28.25 s), sunset and drone (28.25 s to end).
Pre-fix video kept as `FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V3_2_PRE_FIX.mp4`; pre-fix frames in `/tmp/e2/pre_dec7/`.

| Time | Issue | Fix |
|---|---|---|
| 5-9 s | Brody's net and rod bundle tore away from the pack while walking, and a yellow strip flickered at his neck | Walk rig's separate pack and gear springs fused into the body for EP02 only (`_rigid_pack`); 1 px shoulder/hip/hem shears switched off for Brody. `tools/walkrig.py` unchanged |
| 14-18 s | Thin hands for Brody; bare line with no rig | `fphands.hand(..., husky=1.35)`: broader palms, thicker stubbier fingers, wider cuffs. Full float rig drawn: mainline, FISHWAY stick float, 3 split shots, two-way barrel swivel, clear leader, bait hook at the tag end |
| 23-27 s | Brody's net cut flat at the left edge; Cal's rod floating beside him | `brody_net_fix.py` completes the net from the matching think pose (canvas widened both sides; canonical PNGs untouched). Cal holds the rod in his left hand in every pose, butt below the fist, fingers drawn back over the grip so it sits in front of the body |
| 28 s-end | Cal's rod line ran from the log across his body to his head | Rod now propped beside the log to his right, tip out over the water, drawn behind him; same in the drone frames |
| 0-5 s (caught) | Cal's rod vanished when he switched from idle to talking/nodding | Same held-rod helper, rod stays in hand through all three poses |

Checks: every re-rendered frame scanned for frame-to-frame jumps (only spikes are the planned pose changes at 2.4 s, 25.0 s and 26.25 s); contact sheets and close crops of Brody's pack across a full stride, Cal's grip in all poses, the rig and the sunset/drone rod reviewed. Local render, no paid credits.
