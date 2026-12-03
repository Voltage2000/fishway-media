# FISHWAY animation system: POC 01

**Goal:** keep the FISHWAY pixel art, but move it like a third-person game cinematic.

1. **One 3D world, one camera.** Everything is placed in metres: X runs across the trail, Z runs down it.
   - A pinhole camera at 2.4 m height follows Cal and Brody 3.7 m behind them, at walking speed.
   - The ground, trees, ferns, feet, rod tip and shadows all use the same projection. So scale, parallax and contact all agree, and nothing slides relative to anything else.
2. **Ground.** A painted top-down trail map: dirt, roots, stones, needles, moss and dappled sun.
   - It is drawn scanline by scanline in perspective, with a 120 px/m map up close and mip-mapped coarser maps into the distance.
   - It is then dithered back to pixel-art tones, and flows toward the camera at exactly the walking speed.
3. **Trees.** Pixel-art master sprites (bark trunk, pine/spruce/broadleaf crown) placed at world positions, several rows deep.
   - Each is scaled by distance, depth sorted, and fogged with distance.
   - Near trunks slide past the frame edges; far ones converge on the sunlit end of the trail.
4. **Ferns.** Drawn as geometry at native resolution every frame, so they stay crisp as they pass the camera.
5. **Characters: tools/walkrig.py.** Rear-view sprites are split into torso/head, legs, arms and Brody's backpack.
   - **Feet:** each foot follows a real 3D path. The planted foot stays fixed on the ground while the body travels over it; the swinging foot lifts and moves ahead.
   - **Legs:** seen from behind, the further foot sits higher on screen, so each leg is re-stretched (whole rows repeated or dropped) between hip and foot. Legs scissor with no foot sliding.
   - **Body:**
     - The arms swing opposite to the legs.
     - The body bobs down at each heel-strike and shifts weight over the standing leg.
     - Brody's backpack lags the bob.
   - **Pixels:** only whole pixel rows are moved, so pixel density never changes.
6. **Light and contact.** The low sun at the end of the trail rim-lights both characters, and leaf shade slides over them.
   - They have contact shadows at the boots, and long shadows thrown back toward the camera.
   - Cal's rod is carried in his right hand, tip ahead, swaying with his stride; the reel is under his hand.
7. **Finish.** First Crew grade (crewlook), ordered-dither grain and vignette. 540×960 native, scaled exactly 2× to 1080×1920 at 30 fps.
8. **Audio.** Footsteps land on every heel-strike for both characters, with wind in the canopy and birds. All synthesised; no credits used.

**Reusable for the full episode:**
- The world/camera/projection code.
- The scanline ground.
- The depth-sorted billboard forest.
- WalkRig, with the same approach to extend to wading and seated poses.

Side and three-quarter frames (cast, hookset, fight) come next. They'll be built as new local frames from the master sheet poses, using the same part-rig method.

**Known limits of POC 01:**
- Arm swing is small. The rear view hides most of it.
- Cal's hoodie back is a fairly plain panel.
- Distant spruce crowns show some horizontal streaking from sprite scaling.

## POC 02 additions

**tools/fwworld.py** is the reusable world engine.
- **Camera:** handles the projection.
- **Ground:** painted maps in two detail levels (near and far, mip-mapped) with a water hook.
- **Trees, branch-mounted crowns:** grown species (white pine, spruce, birch, maple). Every crown hangs off branches drawn from its trunk.
- **Spruce:** built tier by tier from jagged polygons, which fixes the streaking.
- **Props:** rocks, logs and bushes.
- **Scattering:** Poisson-style with a density field (clearings and thickets).
- **Fog:** distance fog.

**tools/walkrig.py v2:**
- Thigh and shin with knee bend.
- Pelvis tilt, and counter-tilting shoulders.
- Upper arm and forearm.
- A trailing hem.
- Brody's pack on a lagging spring, with the gear above it swaying further.
- Separate styles (CAL_WALK, BRODY_WALK, CAL_WADE).

**Wading:**
- The depth field rises off the gravel bar.
- Legs under the surface are tinted, wobbled and faded through the water.
- Ripple rings, a downstream V-wake and a splash on every heel-strike.
- Current, sky reflection that increases toward the horizon, and sun glitter on the surface.
