# QA and glitch-correction report: FISHWAY *What Fishing Feels Like* EP02 V2 ("…when you get skunked.")

**Honest self-score: 87 / 100.** This is still below the 90 needed to publish. The reasons are under "Known remaining issues".

V1 has not been changed. V2 is exported separately, and $0 was spent (all procedural code plus the existing Master Sprite Sheet V2 art).

## Deliverables
| File | Notes |
|---|---|
| `FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V2.mp4` | 28.0 s, 1080×1920, 30 fps, 840 frames, H.264 + AAC, -16.6 LUFS, music-free, no dialogue |
| `EP02_V2_CONTACT_SHEET.png` | One frame per shot |
| `FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V2_COVER.png` | Title frame at 1.8 s |
| `../feels_ep03/FISHWAY_EP03_TEASER_FOOTAGE_V2.mp4` | Standalone teaser, 2.6 s. Its loudness is -23 LUFS on its own; inside EP02 it is normalised. |
| `qa_v2_frames/all_00–13.png`, `frame_diffs.json` | All 840 frames in 14 sheets, plus a frame-to-frame difference log |
| `source_v2/` | `ep02_v2.py`, `teaser_v2.py`, `ontario.py`, `fparm.py` |
| `library/environments/ontario/` | Reusable Toronto/Ontario environment pieces (see below) |

## Location: Humber River at Old Mill, Toronto
Every shot is on one stretch of the river, looking upstream toward the Old Mill Bridge. The geography stays the same throughout:
- The river flows south, toward the camera.
- The paved park trail is on the east side.
- The Old Mill (Tudor Revival) is on the west bank.
- A weir is visible through the arches.
- The sun rises on the east (right) and sets on the west (left).

**What the references confirmed (text sources):**
- Old Mill Bridge (1916): a concrete arch bridge with stone facing, **3 main spans**, closed spandrel, stone railings (historicbridges.org; hikingthegta.com).
- The Old Mill is a Tudor Revival hotel and restaurant beside the river (ACO Toronto; Wikipedia).
- A weir about 1.5 m high sits just upstream of the bridge, where salmon jump each fall (Destination Ontario; Streets of Toronto).
- A paved trail runs through Étienne Brûlé Park, with large oaks on the east bank (City of Toronto Discovery Walk).

**What I could NOT verify:** My tools return text only, so I couldn't look at any photographs myself. These details are stylised approximations:
- stone colour and coursing
- arch profile and the spacing of the piers
- the Old Mill's massing and window layout
- tree species on that exact bank

None of these are claimed as accurate. Before publishing, please compare against your own photos.

**Fishing access and rules (checked Dec 2026):**
- The Ontario Zone 16 summary lists "Humber River – City of Toronto, between Eglinton Avenue and Lake Ontario" as **open all year** for Atlantic salmon, brown trout, Pacific salmon and rainbow trout, with zone-wide limits.
- Toronto Municipal Code §608-38 allows fishing in parks unless a sign says otherwise.
- The provincial page does not mention the Old Mill dam. I could not check on-site signs near the weir, so the fishing in the video is set downstream of the bridge, away from the weir.

