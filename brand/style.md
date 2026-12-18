# Visual, Acting & Editing Style Rules (`Secretive History`)

**Locked Date:** 2026-12-16  
**Reference Benchmark:** `Vanta-Drama` (`3l8S-vJTo1k`)

## 1. Visual Style Lock (Upcoming Episodes)
- **Art Direction:** **Semi-Realistic 3D / 2.5D CG Anime Style** (matching `Vanta-Drama` `3l8S-vJTo1k`: detailed facial rendering, warm candlelit palace gold/crimson/obsidian contrast, crisp hair & silk cloth physics, dramatic rim lighting).
- **Render Engine:** **HyperFrames** (`1920×1080`, `30 fps`, deterministic HTML/GSAP timeline -> MP4).
- **Episode Format:** **6–10 minute standalone YouTube episodes** structured cleanly so multiple episodes can compile into a full-season movie.

## 2. Lip-Sync & Character Acting (Free Hybrid Pipeline)
1. **Hero & Action Plates (Google Flow):** Generate key `.mp4` motion/acting shots in Google Flow (palace entrances, banquet clash, dagger strike, cloak/hair movement).
2. **Lip-Synced Speaking Shots:** Run **Rhubarb Lip Sync** (`tools/rhubarb/.../rhubarb.exe`) on every Kokoro `.wav` dialogue file to extract 9-shape phoneme visemes (`A–H, X`) + test **Wav2Lip-ONNX** on close-up portraits inside HyperFrames.
3. **Vespera Aura Rule:** Only **Cleopatra VII / Vespera** carries a subtle royal gold/amethyst energy aura; all supporting characters have zero aura.

## 3. Vanta-Drama Editing & Pacing Rules
- **Cold Open (0:00–0:40):** In-media-res climax confrontation hook, then rewind *"X Hours / Days Earlier"* (`one hour earlier` style) to reveal how Cleopatra engineered or survived it.
- **Cut Rhythm:** **1.5–3.0s per shot** using **Shot-Reverse-Shot** (Speaker MCU -> Listener Reaction CU -> Over-the-Shoulder -> Tactile Macro Insert like hand on goblet, silk hem, or dagger hilt). Zero static 8-second slideshows.
- **Voice Structure:** **1st-person Cleopatra internal monologue** carries exposition & inner strategy; **distinct locked Kokoro voices** speak public court dialogue (`brand/voice_cast.json`). Zero multi-second dead air.
- **On-Screen Typography:**
  - **Subtitles:** Clean **single-line bottom captions** (`4–10 words`, white sans-serif with subtle drop shadow, active-word/phrase synced—no giant boxes).
  - **Character Entrance Tags:** Minimalist vertical or corner nameplate **only on a character's first close-up** in an episode.

## 4. Production Team Roles & Installed Skills
| Role | Primary Skills |
|---|---|
| Showrunner & Story Bible | `story-bible`, `short-drama-assets`, `brand-guidelines` |
| Scriptwriter & Hook Architect | `script`, `hook-machine`, `short-drama-write` |
| Film Director & Storyboarder | `shot-director`, `short-drama-storyboard`, `rea-video` |
| Visual & Lip-Sync Producer | `short-drama-image-prompts`, `short-drama-video-prompts`, `still-to-film`, `cartoon-from-design` |
| Voice & Sound Director | `video-talkcraft`, `media-use` |
| Editor & QA Verifier | `hyperframes`, `short-drama-edit`, `short-drama-review` |
