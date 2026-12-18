# Fractured Atlas — Brand Guidelines

> **Tagline:** *"History, broken at the hinge."*

---

## 1. Brand Positioning

- **Channel Name:** Fractured Atlas
- **Format:** YouTube Long-Form Documentary (16:9, `1920×1080` or `3840×2160`, `30fps` or `24fps`)
- **Episode Sweet Spot:** 8–12 minutes (4–5 chapters, ~1,300–1,700 words)
- **Core Niche:** Alternate History & "What If" Turning Points (counterfactuals and historical ripple effects)
- **Presentation Style:** Faceless pure documentary — animated cartography/maps, archival photography/plates, motion graphics, and atmospheric voiceover
- **Emotional Tone:** Cinematic, atmospheric, and suspenseful — high-stakes mystery, deliberate pacing, and sharp narrative pivots

---

## 2. Visual Identity — Obsidian & Aged Gold

### Color Palette

| Role | Name | Hex | Usage |
| :--- | :--- | :--- | :--- |
| **Primary Background** | Obsidian Black | `#0D0F12` | Canvas base, dark vignettes, lower-third backing, map oceans |
| **Secondary Surface** | Charcoal Slate | `#1B2028` | Map landmasses, UI cards, timeline bars, archival matte frames |
| **Brand Accent** | Aged Gold | `#D4AF37` | Fracture lines, alternate timeline routes, chapter numbers, key borders |
| **Secondary Accent** | Muted Bronze | `#7A632A` | Hairline dividers, map gridlines, secondary borders, subtle glows |
| **Primary Text** | Warm Parchment | `#EAE3D2` | Titles, narration subtitles (if used), map labels, body copy |
| **Muted Text** | Ash Gray | `#9CA3AF` | Dates, footnotes, archival source citations |

### Typography Pairing (Editorial Serif + Clean Sans)

- **Display / Chapter Titles / Dates:** **Cinzel** or **Playfair Display** (Regular / SemiBold, generous letter-spacing `+0.06em` to `+0.12em` for chapter cards)
- **Body / Map Labels / Data Callouts:** **Inter** (Regular / Medium / SemiBold — crisp legibility at 1080p and mobile thumbnail sizes)
- **Text Safe Zone:** Keep bottom `120px` clear on 1080p timelines if YouTube subtitles or lower thirds are active.

---

## 3. Audio & Voiceover Signature

- **Narration Voice:** Deep, measured baritone — calm authority with deliberate pauses before turning points. Avoid overly enthusiastic "YouTube hype" inflection.
- **Music Beds (Act-Based):**
  - *Setup / Real History:* Minimalist low strings, analog tape texture, subtle room tone
  - *The Hinge (Turning Point):* Sub-bass drone + ticking/clockwork pulse
  - *Consequence / Escalation:* Dark ambient synth swells, sparse piano, rising tension
- **Signature Transition Move:** **Sudden Silence Before Twists** — cut music bed 0.5–1.0s before dropping the pivotal "What If" hinge line, then hit with a soft sub-boom (`-12dB` peak) + gold timeline fracture SFX.
- **Loudness & Mix Targets (DaVinci Fairlight):**
  - Final Master Loudness: `-14 LUFS` integrated, `-1.5 dBTP` true peak
  - Voiceover Level: `-6 dB` to `-3 dB` peaks
  - Music Ducking Under Speech: `-18 dB` to `-22 dB` below voice

---

## 4. Packaging & Thumbnail Formula

**Signature Visual Rule:** **Split-Reality Map or Scene**
- One side shows the **real historical timeline** (desaturated archival slate/parchment).
- The opposite side is separated by a **glowing Aged Gold fracture line** (`#D4AF37`) revealing the **alternate reality / changed map**.
- **Max 3 visual focal elements** per thumbnail.
- **0–3 bold words** max — never repeat the video title verbatim; use the thumbnail text to add contrast or an unresolved question.

---

## 5. Production Pipeline (DaVinci Resolve + AI Assets)

1. **Packaging & Beat Sheet First:** Lock title + thumbnail concept + 4–5 chapter outline (`01_Scripts/`) before generating assets.
2. **Voiceover First:** Generate/record narration per chapter or beat (`03_Audio/Voiceover/`) before locking timeline edit lengths.
3. **Visual Asset Staging:** Stage archival plates (`02_Footage/Archival/`), map layers (`02_Footage/Maps/`), and AI B-roll/stills (`02_Footage/AI_B-Roll/`).
4. **DaVinci Resolve Assembly:** Duplicate `05_Projects/Episode_Template/` for each new episode (`EP01_<Slug>/`).
5. **Final QC & Export:** Render H.264/H.265 `1920×1080` (or 4K) to `06_Exports/Finals/`, verify `-14 LUFS`, and stage 3 thumbnail variants in `07_Thumbnails/`.
