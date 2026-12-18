---
name: cartoon-from-design
description: Turn a single character design sheet (one PNG of a cartoon family/cast) into an on-model, code-driven 2D animated short — vector-traced SVG rigs, pose-driven animation in Remotion (React), synthetic voice acting with kid/adult voices, audio-driven lip sync, procedural SFX/music, and a strict visual self-review loop against the design. Use when the user wants an animated episode, intro/title sequence, or teaser from their own character art and expects the characters to stay faithful to the design.
---

# Cartoon From Design

Build a short cartoon (Bluey / Peppa style) where every frame is rendered from code, so characters stay **on-model**, shots are **editable**, and the whole thing is **reproducible**. Reference implementation: `template/` (the *Rory & Pip* dinosaur family: 20 s title sequence + 42 s teaser *The Teeny Tiny House*).

Read `references/workflow.md` before starting, `references/rig-format.md` before touching a rig, and run through `references/self-review.md` before every delivery.

## Pipeline

1. **Ingest the design.** Put the design sheet at `public/ref.png`. Do not "reinterpret" it. The design is the spec: proportions, line weight, colors, number of toes/spikes/teeth, eye shapes, accessories.
2. **Trace each character into vector data** (`src/rigdata.ts`).
   - Seed region-growing on flat color areas: `python3 scripts/trace_region.py public/ref.png X Y --overlay out/trace.png`.
   - Head + body is **one continuous outline** (`out`), with a per-point jaw weight; separate parts: tail spine, spikes, legs/toes, arms, belly, spots, eyes, cheek, nostrils, teeth, accessories.
   - Coordinates stay in ref-pixel space; the engine converts to a feet-centred origin.
3. **Build the rig** (`src/Dino.tsx`). One component renders any cast member from data + a `Pose` (lean, squash, head rotation, arms, walk cycle, tail swing, eyes/lids, mouth open/wide/round, smile…). `Pose = {}` must reproduce the design exactly.
4. **Prove fidelity before animating.** Render `Compare` (design left, vector right), `Overlay`, and `Zoom` (enlarged crops) stills; fix until they match. Then render `Poses` (pose sheet) to check the rig doesn't break at extremes.
5. **Write the timeline** (`src/timeline.ts`): lines, character moves, shots (hard cuts + slow push-ins), props, SFX events. Everything is a pure function of frame.
6. **Voice** (`template/audio/vox.py`, `lines.py`): Kokoro TTS (voice blends per character) → WORLD vocoder re-pitch + intonation expansion + formant shift for kid voices. Clamp F0 to avoid octave jumps.
7. **Lip sync** (`audio/lips.py`): per-frame RMS → 4 mouth-open levels (hold ≥ 2 frames), spectral centroid → wide/round, F0 → accents (head nods / eyebrow pops) → `src/lips.json`.
8. **SFX + music + mix** (`scripts/events.ts` → `out/events.json` → `audio/mix.py`): procedural foley (`sfxlib.py`) placed on animation events; duck music under dialogue.
9. **Render** with `node scripts/render.mjs <CompositionId> out/x.mp4`; preview frames with `node scripts/stills.mjs <Id> 100 330 700`.
10. **Self-review loop** (mandatory, see `references/self-review.md`), then deliver video + comparison images + source zip. Iterate on user feedback; keep each version.

## Hard rules

- Fidelity beats invention. If the design shows round mitten hands, eyelids instead of eyebrows, three round toes — do exactly that.
- Never claim "fixed" without a before/after image at the zoom level where the bug was visible.
- Check joins: mouth vs jaw outline, teeth vs mouth line, tail root vs body outline, arm vs belly. These are where vector rigs look wrong first.
- Rest pose (`tail=0`, `mOpen=0`, …) must equal the design; animation offsets go on top, never baked into rest.
- Keep a replayable history (commands + file snapshots). Sandboxes reset; being able to rebuild version N byte-for-byte saved this project twice.

## Files

- `template/` — working Remotion project (src, scripts, audio, tools, public). `npm i`, `pip install -r requirements.txt`, download Kokoro `kokoro-v1.0.onnx` + `voices-v1.0.bin` into `models/`.
- `scripts/trace_region.py` — color region → outline points (TS array) + overlay.
- `scripts/side_by_side.py` — design vs render crops, stacked.
- `scripts/contact_sheet.py` — frame grid for review.
- `references/` — workflow, rig data format, self-review checklist, pitfalls.
