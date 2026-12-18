# Pitfalls we hit (and fixes)

- **Region growing leaks** through anti-aliased lines → use FIXED_RANGE flood fill against the seed color, small morphological close.
- **Mouth interior spills past the chin** → clip interior to the head outline path; draw the mouth line after.
- **White gap between teeth and mouth line** → place teeth tops on the *same* Catmull-Rom points (`crPts`) used for the mouth line; use `butt` line caps.
- **Double line at mouth corner** → mouth line data must lie exactly on the outline; trim the line to the head interior.
- **Visible outline where tail meets body** → mask the body stroke above `tailMaskY` near the root.
- **Rest pose drifts from design** → an idle `sin()` offset was applied even at `tail=0`; gate idle motion by amplitude.
- **Kid voice cracks/growls** → clamp shifted F0 to target −9…+14 semitones.
- **Jittery lips** → quantize mouth open to 4 levels and hold ≥ 2 frames.
- **Headless Chromium hangs on big viewports/high DPR** → screenshot via Playwright (`tools/shot.mjs`) instead of `chromium --screenshot`.
- **Sandbox reset wiped the project** → keep the exact command history + manifest; replay and verify frames against previous renders.
