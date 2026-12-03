# What Fishing Feels Like V2: replacement images needed

## Why the storyboard panels can't be used as final frames
- **Resolution:** each panel is only 390×482 px. A 9:16 window from one is 271×482, which has to be scaled about 4× to reach 1080×1920. The sunrise proof shows that this holds up as chunky pixel art, but fine detail is soft. Scene 05 also loses its rods and gear, because the two characters plus their equipment need about 310 px of width and a 9:16 window only allows 271.
- **Shape:** the panels are close to 4:5, not 9:16, so about 30% of each composition is cut off at the sides.
- **Baked-in text:** Scene 01 has the title painted into the sky. It was rebuilt for the proof, but faint seams remain under the new title.
- **Fishing accuracy:** Scenes 02, 03 and 04 show heavily bent rods with no fish on. A stationary angler's rod should be nearly straight, with the line hanging slightly slack down to the float.

## What to generate in ChatGPT (6 scenes × 2 images)
For each scene, please make these two images:

1. **Full scene.** Portrait, no text, no labels, no logo, no border.
   - 1024×1536 (ChatGPT's tall size) is fine. I will crop it to 9:16.
   - Keep everything important inside the central 864 px of the width.
   - Leave the top 20% as fairly open sky or canopy so the title has room to sit.
2. **Clean plate.** The same image, edited to remove the character(s) and any rods or gear they hold. Nothing else should change. Ask ChatGPT to "remove the person, keep everything else identical".

   This lets me animate water, mist and grass behind the characters without guessing at what's hidden. If ChatGPT changes the scene while editing, send the full scenes anyway and I'll rebuild the hidden areas myself.

## Wording to include in every prompt
"16-bit pixel art, crisp square pixels of one consistent size, no anti-aliasing, no blur, no text. Vertical 2:3 portrait. Cal seen from behind: grey cap, grey hoodie, slim youthful build, black waist hip pack with an orange zipper."

## Per-scene notes
| Scene | Keep from the storyboard | Change |
|---|---|---|
| 01 Early Morning | Cal on rocks at left, misty river, sun low on the trees, birds | No title text in the sky. |
| 02 Perfect Drift | Wading shin-deep, sun rays through the canopy, clear rocky water | Nearly straight rod (no bend), with the line hanging slightly slack to a red-and-white float downstream. Water should cover his boots. |
| 03 Autumn Steelhead | Cal seated on a mossy rock, red maples, riffle | Rod resting, nearly straight, with the line visibly running to a float on the water. |
| 04 Winter River | Snowy spruce, Cal on a snowy bank, breath | Nearly straight rod with the line to a float, and boots pressed into the snow. |
| 05 The Good Days | Cal and Brody seated from behind, the sunset lake | Rods resting in rod holders or against the gear, with the tips over the water. Make sure the two characters plus all gear fit inside the central 864 px. |
| 06 Nothing Else Matters | Cal on a lakeside rock, the Milky Way | Keep the sky in the same pixel style as the ground, not photographic, with soft moonlight rim light on Cal. |

Also, please don't include the FISHWAY wordmark in any image. Only the approved official logo is allowed, and it isn't needed in this reel.
