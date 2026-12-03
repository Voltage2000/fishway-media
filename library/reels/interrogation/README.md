# CAL & BRODY — THE INTERROGATION

Rebuild any version from the repo root:

    python3 reels/interrogation/interrogation.py A          # FINAL (hook A) + stems + cover
    python3 reels/interrogation/interrogation.py B          # HOOK_B
    python3 reels/interrogation/interrogation.py C          # HOOK_C
    python3 reels/interrogation/interrogation.py A --clean  # no captions / hook text

Needs: tools/pixelstudio.py, envlib.py, actlib.py, labkit.py, netfix.py, expressions.py and the two voice
takes in library/voices (cal_interrogation.mp3, brody_interrogation.mp3). Timings live in CUTS / AT at the
top of the script; captions in SUBS; hook texts in HOOKS. See SCRIPT.md, MANIFEST.md, QA.md.
Nothing here has been published.
