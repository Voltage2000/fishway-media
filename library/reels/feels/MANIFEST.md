# Asset manifest — WHAT FISHING FEELS LIKE

| Path | What it is |
|---|---|
| FISHWAY_WHAT_FISHING_FEELS_LIKE_FINAL.mp4 | 13 s reel with the original synthesised music cue |
| FISHWAY_WHAT_FISHING_FEELS_LIKE_NO_MUSIC.mp4 | Same picture, nature sound only (for picking a soundtrack in Instagram) |
| FISHWAY_WHAT_FISHING_FEELS_LIKE_COVER.jpg | Reel cover (sunrise with the opening line) |
| FISHWAY_WHAT_FISHING_FEELS_LIKE_STORYBOARD.png | Two frames per scene, labelled |
| landscapes/FISHWAY_LANDSCAPE_0N_*.png | Six 1080×1920 wallpapers without characters, plus `_with_characters` versions |
| layers/<scene>/*.png | Reusable layers per scene: sky, clouds, far ridges and forests, land, trees, near bank, canopy, river bed, shore |
| sprites/cal_back.png, cal_back_seated.png, brody_back.png, brody_back_seated.png | Transparent back-view sprites derived from Master Sprite Sheet V2 (the masters are untouched) |
| source: reels/feels/feels.py | Scenes, timeline, title, audio, render (`--render`, `--assets`, `--frames t1,t2`) |
| source: tools/vista.py | Landscape toolkit: gradients, ridges, conifers, broadleaf, birch, shrubs, water reflection, mist, rays, clouds, grass, particles, birds, character lighting, rods |
| source: tools/backview.py | Back-view derivation for Cal and Brody |

All art is procedural pixel art made for this reel. There is no stock photography, no AI imagery and no purchased audio. The music is an original composition, synthesised in code.