## Defects fixed (V1 → V2)
| # | V1 timestamp | Defect | Cause | Correction |
|---|---|---|---|---|
| 1 | 18.6–24.6 | Pair seated shoulder to shoulder; read as romantic | Seated sprites about 0.8 m apart between centres, with overlapping outlines | Cal sits on a driftwood log and Brody on a boulder, 1.4 m apart between centres (about 0.8–1 m of gravel between their bodies). Their postures are independent and both face the river. Gear sits beside them (Cal's rod along the log, tackle box at his feet, Brody's net against his rock, Brody's rod propped). They glance at each other and laugh briefly, with no contact. |
| 2 | 7.0–10.2 | Very long rectangular arms in the bead close-up | `hand_lr` drew straight bars from the top edge | New `tools/fparm.py`: two-bone arms (upper arm and forearm) with fixed lengths, so they never stretch. Elbows bend naturally; sleeves taper with creases; cuffs, wrists and hands have grips (pinch, open, fist, rod). The hand is placed so the fingertips land on the target. Arms enter from the lower corners, as in a real first-person view. |
| 3 | 24.6–27.1 | Teaser: bar arms, line leaving from the tip only, blob trees | Placeholder close-up | `teaser_v2.py`, set in the same Humber scene: fists close around the cork grips; the reel hangs below with the spool turning under drag; the line runs from the spool through every guide to the tip. The rod loads, bucks, goes slack and springs back with damping. Cut at 2.5 s. |
| 4 | 5.4–7.0, 13.1–14.6 | Geometric light shafts and white rectangles on the water | Shadow sweep and streak overlay | Removed. New water: ripples run across the current; reflections are broken up by ripples; glints are small and only appear beyond 6 m. |
| 5 | 3.5–5.4 | Stick-figure side caster with a blocky face patch | New rig was too thin | Replaced with the breakout Reel's rear three-quarter wading rig (sprite-sheet Cal, articulated casting arm). |
| 6 | 13.1–14.6 | Oversized Brody pasted bottom-left; fat rod; giant float | 3× close-up sprite on a world background | Replaced with a side-tracking shot of Brody wading, at world scale, with foreground grass. |
| 7 | 0–3.5, 10.2–11.7, 14.6–18.6 | Three near-identical front-facing compositions; grey water strip with white flecks | One flat bank set reused | Only one front-facing beat remains (the defeat). Other angles: rear walking, rear three-quarter, water level, first person, high wide, side-track, golden-hour recast, seated rear with a crane move. |
| 8 | 15–16 | Empty net barely visible | Thin ring in front of foliage | Backlit mesh and hoop, readable against the bridge and gravel |
| 9 | 18.6–24.6 | Over-simple sunset terrain (flat ridges, ribbon river) | 2D vista layers | Real-location valley: wooded walls, the three-arch bridge with weir and reflections, the Old Mill on the west bank |
| 10 | 11.0 | Two lines running from Cal's rod into the foreground | Line target drawn in screen space | The line runs from the rod tip to the float in world coordinates |
| 11 | 16.0–18.6 | Cal mirrored, so his hip pack switched sides | `flip` used for the point pose | The pose is no longer mirrored |

## Defects found in V2 during inspection and fixed before export
| Timestamp | Defect | Cause | Correction |
|---|---|---|---|
| 18.6–24.6 | Horizontal seam line across the gravel | Hard switch between ground detail levels | Detail levels cross-fade over a depth band |
| 0–3.6, 11.9–13.2, 18.6–24.6 | Gravel and water shimmer while the camera moves (frame-difference median 10–12) | Textures sampled finer than the screen pixels | Detail now follows the pixel footprint, and the maps are slightly softened. Medians fell to 3.5–4. The 9.0 in the side-track is real parallax, which I checked frame by frame. |
| 4.2–4.6, 12.2 | Pale geometric shapes in the near water | Distant-slope reflection layer showing at close range | Near water reflects only the sky; far reflections fade in from 4–8 m |
| 4.2–4.6 | Large white glint blocks close to the camera | Ripple map magnified | Glints only beyond 6 m; finer threshold |
| all water | Vertical streaks | Ripple noise oriented the wrong way | Ripples now run across the flow |
| 4.9, 12.5, 14.0 | Character partly or fully off-screen | Camera blocking | Cameras re-blocked (checked in stills) |
| 9.5–10.1 | Reaching the top-right compartment turned the forearm into a vertical bar, and the arm solution jumped | Target nearly in line with the shoulder | Chartreuse moved to the middle row; shoulder moved |
| teaser | Rod not inside the fist; reel hidden under the forearm | Wrist target not solved | Hand solved onto the grip; reel and guides moved to the visible underside |

## How it was inspected
- **All 840 frames** were rendered to thumbnails and reviewed in 14 contact sheets (`qa_v2_frames/`).
- About 40 frames were checked at full resolution: every scene transition, the start, middle and end of each shot, and each flagged spike.
- Automated frame-to-frame differences were checked on all 839 frame pairs, flagging any jump within a shot above 3× that shot's median:
  - **Intentional:**
    - frame 326 (10.87 s): time-lapse jump
    - frames 762–813 (25.4–27.1 s): rod bucking, then the dimmed hold for the NEXT card
  - **Hand motion:** frames 243, 248 and 300 (8.1, 8.27 and 10.0 s), where the hand moves fast and switches grip
  - **Pose swaps (see below):** frames 489 and 528 (16.3 and 17.6 s), front-sprite pose changes
- **Text:** the title, "Still a good day." and "NEXT: THE ONE THAT GOT AWAY / Follow for the next cast." are 27/21 px with stepped shadows, inside the safe area, and readable in the stills.
- **Likeness:** Cal and Brody's bodies come from the existing Master Sprite Sheet V2 rigs, and the pixels are not redrawn. The first-person hands and sleeves are new drawings in their jacket colours; they are not on the sprite sheet.
- **Not done:** I couldn't watch playback at normal or half speed in this environment, and I couldn't listen to the audio. Audio was checked by measurement only (loudness -16.6 LUFS, loudness range 4.5 LU). **Please watch it once on a phone before approving.**

## Known remaining issues (why 87, not 90+)
- **−4 Defeat-beat pose swaps:** the front-facing poses switch between single frames at 16.3 and 17.6 s. The limbs don't move between poses.
- **−3 First-person hands are stylised:** fingers are rounded capsules. Elbows are mostly just off-frame, so the articulation shows mainly in the forearm angle and wrist. A wide reach can still make the forearm look like a long band.
- **−2 Ground texture vs sprites:** the gravel is slightly soft and painterly close to the camera, while the character sprites are crisp.
- **−2 Landmark accuracy is unverified:** bridge, inn and vegetation details are approximations (no photos could be viewed).
- **−2 Sunset framing:** the lower third is gravel, and the pair end up small as the camera pulls back. Laughter is shown only by small bounces and head turns.

## Reusable Toronto/Ontario assets
- `tools/ontario.py`: Humber-at-Old-Mill world for any camera and six times of day. It includes valley walls, the riverbed and gravel bars, the paved trail, water with reflections, the weir, the three-arch bridge, the Tudor Revival inn, and Ontario trees (willow, oak, plus the existing maple, birch and pine).
- `tools/fparm.py`: articulated first-person arms for any future close-up.
- `library/environments/ontario/`: PNG previews (bridge face, inn by day and lit, willows, oaks, and the location at dawn, morning, midday, afternoon, golden hour and sunset).

---

# Addendum: V2.1 (32 s), opening with the drive-in and set-up at the tailgate

You chose to extend rather than trim. V2.1 is V2 with a 4 s opening added in front; every V2 shot is unchanged and simply starts 4 s later. The 28 s V2 render is kept.

| File | Notes |
|---|---|
| `FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V2_1.mp4` | 32.0 s, 960 frames, 1080×1920, 30 fps, -16.6 LUFS, music-free |
| `EP02_V2_1_CONTACT_SHEET.png`, `FISHWAY_WHAT_FISHING_FEELS_LIKE_EP02_V2_1_COVER.png` | 12-frame sheet; the cover is the tailgate frame at 2.9 s |
| `qa_v2_1_frames/all_00–15.png`, `frame_diffs.json` | All 960 frames reviewed in 16 sheets, plus the difference log |

**New shots**
- **0.0–2.0 s, drive-in at dawn.** A chase camera follows the pickup up the park access road, with the stone bridge visible at the far end of the valley. The truck swings left into the trailhead lot and rolls into a stall: brake lights, exhaust in the cold air, the crew visible through the rear glass. The title starts here.
- **2.0–4.0 s, gearing up.** A slow push-in at the tailgate. Cal has his rod rigged with the float and turns to talk, then nods. Brody has his tackle box open on the asphalt, then fist-pumps. The title fades out at 3.9 s.
- **4.0 s onward:** the trail walk now begins at the curb where the trail leaves the lot, so the drive, set-up and walk link into one continuous route.

**Location note:** the park is at 10 Catherine St and offers free parking, but I could not confirm where the lot sits relative to the bridge. The lot and access road are therefore shown as a generic trailhead lot on the east side, south of the fishing stretch. Painted stalls and curbs are stylised. This is not a claim about the real layout.

**Defects found and fixed in the new shots**
- Exhaust puffs and the truck's shadow rendered as opaque blobs. PIL replaces pixels instead of blending when drawing semi-transparent shapes on an RGBA image. Fixed with a blending draw helper, which also corrects the soft contact shadows under the characters and at the sunset seats.
- Adding the southern trees reshuffled the whole forest and hid the bridge in the trail walk. Fixed by giving the new stretch its own tree generator, so the river shots keep their V2 layout exactly.
- A hard grass rectangle at the lot corner. Fixed with a curb along the lot edge.

**Frame-difference check:**
- The drive-in median is 10.8, from real camera motion at driving speed through the trees; I checked the sheets and saw no flicker.
- The tailgate shot shows no spikes.
- The remaining spikes are the same as in V2, each shifted by +4 s.

**Score: still 87/100.** The opening works and links the route together, but it adds a second face-to-camera beat. The pose changes at the tailgate (Cal idle → talk → nod, Brody box → fist-pump) are single-frame swaps, the same weakness as in the defeat beat.
