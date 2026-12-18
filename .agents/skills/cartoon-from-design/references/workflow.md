# Workflow (detailed)

## 0. Project setup
```bash
cd template && npm i && pip install -r requirements.txt
# Kokoro model files: https://github.com/thewh1teagle/kokoro-onnx/releases (model-files-v1.0)
mkdir -p models && cd models && curl -LO .../kokoro-v1.0.onnx && curl -LO .../voices-v1.0.bin
```
Assets: `public/ref.png` (design sheet), background plates (`forest_plate2.png`, foreground `forest_fg.png`).

## 1. Tracing
1. For every flat-colored part, run `trace_region.py` with a seed inside it. Tune `--tol` (Lab distance from seed color; FIXED_RANGE) and `--eps` (polygon simplification).
2. Paste points into `rigdata.ts`. Merge head and body into **one** outline; tag jaw points with weight `j` so the jaw opens without tearing.
3. Shading/highlights split regions — trace the base color, then add shading as separate shapes (`tailU/tailL/bandPoly`, `spots`).
4. Line-art junctions (mouth corners, chin, tail root, toes) are hand-placed; region growing will be off by the line width.
5. Rebuild `Compare`/`Zoom` stills after each character; go to the next one only when it matches.

## 2. Rig
- `solve(who, pose)` computes head/arm/leg transforms; `toWorld` maps ref pixels → stage; `handWorld` gives hand positions for prop contact.
- Points are smoothed with Catmull-Rom (`crPts`) — use the same curve when attaching teeth/mouth so edges coincide exactly.
- Clip mouth interior to the head outline; draw the line on top; redraw the upper-jaw outline over the teeth.
- Masks: hide the body outline where the tail joins (`tailMaskY`), so the tail reads as one piece with the body.

## 3. Timeline & staging
- `LINES` (id, who, start sec), `SHOTS` (zoom, centre, background blur), per-character `DEF` (x moves, dir flips, hops), props (mushroom, beetle).
- Staging rules that worked: hard cuts, slow 5–8 % push-ins inside a shot, listeners react (blink, look, small lean), speaker gets accent nods from `lips.json`.
- Intro: characters fall from the sky in turn, land with squash & stretch, shout the show name, logo pops.

## 4. Voice
`CAST` per character: base voice blend, speed, target median F0 (kid ≈ 320–410 Hz, mum ≈ 230, dad ≈ 130), intonation `expand`, `formant` shift, brightness. Generate with `python3 audio/lines.py`, then `python3 audio/lips.py`.

## 5. Sound
`npx tsx scripts/events.ts` dumps animation events (footsteps, landings, knocks, door creak, wing buzz, sparkles); `python3 audio/mix.py` builds SFX, music bed, forest ambience, ducking → `public/mix.wav`.

## 6. Render & review
`node scripts/stills.mjs Full 100 330 700 1000 1500` → `python3 ../scripts/contact_sheet.py out/sheet.png out/Full_*.png`. Full 62 s 1080p render ≈ 15 min on 2 cores.

## 7. Versioning
Keep `vN` folders/zips, a changelog, and comparison images per fix. Store a manifest of every command that changed source files so a fresh machine can replay to any version and verify by frame hashes.
